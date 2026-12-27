from datetime import date, time
from uuid import uuid4

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError, Sum
from django.utils import timezone

from access.services import create_user
from accounts.models import AccountMovement
from accounts.services import create_account, new_creation_key
from categories.models import SpendingType
from transactions.models import ExpenseLine, Submission, Transfer

pytestmark = pytest.mark.django_db


def account(owner, name, amount):
    owner.budget.refresh_from_db()
    return create_account(
        owner,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=amount,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=owner.budget.revision,
    )


@pytest.fixture
def accounts():
    owner = create_user("transfer_example")
    return account(owner, "Основной", 45000), account(owner, "Для покупок", 8000)


def movement(account, kind, amount, comment=""):
    return account.movements.create(
        movement_type=kind,
        amount=amount,
        effective_date=date(2024, 4, 10),
        effective_time=time(14, 30),
        comment=comment,
    )


def legs(accounts, with_fee=True):
    sender, recipient = accounts
    return {
        "outgoing": movement(sender, "transfer_out", -10000, "На покупки"),
        "incoming": movement(recipient, "transfer_in", 10000),
        "fee": movement(sender, "transfer_fee", -100) if with_fee else None,
    }


@pytest.mark.parametrize("with_fee", [False, True])
def test_one_transfer_links_the_journal_without_a_purchase(accounts, with_fee):
    sender, recipient = accounts
    assert not admin.site.is_registered(Transfer)
    transfer = Transfer.objects.create(**legs(accounts, with_fee))
    transfer.refresh_from_db()
    assert transfer.outgoing.comment == "На покупки"
    assert (transfer.fee_id is not None) == with_fee
    assert sender.movements.aggregate(total=Sum("amount"))["total"] == (
        34900 if with_fee else 35000
    )
    assert recipient.movements.aggregate(total=Sum("amount"))["total"] == 18000
    assert not ExpenseLine.objects.exists()
    for row in (transfer.outgoing, transfer.incoming, transfer.fee):
        if row is not None:
            with pytest.raises(ProtectedError):
                row.delete()


def test_fee_cannot_be_categorized_and_submission_key_cannot_be_reused(accounts):
    transfer = Transfer.objects.create(**legs(accounts))
    budget = transfer.outgoing.account.budget
    category = budget.expense_categories.create(
        name="Покупки", icon_id="home-house", color_id="01", spending_type=SpendingType.EVERYDAY
    )
    with pytest.raises(ValidationError):
        ExpenseLine.objects.create(movement=transfer.fee, category=category, amount=100)
    submission = Submission.objects.create(
        budget=budget, action="transfer", key=uuid4(), digest="a" * 64, result_id=transfer.pk
    )
    with pytest.raises(IntegrityError), transaction.atomic():
        Submission.objects.create(
            budget=budget, action="expense", key=submission.key, digest="b" * 64, result_id=1
        )


@pytest.mark.parametrize(
    ("role", "changes"),
    [
        ("outgoing", {"amount": 1}),
        ("incoming", {"amount": -1}),
        ("fee", {"amount": 0}),
        ("fee", {"amount": 1}),
        ("incoming", {"comment": "Повтор"}),
        ("fee", {"comment": "Повтор"}),
        ("outgoing", {"effective_time": None}),
    ],
)
def test_movement_validation_and_database_checks(accounts, role, changes):
    row = legs(accounts)[role]
    for key, value in changes.items():
        setattr(row, key, value)
    with pytest.raises(ValidationError):
        row.save()
    with pytest.raises(IntegrityError), transaction.atomic():
        AccountMovement.objects.filter(pk=row.pk).update(**changes)


@pytest.mark.parametrize(
    ("role", "changes"),
    [
        ("outgoing", {"movement_type": "expense"}),
        ("incoming", {"movement_type": "income"}),
        ("fee", {"movement_type": "expense"}),
        ("incoming", {"amount": 9999}),
        ("incoming", {"effective_date": date(2024, 4, 11)}),
        ("fee", {"effective_time": time(14, 31)}),
    ],
)
def test_transfer_validates_persisted_movements_not_cached_instances(accounts, role, changes):
    rows = legs(accounts)
    AccountMovement.objects.filter(pk=rows[role].pk).update(**changes)
    with pytest.raises(ValidationError):
        Transfer.objects.create(**rows)


def test_transfer_requires_distinct_owned_accounts_and_a_fee_from_sender(accounts):
    sender, recipient = accounts
    foreign = account(create_user("other_transfer_example"), "Карта", 1000)
    rows = legs(accounts)
    for invalid_recipient in (sender, foreign):
        incoming = movement(invalid_recipient, "transfer_in", 10000)
        with pytest.raises(ValidationError):
            Transfer.objects.create(**(rows | {"incoming": incoming}))
    with pytest.raises(ValidationError):
        Transfer.objects.create(**(rows | {"fee": movement(recipient, "transfer_fee", -100)}))


def test_archived_recipient_and_reassignment_to_another_budget_are_rejected(accounts):
    rows = legs(accounts)
    transfer = Transfer.objects.create(**rows)
    other = create_user("other_pair_example")
    other_rows = legs((account(other, "Карта", 45000), account(other, "Кошелёк", 8000)))
    for role, row in other_rows.items():
        setattr(transfer, role, row)
    with pytest.raises(ValidationError):
        transfer.save()

    recipient = account(accounts[0].budget.owner, "Архив", 0)
    new_rows = legs((accounts[0], recipient))
    recipient.archived_at = timezone.now()
    recipient.save(update_fields=["archived_at"])
    with pytest.raises(ValidationError):
        Transfer.objects.create(**new_rows)


def test_transfer_cannot_save_only_part_of_a_valid_replacement(accounts):
    original = legs(accounts)
    transfer = Transfer.objects.create(**original)
    transfer.outgoing = movement(accounts[0], "transfer_out", -500)
    transfer.incoming = movement(accounts[1], "transfer_in", 500)
    with pytest.raises(ValidationError):
        transfer.save(update_fields=["incoming"])
    transfer.refresh_from_db()
    assert transfer.incoming_id == original["incoming"].pk
    assert transfer.outgoing_id == original["outgoing"].pk


def test_database_requires_distinct_links_and_prevents_reuse(accounts):
    first = Transfer.objects.create(**legs(accounts))
    second = Transfer.objects.create(**legs(accounts))
    query = Transfer.objects.filter(pk=second.pk)
    for field in ("outgoing", "incoming", "fee"):
        with pytest.raises(IntegrityError), transaction.atomic():
            query.update(**{field: getattr(first, field)})
    for changes in (
        {"incoming": second.outgoing},
        {"fee": second.outgoing},
        {"fee": second.incoming},
    ):
        with pytest.raises(IntegrityError), transaction.atomic():
            query.update(**changes)
