"""Report first. Apply only an exact reviewed catalogue within one locked budget."""

import hashlib
import json
from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from budgets.models import Budget
from categories.models import LegacyCategoryMap
from envelopes.models import Envelope, EnvelopeSubcategory, EnvelopeVersion
from shared.names import normalized_name


def plan(budget: Budget) -> list[dict]:
    roots = {}
    envelopes = {
        e.key: e
        for e in budget.envelopes.filter(archived_at=None).annotate(key=normalized_name("name"))
    }
    rows = []
    for c in budget.expense_categories.annotate(key=normalized_name("name")).order_by("pk"):
        if c.parent_id:
            continue
        target = envelopes.get(c.key) if not c.archived_at else None
        issue = bool(target and target.envelope_type != c.spending_type) or bool(
            c.default_envelope_id and (not target or target.pk != c.default_envelope_id)
        )
        roots[c.pk] = target
        rows.append(
            dict(
                category=c.pk,
                name=c.name,
                kind=c.spending_type,
                archived=bool(c.archived_at),
                target=target.pk if target else None,
                action="review" if issue else "match" if target else "create",
            )
        )
    for c in budget.expense_categories.exclude(parent_id=None).order_by("pk"):
        target = roots.get(c.parent_id)
        issue = (
            c.parent_id not in roots
            or c.exclude_from_parent
            or (c.default_envelope_id and (not target or c.default_envelope_id != target.pk))
        )
        if target and target.subcategories.filter(archived_at=None, name__iexact=c.name).exists():
            issue = True
        rows.append(
            dict(
                category=c.pk,
                parent=c.parent_id,
                name=c.name,
                archived=bool(c.archived_at),
                action="review" if issue else "child",
            )
        )
    return rows


def apply_plan(budget: Budget, rows: list[dict]) -> None:
    if any(row["action"] == "review" for row in rows):
        raise CommandError("Resolve conflicting links, names or exclusions first.")
    categories = budget.expense_categories.in_bulk()
    roots = {}
    now = timezone.now()
    for row in rows:
        c = categories[row["category"]]
        child = None
        if c.parent_id:
            root = roots[c.parent_id]
            child = EnvelopeSubcategory(
                envelope=root, name=c.name, icon_id=c.icon_id, archived_at=c.archived_at
            )
            child.full_clean()
            child.save()
        else:
            if row["target"]:
                root = budget.envelopes.get(pk=row["target"], archived_at=None)
            else:
                root = Envelope(
                    budget=budget,
                    name=c.name,
                    envelope_type=c.spending_type,
                    icon_id=c.icon_id,
                    color_id=c.color_id,
                    archived_at=c.archived_at,
                )
                root.full_clean()
                root.save()
                EnvelopeVersion.objects.create(
                    envelope=root,
                    budget_revision=budget.revision + 1,
                    effective_date=budget.local_date(now),
                    created_at=now,
                    name=root.name,
                    envelope_type=root.envelope_type,
                )
            roots[c.pk] = root
        LegacyCategoryMap.objects.create(
            category=c, envelope=root, subcategory=child, reviewed_revision=budget.revision
        )
    if rows:
        budget.revision += 1
        budget.save(update_fields=["revision"])


class Command(BaseCommand):
    help = "Inspect a single budget locally. Supply the reviewed digest to create its mappings."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--budget", type=int, required=True)
        parser.add_argument("--apply", metavar="REVIEWED_DIGEST")

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        budget = Budget.objects.select_for_update().get(pk=options["budget"])
        mappings = LegacyCategoryMap.objects.filter(category__budget=budget)
        if mappings.exclude(envelope__budget=budget).exists():
            raise CommandError("Cross-budget mapping requires manual review.")
        mapped = mappings.count()
        if mapped:
            if mapped != budget.expense_categories.count():
                raise CommandError("Partial mapping requires manual review.")
            self.stdout.write(f"Already mapped: {mapped}")
            return
        rows = plan(budget)
        report = json.dumps([budget.pk, budget.revision, rows], ensure_ascii=False)
        digest = hashlib.sha256(report.encode()).hexdigest()
        if options["apply"] is None:
            self.stdout.write(report)
            self.stdout.write(digest)
            return
        if options["apply"] != digest:
            raise CommandError("Stale report. Review the current budget before applying.")
        apply_plan(budget, rows)
        self.stdout.write(f"Mapped: {len(rows)}")
