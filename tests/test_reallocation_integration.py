"""Exercise shared funding preferences, restoration and concurrent confirmations."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from django.db import connections
from django.test import Client
from django.urls import reverse
from test_reallocation import confirm, draft, post, seed
from test_reallocation import owner as owner
from test_standalone_funding import account, envelope, revision

from envelopes.funding import balances
from envelopes.lifecycle import confirm_lifecycle, preview_lifecycle
from envelopes.models import FundingEvent, PaymentSchedule
from envelopes.payments import create_payment

pytestmark = pytest.mark.django_db(transaction=True)


def test_shared_period_and_restore_preserve_bill_assignment(owner, client, allocate):
    account(owner, "Card", 30000)
    home = seed(owner, allocate, "Home", 10000, "required")
    target = envelope(owner, "Replacement", "required")
    budget = owner.budget
    budget.refresh_from_db()
    day = budget.local_date()
    bill = create_payment(budget, home, "Rent", 8000, day + timedelta(days=4), "monthly")
    start = post(client, "start")
    response = client.post(
        reverse("allocation_draft"),
        dict(
            key=start["key"],
            revision=start["revision"],
            period="next_month",
            remember=1,
            action="fill",
        ),
    )
    assert response.status_code == 200
    data = draft(client, home, archive=1)
    assert data["period"] == "next_month"
    data.update({f"amount_{target}": 10000, f"link_{bill.schedule_id}": target, "period": "custom"})
    assert not post(client, "preview", data)["complete"]
    data["end"] = (day + timedelta(days=5)).isoformat()
    reviewed = post(client, "preview", data)
    assert not reviewed["needs_ack"] and reviewed["outstanding"] == 800000
    assert client.get(reverse("allocation")).context["period"] == "custom"
    assert post(client, "start")["period"] == "custom"
    confirm(client, reviewed)
    restore = dict(revision=revision(owner), action="restore")
    proposal = preview_lifecycle(owner, home, **restore)
    confirm_lifecycle(owner, home, confirmation=proposal.confirmation, **restore)
    assert balances(budget) == {home: 0, target: 10000}
    assert PaymentSchedule.objects.get(pk=bill.schedule_id).envelope_id == target
    history = client.get(reverse("envelope_history", args=[home])).json()
    (move,) = [row for row in history["movements"] if row["type"] == "reallocation"]
    assert move["split"]["total"] == "10000.00"


@pytest.mark.parametrize("same", [True, False])
def test_simultaneous_confirmations(owner, client, allocate, same):
    account(owner, "Card", 10000)
    source = seed(owner, allocate, "Home", 10000)
    a = post(client, "preview", draft(client, source, release=8000))
    b = a if same else post(client, "preview", draft(client, source, release=9000))
    barrier = Barrier(2)

    def submit(proposal):
        try:
            c = Client()
            c.cookies.update(client.cookies)
            barrier.wait(timeout=10)
            return c.post(reverse("reallocation_confirm"), {"token": proposal["token"]}).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(submit, [a, b])) == ([200, 200] if same else [200, 409])
    assert FundingEvent.objects.filter(kind="reallocation").count() == 1
    remaining = balances(owner.budget)[source]
    assert remaining in ({2000} if same else {1000, 2000})
