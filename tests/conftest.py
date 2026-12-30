from datetime import time

import pytest
from django.db import transaction

from budgets.models import Budget
from envelopes.models import EnvelopeEntry, FundingEvent
from shared.money import parse_money


@pytest.fixture
def allocate():
    """Seed a standalone allocation without manufacturing a cash movement."""

    @transaction.atomic
    def seed(envelope, amount, *, day=None, at=time(9)):
        value = parse_money(amount)
        assert value > 0
        budget = Budget.objects.select_for_update().get(pk=envelope.budget_id)
        budget.revision += 1
        budget.save(update_fields=["revision"])
        event = FundingEvent.objects.create(
            budget=budget,
            kind=FundingEvent.Kind.TOP_UP,
            budget_revision=budget.revision,
            effective_date=day or budget.local_date(),
            effective_time=at,
        )
        EnvelopeEntry.objects.create(event=event, envelope=envelope, amount=value)
        return event

    return seed
