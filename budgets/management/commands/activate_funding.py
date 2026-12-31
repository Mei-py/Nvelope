"""Verify an upgraded budget and record the D403 reporting boundary exactly once."""

from argparse import ArgumentParser
from io import StringIO
from typing import Any

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction
from django.db.models import F, Q, Sum
from django.utils import timezone

from budgets.models import Budget
from categories.models import LegacyCategoryMap
from envelopes.funding import ZERO, Position, position


def _check_catalogue(budget: Budget) -> None:
    # A previous review is authoritative even if the envelope was subsequently renamed.
    if budget.expense_categories.filter(legacy_map__isnull=True).exists():
        raise CommandError("Incomplete category inventory. Review map_expense_categories first.")
    links = LegacyCategoryMap.objects.filter(
        Q(category__budget=budget)
        | Q(envelope__budget=budget)
        | Q(subcategory__envelope__budget=budget)
    )
    root = Q(category__parent=None, subcategory=None)
    child = Q(
        category__parent__budget=budget,
        category__parent__parent=None,
        category__parent__legacy_map__envelope=F("envelope"),
        subcategory__envelope=F("envelope"),
    )
    valid = (
        Q(category__budget=budget, envelope__budget=budget, category__exclude_from_parent=False)
        & (root | child)
        & (Q(category__default_envelope=None) | Q(category__default_envelope=F("envelope")))
        & Q(reviewed_revision__lt=budget.revision)
    )
    if links.exclude(valid).exists():
        raise CommandError("Conflicting category mappings require review.")
    if budget.envelopes.filter(
        Q(versions__isnull=True) | Q(versions__budget_revision__gt=budget.revision)
    ).exists():
        raise CommandError("Incomplete or inconsistent envelope versions.")


def _check_balances(budget: Budget) -> None:
    # The verifier checks the complete cash and funding journals without printing records.
    call_command("verify_balances", stdout=StringIO())
    totals = budget.accounts.aggregate(
        included=Sum("current_balance", filter=Q(include_in_budget=True), default=ZERO),
        excluded=Sum("current_balance", filter=Q(include_in_budget=False), default=ZERO),
    )
    projected = position(budget)
    previous = Position(totals["included"], projected.assigned)
    # Compare signed differences. An excluded overdraft can turn a surplus into a shortfall.
    if projected.remainder - previous.remainder != totals["excluded"] or (
        projected.free - projected.gap != previous.free - previous.gap + totals["excluded"]
    ):
        raise CommandError("Funding comparison failed.")


class Command(BaseCommand):
    help = "Check a single upgraded budget. Supply its reviewed revision to activate funding."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--budget", type=int, required=True)
        parser.add_argument("--apply", type=int, metavar="REVISION")

    def handle(self, *args: Any, **options: Any) -> str:
        try:
            with transaction.atomic():
                budget = Budget.objects.select_for_update().get(pk=options["budget"])
                if budget.free_funds_started_at is not None:
                    return f"Already active revision={budget.free_funds_start_revision}"
                revision = options["apply"]
                if revision is not None and revision != budget.revision:
                    raise CommandError("Stale revision. Review the current budget before applying.")
                _check_catalogue(budget)
                _check_balances(budget)
                if revision is None:
                    return f"Ready revision={budget.revision} comparison=ok"
                budget.revision += 1
                budget.free_funds_started_at = timezone.now()
                budget.free_funds_start_date = budget.local_date(budget.free_funds_started_at)
                budget.free_funds_start_revision = budget.revision
                budget.save(
                    update_fields=[
                        "revision",
                        "free_funds_started_at",
                        "free_funds_start_date",
                        "free_funds_start_revision",
                    ]
                )
                return f"Activated revision={budget.revision} comparison=ok"
        except Budget.DoesNotExist:
            raise CommandError("Budget not found.") from None
        except DatabaseError:
            raise CommandError("Funding activation failed.") from None
