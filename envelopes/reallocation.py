"""One reviewed envelope split, optionally archiving the source and moving bills."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from django.core.exceptions import ValidationError
from django.http import Http404
from django.utils.formats import date_format

from access.models import FundingPeriod
from accounts.templatetags.account_display import rub
from budgets.models import Budget
from shared.money import parse_money
from transactions.models import Submission, SubmissionAction
from transactions.services import check_revision, finish_posting, validate_submission

from .allocations import record_assignment
from .funding import ZERO, Position, assigned, balances, position
from .lifecycle import archive_after_split
from .models import Envelope, EnvelopeType, PaymentOccurrence
from .payments import active_links, link_payment, occurrences, period_end, projected_coverage

LINKABLE = {EnvelopeType.REQUIRED, EnvelopeType.EVERYDAY, EnvelopeType.DISCRETIONARY}
ACTION = SubmissionAction.REALLOCATION


def summary(state: Position, amounts: dict[int, Decimal]) -> dict:
    deficit = -sum((v for v in amounts.values() if v < ZERO), ZERO)
    return dict(free=int(state.free * 100), gap=int(state.gap * 100), deficit=int(deficit * 100))


def _amount(raw: str) -> Decimal:
    value = parse_money(raw.strip() or "0")
    if value < ZERO:
        raise ValidationError("Сумма не может быть отрицательной.")
    return value


def _fields(data: dict, prefix: str, allowed: set[int]) -> dict[int, str]:
    result = {}
    for key, raw in data.items():
        if key.startswith(prefix):
            pk = int(key.removeprefix(prefix))
            if pk not in allowed or pk in result:
                raise Http404
            result[pk] = raw
    return result


def _explain(
    names: dict[int, Envelope],
    before: dict[int, Decimal],
    entries: dict[int, Decimal],
    release: Decimal,
    gap: Decimal,
) -> str:
    notes = []
    left = gap
    for pk, amount in entries.items():
        current = before.get(pk, ZERO)
        if current >= ZERO or amount <= ZERO:
            continue
        used = min(amount, -current)
        left = max(ZERO, left - used)
        after = current + amount
        result = (
            f"Ещё не хватает {rub(-after)}"
            if after < ZERO
            else f"На покупки останется {rub(after)}"
        )
        notes.append(f"«{names[pk].name}» · На покрытие дефицита — {rub(used)}. {result}.")
    if release and left:
        used = min(release, left)
        notes.append(
            f"Из {rub(release)} на покрытие нехватки пойдёт {rub(used)}. В свободные вернётся {rub(release - used)}."
        )
    elif gap and left == gap:
        notes.append("После переноса нехватка в бюджете останется прежней.")
    return " ".join(notes)


@dataclass
class Proposal:
    source: int
    archive: bool
    entries: dict[int, Decimal]
    links: dict[int, int | None]
    result: dict


def _bill_preview(
    items: list[PaymentOccurrence],
    source: int,
    before: dict[int, Decimal],
    after: dict[int, Decimal],
    links: dict[int, int | None],
) -> dict:
    # Check withdrawals and all pools whose obligations change. A plain top-up
    # elsewhere must not trigger a warning for a one-kopeck rounding shift.
    affected = {source, *(pk for pk in links.values() if pk is not None)}
    items = [row for row in items if row.envelope_id in affected]
    previous = projected_coverage(items, before, {})
    # Same-day bills can change group order when the schedule changes envelope.
    proposed = {x.occurrence.pk: x for x in projected_coverage(items, after, links)}
    shortfalls = []
    needs_ack = False
    total = ZERO
    for old in previous:
        row = old.occurrence
        new = proposed[row.pk]
        if row.envelope_id == source:
            total += row.outstanding
        if new.shortfall:
            needs_ack |= new.shortfall > old.shortfall
            shortfalls.append(
                dict(
                    name=row.name,
                    date=date_format(row.due_date, "j E Y"),
                    amount=int(new.shortfall * 100),
                    unlinked=links.get(row.schedule_id, row.envelope_id) is None,
                )
            )
    return dict(
        safe=int(max(ZERO, before.get(source, ZERO) - total) * 100),
        outstanding=int(total * 100),
        shortfalls=shortfalls,
        shortfall_total=sum(item["amount"] for item in shortfalls),
        needs_ack=needs_ack,
    )


def project(budget: Budget, data: dict, today: date) -> Proposal:
    """Rebuild the complete preview under the budget lock, including bill changes."""
    check_revision(budget, int(data["revision"]))
    validate_submission(budget.owner, UUID(data["key"]), data.get("comment", ""))
    source = int(data["source"])
    archive = data.get("archive") == "1"
    if data.get("archive", "0") not in {"0", "1"}:
        raise ValidationError("Проверьте параметры переноса.")
    active = {e.pk: e for e in budget.envelopes.filter(archived_at=None)}
    if source not in active:
        raise Http404
    before = balances(budget)
    available = before.get(source, ZERO)
    if available < ZERO or (not archive and not available):
        raise ValidationError("Для переноса нужен положительный остаток.")
    raw = _fields(data, "amount_", set(active) - {source})
    release = _amount(data.get("release", ""))
    entries = {pk: v for pk, x in raw.items() if (v := _amount(x))}
    total = parse_money(sum(entries.values(), release))
    if total:
        entries[source] = -total
    remaining = available - total
    after = before.copy()
    for pk, value in entries.items():
        after[pk] = parse_money(before.get(pk, ZERO) + value)
    state = position(budget, before)
    projected = Position(state.cash, assigned(after))
    complete = remaining >= ZERO and (remaining == ZERO if archive else total > ZERO)

    period = data.get("period", FundingPeriod.DAYS30)
    custom = (
        date.fromisoformat(data["end"])
        if period == FundingPeriod.CUSTOM and data.get("end")
        else None
    )
    through = (
        None if period == FundingPeriod.CUSTOM and not custom else period_end(today, period, custom)
    )
    items = occurrences(budget, through or today, include_materialized=True)
    required = {
        pk for pk, s in active_links(budget, today, items).items() if s.envelope_id == source
    }
    links = {}
    for pk, raw_link in _fields(data, "link_", required if archive else set()).items():
        if not raw_link:
            continue
        target = None if raw_link == "none" else int(raw_link)
        if target is not None and (
            target not in active or target == source or active[target].envelope_type not in LINKABLE
        ):
            raise Http404
        links[pk] = target
    if required and (not through or (archive and links.keys() != required)):
        complete = False
    bill_data = _bill_preview(
        [row for row in items if through and row.due_date <= through], source, before, after, links
    )
    result = dict(
        **summary(projected, after),
        **bill_data,
        has_bills=bool(required),
        through=date_format(through, "j E Y") if through else "",
        after={str(pk): int(after.get(pk, ZERO) * 100) for pk in [source, *raw]},
        progress={
            str(pk): round(after.get(pk, ZERO) * 100 / active[pk].target_amount)
            for pk in [source, *raw]
            if active[pk].target_amount
        },
        effect=_explain(active, before, entries, release, state.gap),
        total=int(total * 100),
        remaining=int(remaining * 100),
        complete=complete,
    )
    if remaining < ZERO:
        result["error"] = f"Уменьшите сумму на {rub(-remaining)}."
    return Proposal(source, archive, entries, links, result)


def post(
    budget: Budget, proposal: Proposal, key: UUID, digest: str, local: datetime, comment: str
) -> None:
    if proposal.entries:
        event = record_assignment(budget, local, ACTION, proposal.entries, comment)
    if not proposal.archive:
        finish_posting(budget, key, ACTION, digest, event.pk)
        return
    for pk, target in proposal.links.items():
        link_payment(budget, pk, target, advance=False)
    # Archive writes the version and advances the same budget revision once.
    archive_after_split(budget, proposal.source, local)
    Submission.objects.create(
        budget=budget,
        key=key,
        action=ACTION,
        digest=digest,
        result_id=event.pk if proposal.entries else proposal.source,
    )
