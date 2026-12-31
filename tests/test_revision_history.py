"""One private change chain per operation, independent of its cash and funding effects."""

from datetime import timedelta
from io import StringIO
from uuid import uuid4

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError
from django.urls import reverse
from django.utils import timezone
from test_funding_35 import envelope
from test_transaction_corrections import (
    DAY,
    account,
    apply_change,
    category,
    delete,
    edit,
    entry,
    preview,
    revision,
    url,
)

from access.services import create_user
from accounts.lifecycle import delete_account, preview_account_deletion
from accounts.services import correct_opening, preview_opening_correction
from envelopes.funding import balance
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.models import FundingEvent
from transactions.models import TransactionRevision
from transactions.reconciliation import post_reconciliation
from transactions.revisions import purge_expired
from transactions.services import post_expense, post_income
from transactions.transfers import post_transfer

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner(client):
    user = create_user("journal_example")
    client.force_login(user)
    return user


def chain(user, movement):
    return user.budget.transaction_revisions.filter(
        transaction_uuid=movement.transaction_uuid
    ).order_by("budget_revision")


def test_exact_purchase_history_is_independent_of_cash_and_later_allocations(
    client, owner, allocate
):
    card = account(owner, opening=3000)
    groceries = envelope(owner)
    allocate(groceries, 500, day=DAY)
    draft = dict(
        account_id=card.pk,
        envelope_id=groceries.pk,
        use_free=True,
        comment="Чек",
        **entry(owner, "1500.01"),
    )
    purchase = post_expense(owner, **draft)
    assert post_expense(owner, **draft).pk == purchase.pk
    history = chain(owner, purchase)
    creation = history.get()
    assert creation.actor_id == owner.pk and creation.schema_version == 1
    assert creation.before is None and creation.action == "create"
    assert creation.after["amount"] == "-1500.01" and creation.after["comment"] == "Чек"
    assert creation.after["effective_date"] == DAY.isoformat()
    line = creation.after["lines"][0]
    assert line["envelope_version_id"] == groceries.versions.get().pk
    assert line["envelope_type"] == "everyday" and line["deferred"] is False
    assert [(e["kind"], e["entries"][0]["amount"]) for e in line["funding"]] == [
        ("allocation", "1000.01"),
        ("expense", "-1500.01"),
    ]
    assert str(draft["submission_key"]) not in str(creation.after)
    apply_change(client, purchase, edit(owner, card, 1200))
    apply_change(client, purchase, delete(owner))
    original, change, removal = history
    assert original.after == change.before and change.after == removal.before
    assert change.action == "edit" and change.after["amount"] == "-1200.00"
    assert removal.action == "delete" and removal.after is None
    assert removal.budget_revision == revision(owner)
    assert balance(groceries) == 500
    assert FundingEvent.objects.get().line is None

    deadline = removal.recorded_at + timedelta(days=30)
    assert purge_expired(now=deadline - timedelta(microseconds=1)) == 0
    assert history.count() == 3
    assert purge_expired(now=deadline) == 3
    assert purge_expired(now=deadline) == 0
    assert not history.all().exists() and balance(groceries) == 500
    assert chain(owner, card.movements.get()).count() == 1
    with pytest.raises(ValidationError, match="недоступна"):
        post_expense(owner, **draft)
    assert revision(owner) == removal.budget_revision


def test_income_unchanged_edit_and_expiry_command(client, owner):
    card = account(owner)
    income = post_income(owner, account_id=card.pk, **entry(owner, 100))
    before = revision(owner)
    data = edit(owner, card, "100.00", effective_time="10:00", comment="")
    signature = preview(client, income, data)["confirmation"]
    response = client.post(url(income), data | {"confirmation": signature})
    assert response.json()["saved"] and revision(owner) == before
    assert chain(owner, income).count() == 1
    apply_change(client, income, delete(owner))
    TransactionRevision.objects.update(recorded_at=timezone.now() - timedelta(days=31))
    assert call_command("purge_transaction_revisions", stdout=StringIO()) == "purged_revisions=2"
    assert call_command("purge_transaction_revisions", stdout=StringIO()) == "purged_revisions=0"
    assert TransactionRevision.objects.get().operation_kind == "opening"


def test_cleanup_failure_hides_database_details(monkeypatch):
    def failure():
        raise DatabaseError("private marker")

    monkeypatch.setattr(
        "transactions.management.commands.purge_transaction_revisions.purge_expired", failure
    )
    with pytest.raises(CommandError, match="^Transaction history cleanup failed") as exc:
        call_command("purge_transaction_revisions")
    assert "private marker" not in str(exc.value)


def test_opening_edits_and_deletion_preserve_identifiers(owner):
    card = account(owner)
    initial = card.movements.get()
    values = dict(revision=1, opening_amount="700.15", opening_date=DAY)
    token = preview_opening_correction(owner, card.pk, **values).token
    correct_opening(owner, card.pk, confirmation=token, **values)
    token = preview_account_deletion(owner, card.pk, revision=2).token
    delete_account(owner, card.pk, revision=2, confirmation=token)
    first, change, removal = chain(owner, initial)
    assert change.before == first.after and removal.before == change.after
    assert change.after["account_id"] == card.pk and change.after["amount"] == "700.15"
    assert removal.before["id"] == initial.pk and removal.after is None
    assert not owner.budget.accounts.exists()


def test_transfer_remembers_removed_fee_and_both_accounts(client, owner):
    source = account(owner)
    target = account(owner, "Копилка")
    transfer = post_transfer(
        owner, source_id=source.pk, destination_id=target.pk, fee="2.01", **entry(owner, 200)
    )
    row = transfer.outgoing
    apply_change(client, row, edit(owner, source, 210, destination_id=target.pk, fee=""))
    apply_change(client, row, delete(owner))
    first, changed, removed = chain(owner, row)
    assert changed.before == first.after and removed.before == changed.after
    assert first.after["fee"]["amount"] == "-2.01" and changed.after["fee"] is None
    assert changed.after["incoming"]["account_id"] == target.pk
    assert changed.after["incoming"]["amount"] == "210.00"
    assert removed.after is None


def test_reconciliation_preserves_original_observation(client, owner):
    card = account(owner)
    check = post_reconciliation(
        owner,
        account_id=card.pk,
        observed_balance=900,
        adjust=True,
        submission_key=uuid4(),
        revision=revision(owner),
    )
    row = check.adjustment
    apply_change(client, row, dict(action="edit", revision=revision(owner), amount="-50"))
    first, changed = chain(owner, row)
    assert changed.before == first.after
    assert first.after["reconciliation"]["voided_at"] is None
    saved = changed.after["reconciliation"]
    assert saved["voided_at"] and saved["recorded_balance"] == "1000.00"
    assert saved["observed_balance"] == "900.00" and changed.after["amount"] == "-50.00"


def test_snapshot_failure_rolls_back_both_journals_and_the_retry_key(owner, monkeypatch):
    card = account(owner)
    groceries = envelope(owner)
    draft = dict(account_id=card.pk, envelope_id=groceries.pk, use_free=True, **entry(owner, 150))

    def fail(*args, **kwargs):
        raise DatabaseError("write failed")

    with monkeypatch.context() as patch:
        patch.setattr(TransactionRevision, "save", fail)
        with pytest.raises(DatabaseError):
            post_expense(owner, **draft)
    card.refresh_from_db()
    assert card.current_balance == 1000 and card.movements.count() == 1
    assert not groceries.entries.exists() and not owner.budget.submissions.exists()
    assert revision(owner) == draft["revision"]
    assert post_expense(owner, **draft).amount == -150


def test_backdated_purchase_uses_type_at_first_save_and_keeps_it_on_edit(client, owner):
    from envelopes.services import EnvelopeDraft, edit_envelope, preview_type_change

    card = account(owner)
    env = envelope(owner)

    def set_type(kind):
        draft = EnvelopeDraft(
            name=env.name, icon_id=env.icon_id, color_id=env.color_id, envelope_type=kind
        )
        params = dict(revision=revision(owner), draft=draft)
        token = preview_type_change(owner, env.pk, **params).token
        edit_envelope(owner, env.pk, confirmation=token, **params)

    set_type("reserve")
    purchase = post_expense(
        owner, account_id=card.pk, envelope_id=env.pk, use_free=True, **entry(owner, 100)
    )
    line = purchase.expense_lines.get()
    assert line.envelope_version.envelope_type == "reserve"
    assert line.envelope_version.effective_date > purchase.effective_date
    set_type("everyday")
    apply_change(client, purchase, edit(owner, card, 80))
    assert purchase.expense_lines.get().envelope_version_id == line.envelope_version_id
    first, change = chain(owner, purchase)
    for snap in (first.after, change.before, change.after):
        assert snap["lines"][0]["envelope_type"] == "reserve"


def test_deficits_must_fit_the_same_precision_as_an_envelope_balance(owner):
    card = account(owner, opening="9999999999.99")
    other = account(owner, name="Второй")
    env = envelope(owner)
    post_expense(
        owner,
        account_id=card.pk,
        envelope_id=env.pk,
        defer_coverage=True,
        **entry(owner, "9999999999.99"),
    )
    with pytest.raises(ValidationError):
        post_expense(
            owner,
            account_id=other.pk,
            envelope_id=env.pk,
            defer_coverage=True,
            **entry(owner, "0.01"),
        )
    assert other.movements.count() == 1


def test_legacy_http_retry_only_recovers_the_original_purchase(client, owner):
    card = account(owner)
    draft = dict(account_id=card.pk, category_id=category(owner).pk, **entry(owner, 100))
    purchase = post_expense(owner, **draft)
    form = draft | {"effective_time": "10:00"}
    for patch in ({"submission_key": uuid4()}, {"amount": "110"}):
        assert client.post(reverse("expense"), form | patch).status_code >= 400
    result = client.post(reverse("expense"), form)
    assert result.status_code == 201 and result.json()["id"] == str(purchase.pk)
    assert revision(owner) == draft["revision"] + 1
    apply_change(client, purchase, delete(owner))
    assert client.post(reverse("expense"), form).status_code >= 400
    assert card.movements.count() == 1


@pytest.mark.parametrize("move", [False, True])
def test_correction_offers_partial_or_deferred_coverage_bound_to_confirmation(
    client, owner, allocate, move
):
    card = account(owner, opening=600)
    env = envelope(owner)
    target = envelope(owner, "Другое") if move else env
    allocate(env, 500, day=DAY)
    purchase = post_expense(owner, account_id=card.pk, envelope_id=env.pk, **entry(owner, 500))
    data = edit(owner, card, 700, purpose=f"envelope:{target.pk}")
    result = preview(client, purchase, data)
    assert result["coverage"]["choice"] == "later"
    assert result["coverage"]["available"] == "100.00"
    data.update(coverage="free")
    assert (
        client.post(url(purchase), data | {"confirmation": result["confirmation"]}).status_code
        == 400
    )
    confirmed = preview(client, purchase, data)
    assert confirmed["coverage"]["applied"] == "100.00"
    apply_change(client, purchase, data, overdraft=True)
    assert balance(target) == (-600 if move else -100)
    assert purchase.expense_lines.get().deferred
    assert call_command("verify_balances", stdout=StringIO()) == "checked=1 mismatches=0"


def test_archived_net_zero_purchase_requires_restore_except_for_comment(client, owner):
    card = account(owner)
    env = envelope(owner)
    purchase = post_expense(
        owner, account_id=card.pk, envelope_id=env.pk, use_free=True, **entry(owner, 100)
    )
    params = dict(action="archive", revision=revision(owner))
    token = preview_lifecycle(owner, env.pk, **params).confirmation
    confirm_lifecycle(owner, env.pk, **params, confirmation=token)
    assert client.post(url(purchase), delete(owner)).status_code == 400
    assert client.post(url(purchase), edit(owner, card, 50)).status_code == 400
    apply_change(client, purchase, edit(owner, card, 100, effective_time="10:00"))
    first, second = chain(owner, purchase)
    assert first.after["lines"] == second.after["lines"]
