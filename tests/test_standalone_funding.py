from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import connections
from django.http import Http404
from django.utils import timezone

from access.services import create_user
from accounts.services import (
    correct_opening,
    create_account,
    new_creation_key,
    preview_opening_correction,
)
from envelopes.allocations import allocate, opening_savings, reallocate
from envelopes.funding import balances, position, spent
from envelopes.models import Envelope, EnvelopeEntry, FundingEvent
from envelopes.services import EnvelopeDraft, create_envelope
from transactions.models import TransactionRevision
from transactions.services import post_expense, preview_expense

pytestmark = pytest.mark.django_db
OPENING = date(2024, 1, 1)


def revision(user):
    user.budget.refresh_from_db()
    return user.budget.revision


def submission(user):
    return dict(key=uuid4(), revision=revision(user))


def account(user, name, amount):
    return create_account(
        user,
        name=name,
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=amount,
        opening_date=OPENING,
        creation_key=new_creation_key(),
        revision=revision(user),
    )


def envelope(user, name, kind="everyday"):
    return create_envelope(
        user,
        revision=revision(user),
        draft=EnvelopeDraft(
            name=name,
            envelope_type=kind,
            icon_id="food-cart",
            color_id="17",
            target_amount=100000 if kind == "savings" else None,
        ),
    ).pk


@pytest.fixture
def owner():
    user = create_user("assignment_example")
    account(user, "Карта", 50000)
    return user


def test_opening_assignment_retry_and_release(owner, monkeypatch):
    vacation = envelope(owner, "Отпуск", "savings")
    health = envelope(owner, "Здоровье", "reserve")
    food = envelope(owner, "Продукты")
    allocate(owner, envelope_id=vacation, amount=10000, **submission(owner))
    data = submission(owner)
    midnight = datetime.combine(owner.budget.local_date() + timedelta(days=1), time())
    confirmed_at = timezone.make_aware(midnight, timezone=ZoneInfo(owner.budget.timezone))
    monkeypatch.setattr(timezone, "now", lambda: confirmed_at.astimezone(UTC))
    event = opening_savings(owner, destinations={vacation: 20000, health: "500,01"}, **data)
    assert event.kind == FundingEvent.Kind.OPENING_SAVINGS
    assert event.effective_date == midnight.date()
    assert event.effective_time == time()
    assert event.recorded_at == confirmed_at
    assert event.budget_revision == data["revision"] + 1
    assert event.line_id is event.movement_id is None
    assert position(owner.budget).free == Decimal("19499.99")
    assert (
        opening_savings(owner, destinations={health: "500.01", vacation: "20000.00"}, **data)
        == event
    )
    with pytest.raises(ValidationError, match="Ключ"):
        opening_savings(owner, destinations={vacation: 20000, health: 500}, **data)

    data = submission(owner)
    move = dict(
        source_id=vacation, destinations={food: 3000, health: 2000}, release="0.01", comment="Май"
    )
    event = reallocate(owner, **move, **data)
    assert event.kind == FundingEvent.Kind.REALLOCATION
    assert event.comment == "Май"
    assert dict(event.entries.values_list("envelope_id", "amount")) == {
        vacation: Decimal("-5000.01"),
        food: 3000,
        health: 2000,
    }
    assert position(owner.budget).free == 19500
    release = reallocate(
        owner, source_id=health, destinations={}, release=2500, **submission(owner)
    )
    assert release.entries.get().amount == -2500
    assert reallocate(owner, **move, **data) == event
    with pytest.raises(ValidationError, match="Ключ"):
        reallocate(owner, **(move | {"release": "0.02"}), **data)
    assert revision(owner) == data["revision"] + 2
    assert position(owner.budget).free == 22000
    assert position(owner.budget).cash == 50000
    assert owner.budget.accounts.get().movements.count() == 1
    assert TransactionRevision.objects.filter(budget=owner.budget).count() == 1
    assert not spent(owner.budget, event.effective_date)


def test_gap_allows_separate_partial_and_full_coverage(owner):
    vacation = envelope(owner, "Отпуск", "savings")
    food = envelope(owner, "Продукты")
    opening_savings(owner, destinations={vacation: 30000}, **submission(owner))
    card = owner.budget.accounts.get()
    change = dict(opening_amount=10000, opening_date=OPENING, revision=revision(owner))
    token = preview_opening_correction(owner, card.pk, **change).token
    correct_opening(owner, card.pk, **change, confirmation=token)
    assert position(owner.budget).gap == 20000
    draft = dict(
        account_id=card.pk,
        envelope_id=food,
        amount=1500,
        defer_coverage=True,
        effective_date=OPENING,
        effective_time=time(10),
        submission_key=uuid4(),
        revision=revision(owner),
    )
    purchase = post_expense(owner, **draft)
    assert position(owner.budget).gap == 21500
    with pytest.raises(ValidationError):
        allocate(owner, envelope_id=food, amount=1, **submission(owner))
    for amount, deficit in [(1000, 500), (500, 0)]:
        move = dict(source_id=vacation, destinations={food: amount}, **submission(owner))
        event = reallocate(owner, **move)
        assert reallocate(owner, **move) == event
        assert balances(owner.budget)[food] == -deficit
        assert position(owner.budget).gap == 20000 + deficit
        assert position(owner.budget).cash == 8500
    assert post_expense(owner, **draft) == purchase
    assert spent(owner.budget, OPENING) == {food: 1500}
    assert balances(owner.budget)[vacation] == 28500
    assert card.movements.count() == 2


def test_overdraft_blocks_allocations_even_with_free_funds(owner):
    wallet = account(owner, "Кошелёк", 50)
    food = envelope(owner, "Продукты")
    health = envelope(owner, "Здоровье", "reserve")
    allocate(owner, envelope_id=food, amount=150, **submission(owner))
    draft = dict(
        account_id=wallet.pk,
        envelope_id=food,
        amount=150,
        effective_date=OPENING,
        effective_time=time(12),
        submission_key=uuid4(),
        revision=revision(owner),
    )
    token = preview_expense(owner, **draft).confirmation
    post_expense(owner, **draft, confirmation=token)
    assert position(owner.budget).free == 49900
    with pytest.raises(ValidationError):
        allocate(owner, envelope_id=food, amount=10, **submission(owner))
    with pytest.raises(ValidationError):
        opening_savings(owner, destinations={health: 10}, **submission(owner))


def test_bounds_ownership_archive_and_required_confirmation(owner):
    rent = envelope(owner, "Аренда", "required")
    food = envelope(owner, "Продукты")
    health = envelope(owner, "Здоровье", "reserve")
    spare = envelope(owner, "Запас", "reserve")
    Envelope._base_manager.filter(pk=spare).update(archived_at=timezone.now())
    foreign = envelope(create_user("another_assignment"), "Продукты")
    data = submission(owner)
    with pytest.raises(PermissionDenied):
        allocate(AnonymousUser(), envelope_id=rent, amount=1, **data)
    with pytest.raises(ValidationError):
        opening_savings(owner, destinations={health: 1, food: 1}, **data)
    with pytest.raises(ValidationError):
        opening_savings(owner, destinations={health: "50000.01"}, **data)
    allocate(owner, envelope_id=rent, amount=1000, **data)
    move = dict(source_id=rent, **submission(owner))
    for pk in [foreign, spare]:
        with pytest.raises(Http404):
            reallocate(owner, destinations={health: 5, pk: 5}, **move)
        with pytest.raises(Http404):
            reallocate(owner, source_id=pk, destinations={health: 5}, **submission(owner))
    for destinations, release in [
        ({rent: 1}, 0),
        ({food: 0}, 0),
        ({food: "1000.01"}, 0),
        ({food: 999}, "1.01"),
        ({food: 1}, -1),
        ({food: 1.01}, 0),
        ({food: "0.001"}, 0),
        ({}, 0),
    ]:
        with pytest.raises(ValidationError):
            reallocate(
                owner, destinations=destinations, release=release, confirm_required=True, **move
            )
    with pytest.raises(ValidationError, match="Подтвердите"):
        reallocate(owner, destinations={food: 1000}, **move)
    assert balances(owner.budget) == {rent: 1000}
    reallocate(owner, destinations={food: 1000}, confirm_required=True, **move)
    assert balances(owner.budget) == {rent: 0, food: 1000}


def test_reallocation_rolls_back_all_entries(owner, monkeypatch):
    food = envelope(owner, "Продукты")
    health = envelope(owner, "Здоровье", "reserve")
    allocate(owner, envelope_id=food, amount=250, **submission(owner))
    data = submission(owner)

    def fail(*args):
        assert EnvelopeEntry.objects.count() == 3
        raise RuntimeError("interrupted")

    monkeypatch.setattr("envelopes.allocations.finish_posting", fail)
    with pytest.raises(RuntimeError, match="interrupted"):
        reallocate(owner, source_id=food, destinations={health: 250}, **data)
    assert balances(owner.budget) == {food: 250}
    assert revision(owner) == data["revision"]
    assert not owner.budget.submissions.filter(key=data["key"]).exists()
    assert owner.budget.funding_events.count() == 1


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("retry", [True, False])
def test_concurrent_withdrawals_use_one_locked_revision(owner, retry):
    food = envelope(owner, "Продукты")
    health = envelope(owner, "Здоровье", "reserve")
    allocate(owner, envelope_id=food, amount=1000, **submission(owner))
    first = submission(owner)
    second = first if retry else submission(owner)
    barrier = Barrier(2)

    def withdraw(data):
        try:
            barrier.wait(timeout=10)
            return reallocate(owner, source_id=food, destinations={health: 1000}, **data).pk
        except ValidationError as error:
            return next(iter(error.message_dict))
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(withdraw, [first, second], timeout=20))
    winner = owner.budget.funding_events.get(kind="reallocation").pk
    assert set(results) == ({winner} if retry else {winner, "revision"})
    assert balances(owner.budget) == {food: 0, health: 1000}
    assert revision(owner) == first["revision"] + 1
