from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, time, timedelta
from decimal import Decimal
from io import StringIO
from threading import Barrier

import pytest
from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.management import call_command
from django.db import connections
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.models import Account, AccountMovement
from accounts.services import create_account, new_creation_key
from budgets.models import Budget
from categories.models import ExpenseCategory
from transactions.models import ExpenseLine, Submission, Transfer
from transactions.services import new_submission_key
from transactions.transfers import post_transfer, preview_transfer

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner():
    return create_user("transfer_service_example")


def account(user, name, amount, revision):
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="01",
        opening_amount=amount,
        opening_date=date(2020 + revision, 1, 1),
        creation_key=new_creation_key(),
        revision=revision,
    )


@pytest.fixture
def draft(owner):
    return {
        "source_id": account(owner, "Основной", 45000, 0).pk,
        "destination_id": account(owner, "Для покупок", 8000, 1).pk,
        "amount": "10 000,00",
        "effective_date": date(2024, 4, 10),
        "effective_time": time(14, 30),
        "submission_key": new_submission_key(),
        "revision": 2,
        "comment": "На покупки",
    }


def assert_state(owner, source=45000, destination=8000, *, transfers=0, fees=0):
    budget = Budget.objects.get(owner=owner)
    assert budget.revision == 2 + transfers
    assert list(budget.accounts.order_by("pk").values_list("current_balance", flat=True)) == [
        source,
        destination,
    ]
    assert Transfer.objects.count() == budget.submissions.count() == transfers
    movements = AccountMovement.objects.filter(account__budget=budget)
    assert movements.count() == 2 + 2 * transfers + fees
    assert not ExpenseLine.objects.exists()
    assert not ExpenseCategory.objects.exists()


@pytest.mark.parametrize("fee", [None, 100])
def test_preview_and_post_one_transfer(owner, draft, fee):
    if fee:
        draft["fee"] = fee
    total = 10000 + (fee or 0)
    preview = preview_transfer(owner, **draft)
    assert preview.total_debit == total
    assert (preview.source.current_balance, preview.source.projected_balance) == (
        45000,
        45000 - total,
    )
    assert (preview.destination.current_balance, preview.destination.projected_balance) == (
        8000,
        18000,
    )
    assert preview.confirmation is None
    assert_state(owner)

    transfer = post_transfer(owner, **draft)
    transfer.refresh_from_db()
    assert transfer.outgoing.account_id == draft["source_id"]
    assert transfer.incoming.account_id == draft["destination_id"]
    assert transfer.outgoing.amount == -10000
    assert transfer.incoming.amount == 10000
    assert transfer.outgoing.comment == draft["comment"]
    assert transfer.incoming.comment == ""
    if fee:
        assert transfer.fee.account_id == draft["source_id"]
        assert transfer.fee.amount == -100
        assert transfer.fee.comment == ""
    else:
        assert transfer.fee_id is None
    for row in AccountMovement.objects.exclude(movement_type="opening"):
        assert row.effective_date == draft["effective_date"]
        assert row.effective_time == draft["effective_time"]
    saved = Submission.objects.get(key=draft["submission_key"])
    assert saved.action == "transfer"
    assert saved.result_id == transfer.pk
    assert_state(owner, 45000 - total, 18000, transfers=1, fees=int(bool(fee)))
    output = StringIO()
    call_command("verify_balances", stdout=output)
    assert output.getvalue().strip() == "checked=2 mismatches=0"


def test_preview_reports_stale_revision_when_posting_between_reads(owner, draft, monkeypatch):
    from transactions import transfers

    original = transfers.project_balance

    def post_before_journal_read(*args, **kwargs):
        monkeypatch.setattr(transfers, "project_balance", original)
        post_transfer(owner, **(draft | {"submission_key": new_submission_key()}))
        return original(*args, **kwargs)

    monkeypatch.setattr(transfers, "project_balance", post_before_journal_read)
    with pytest.raises(ValidationError) as error:
        preview_transfer(owner, **draft)
    assert "revision" in error.value.message_dict
    assert_state(owner, 35000, 18000, transfers=1)


def test_retry_after_a_later_commit_and_new_intent_with_identical_values(owner, draft):
    draft.update(effective_date=owner.budget.local_date(), effective_time=time(23, 59), fee="0,01")
    first = post_transfer(owner, **draft)
    assert_state(owner, Decimal("34999.99"), 18000, transfers=1, fees=1)
    second = post_transfer(
        owner, **(draft | {"submission_key": new_submission_key(), "revision": 3})
    )
    assert second.pk != first.pk
    assert post_transfer(owner, **(draft | {"amount": 10000, "fee": "0.01"})).pk == first.pk
    for changed in (
        {"source_id": draft["destination_id"], "destination_id": draft["source_id"]},
        {"fee": None},
        {"amount": 10001},
        {"comment": "Другое назначение"},
        {"effective_time": time(14)},
        {"effective_date": date(2023, 5, 1)},
    ):
        with pytest.raises(ValidationError) as error:
            post_transfer(owner, **(draft | changed | {"revision": 4}))
        assert "submission_key" in error.value.message_dict
    assert_state(owner, Decimal("24999.98"), 28000, transfers=2, fees=2)


@pytest.mark.parametrize("foreign", [False, True])
def test_retry_cannot_recreate_deleted_or_return_foreign_transfer(owner, draft, foreign):
    original = post_transfer(owner, **draft)
    if foreign:
        other = create_user("foreign_transfer_retry_example")
        copy = draft | {
            "source_id": account(other, "Чужая карта", 45000, 0).pk,
            "destination_id": account(other, "Чужой кошелёк", 8000, 1).pk,
            "submission_key": new_submission_key(),
        }
        unrelated = post_transfer(other, **copy)
        Submission.objects.filter(key=draft["submission_key"]).update(result_id=unrelated.pk)
    else:
        original.delete()
    before = list(Transfer.objects.order_by("pk").values())
    with pytest.raises(ValidationError) as error:
        post_transfer(owner, **(draft | {"revision": 3}))
    assert "submission_key" in error.value.message_dict
    assert list(Transfer.objects.order_by("pk").values()) == before
    assert Budget.objects.get(owner=owner).revision == 3
    assert AccountMovement.objects.filter(account__budget=owner.budget).count() == 4


def test_confirmation_covers_the_fee_key_and_exact_transfer(owner, draft):
    draft.update(amount=45000)
    assert preview_transfer(owner, **draft).confirmation is None
    draft.update(fee="0.01")
    preview = preview_transfer(owner, **draft)
    assert preview.confirmation
    assert preview.source.projected_balance == Decimal("-0.01")
    for changes in (
        {"confirmation": None},
        {"confirmation": "forged"},
        {"fee": "0.02"},
        {"amount": 45001},
        {"comment": "Другой перевод"},
        {"submission_key": new_submission_key()},
    ):
        with pytest.raises(ValidationError) as error:
            post_transfer(owner, **(draft | {"confirmation": preview.confirmation} | changes))
        assert "confirmation" in error.value.message_dict
    assert_state(owner)
    saved = post_transfer(owner, **draft, confirmation=preview.confirmation)
    assert post_transfer(owner, **draft).pk == saved.pk
    assert_state(owner, Decimal("-0.01"), 53000, transfers=1, fees=1)


def test_changed_balance_requires_fresh_overdraft_confirmation(owner, draft):
    overdrawn = draft | {"amount": 46000}
    old = preview_transfer(owner, **overdrawn)
    assert old.confirmation
    post_transfer(owner, **(draft | {"submission_key": new_submission_key()}))
    overdrawn["revision"] = 3
    with pytest.raises(ValidationError) as error:
        post_transfer(owner, **overdrawn, confirmation=old.confirmation)
    assert "confirmation" in error.value.message_dict
    assert_state(owner, 35000, 18000, transfers=1)
    fresh = preview_transfer(owner, **overdrawn)
    assert fresh.source.projected_balance == -11000
    post_transfer(owner, **overdrawn, confirmation=fresh.confirmation)
    assert_state(owner, -11000, 64000, transfers=2)


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 0},
        {"amount": -1},
        {"amount": "0.001"},
        {"amount": 0.1},
        {"amount": "9999999999.99"},  # Destination overflow.
        {"fee": 0},
        {"fee": -1},
        {"fee": "0.001"},
        {"fee": Decimal("NaN")},
        {"effective_date": date(2020, 12, 31)},  # Only the sender is open.
        {"effective_time": time(14, tzinfo=UTC)},
        {"comment": "x" * 1001},
        {"submission_key": "invalid"},
        {"revision": 1},
    ],
)
def test_invalid_transfer_changes_nothing(owner, draft, changes):
    for action in (preview_transfer, post_transfer):
        with pytest.raises(ValidationError):
            action(owner, **(draft | changes))
    assert_state(owner)


def test_distinct_accounts_and_no_future_transfers(owner, draft):
    for changes in (
        {"destination_id": draft["source_id"]},
        {"effective_date": owner.budget.local_date() + timedelta(days=1)},
    ):
        for action in (preview_transfer, post_transfer):
            with pytest.raises(ValidationError):
                action(owner, **(draft | changes))
    assert_state(owner)


@pytest.mark.parametrize("endpoint", ["source_id", "destination_id"])
def test_unavailable_accounts_and_damaged_journal_block_both_actions(owner, draft, endpoint):
    foreign = account(create_user("outside_transfer_example"), "Чужой", 500, 0)
    for action in (preview_transfer, post_transfer):
        with pytest.raises(Http404):
            action(owner, **(draft | {endpoint: foreign.pk}))
    target = Account.objects.filter(pk=draft[endpoint])
    opening = AccountMovement.objects.get(account_id=draft[endpoint])
    AccountMovement.objects.filter(pk=opening.pk).update(amount=0)
    target.update(archived_at=timezone.now(), is_default=False, current_balance=0)
    for action in (preview_transfer, post_transfer):
        with pytest.raises(Http404):
            action(owner, **draft)
    target.update(
        archived_at=None, current_balance=opening.amount, is_default=endpoint == "source_id"
    )
    AccountMovement.objects.filter(account_id=draft[endpoint]).update(amount=10)
    for action in (preview_transfer, post_transfer):
        with pytest.raises(ValidationError):
            action(owner, **draft)
    assert_state(owner)


def test_inactive_and_anonymous_users_have_no_access(owner, draft):
    User.objects.filter(pk=owner.pk).update(is_active=False)
    for user in (owner, AnonymousUser()):
        for action in (preview_transfer, post_transfer):
            with pytest.raises(PermissionDenied):
                action(user, **draft)
    assert_state(owner)


@pytest.mark.parametrize("model", [AccountMovement, Submission])
def test_failure_inside_transfer_rolls_back_and_allows_retry(owner, draft, monkeypatch, model):
    draft.update(fee=100)
    save = model.save

    def interrupt(self, *args, **kwargs):
        save(self, *args, **kwargs)
        raise RuntimeError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(model, "save", interrupt)
        with pytest.raises(RuntimeError, match="interrupted"):
            post_transfer(owner, **draft)
    assert_state(owner)
    post_transfer(owner, **draft)
    assert_state(owner, 34900, 18000, transfers=1, fees=1)


@pytest.mark.parametrize("same_key", [True, False])
def test_concurrent_transfers_apply_once_per_revision(owner, draft, same_key):
    start = Barrier(2, timeout=10)
    draft.update(fee=100)

    def submit(data):
        try:
            start.wait()
            return post_transfer(owner, **data).pk
        except ValidationError as error:
            assert "revision" in error.message_dict
            return None
        finally:
            connections.close_all()

    second = draft if same_key else draft | {"submission_key": new_submission_key()}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(submit, [draft, second]))
    assert results.count(Transfer.objects.get().pk) == (2 if same_key else 1)
    assert_state(owner, 34900, 18000, transfers=1, fees=1)
