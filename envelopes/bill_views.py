"""Owned bill catalogue and commands for the envelope dialogs."""

import json
from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpRequest, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST

from budgets.models import Budget
from budgets.transactions import advance_revision, budget_transaction, check_revision
from shared.months import month_navigation, selected_month
from transactions.models import ExpenseLine

from .bill_links import INVALID, LINK_TYPES, apply_bill_links, bill_id, bill_value, new_bill
from .funding import balances
from .lifecycle import deletion_reason
from .models import PaymentOccurrence, PaymentSchedule
from .services import _lookup
from .views import _rejected


def _month_end(start: date, offset: int = 0) -> date:
    year, month = divmod(start.year * 12 + start.month - 1 + offset, 12)
    if year > 9999:
        return date.max
    return date(year, month + 1, monthrange(year, month + 1)[1])


def _catalogue(budget: Budget) -> list:
    singles = {
        (item.schedule_id, item.original_due_date): item
        for item in PaymentOccurrence.objects.filter(
            schedule__budget=budget, version__frequency="once"
        )
        .select_related("version")
        .prefetch_related("expense_lines")
    }
    schedules = (
        PaymentSchedule.objects.filter(budget=budget)
        .prefetch_related("versions")
        .order_by("name", "pk")
    )
    results = []
    today = budget.local_date()
    for schedule in schedules:
        versions = sorted(schedule.versions.all(), key=lambda row: row.effective_date)
        if not versions:
            continue
        version = next((v for v in reversed(versions) if v.effective_date <= today), versions[0])
        single = singles.get((schedule.pk, version.effective_date))
        ended = bool(schedule.end_date and schedule.end_date <= today)
        if single:
            ended = not single.outstanding
        results.append(
            {
                "id": str(schedule.pk),
                "owner": str(schedule.envelope_id) if schedule.envelope_id else None,
                "name": single.name if single else version.name,
                "amount": single.amount if single else version.amount,
                "frequency": version.frequency,
                "date": single.due_date if single else schedule.start_date,
                "ended": ended,
            }
        )
    return results


def _details(budget: Budget, envelope_id: int, first: date) -> dict:
    from .payments import coverage, occurrences

    through = _month_end(first)
    today = budget.local_date()
    if through > _month_end(today, 120):
        raise Http404
    period = month_navigation(first)
    if through == _month_end(today, 120):
        period["next_month"] = None
    covered = {
        item.occurrence.pk: item.covered for item in coverage(budget, through, balances(budget))
    }
    rows = [
        item
        for item in occurrences(budget, through)
        if item.envelope_id == envelope_id and (item.due_date >= first or item.outstanding)
    ]
    history = {}
    for line in (
        ExpenseLine.objects.filter(
            occurrence_id__in=[o.pk for o in rows], movement__account__budget=budget
        )
        .select_related("movement")
        .order_by("movement__effective_date", "pk")
    ):
        history.setdefault(line.occurrence_id, []).append(
            {"date": line.movement.effective_date, "amount": line.amount}
        )
    return {
        **period,
        "due": sum((item.outstanding for item in rows), Decimal("0")),
        "bills": [
            {
                "id": str(item.pk),
                "schedule": str(item.schedule_id),
                "name": item.name,
                "date": item.due_date,
                "amount": item.amount,
                "frequency": item.version.frequency,
                "paid": item.paid,
                "remaining": item.outstanding,
                "covered": covered.get(item.pk, 0),
                "gap": item.outstanding - covered.get(item.pk, 0),
                "late": bool(item.outstanding and item.due_date < today),
                "history": history.get(item.pk, []),
            }
            for item in rows
        ],
    }


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def catalogue(request: HttpRequest) -> JsonResponse:
    # Occurrence generation can insert missing rows, even when balances stay unchanged.
    with budget_transaction(request.user, conflicts={}) as budget:
        return _read_catalogue(request, budget)


def _read_catalogue(request: HttpRequest, budget: Budget) -> JsonResponse:
    data = {"revision": str(budget.revision), "today": budget.local_date()}
    if "envelope" in request.GET:
        try:
            pk = bill_id(request.GET["envelope"])
        except ValidationError:
            raise Http404 from None
        _lookup(budget, pk, lock=False)
        data.update(_details(budget, pk, selected_month(request, budget.local_date())))
    else:
        data["schedules"] = _catalogue(budget)
        data["targets"] = {
            str(pk): name
            for pk, name in budget.envelopes.filter(
                archived_at__isnull=True, envelope_type__in=LINK_TYPES
            ).values_list("pk", "name")
        }
    return JsonResponse(data)


def _command(budget: Budget, data: dict) -> dict:
    from .payments import cancel_payment, delete_unused_series, edit_payment, occurrences

    action = data.get("action")
    if action in ("links", "keep"):
        envelope = None
        if action == "links":
            envelope = _lookup(budget, bill_id(data.get("envelope")), lock=True)
        if apply_bill_links(budget, envelope, data.get("changes")):
            advance_revision(budget)
        if envelope:
            return {
                "bill_ids": [
                    str(pk)
                    for pk in budget.payment_schedules.filter(envelope=envelope).values_list(
                        "pk", flat=True
                    )
                ],
                "delete_hint": deletion_reason(envelope),
            }
        return {}
    if action == "validate":
        draft = new_bill(data.get("new"))
        if not date(1900, 1, 1) <= draft["due_date"] <= _month_end(budget.local_date(), 120):
            raise ValidationError("Проверьте дату платежа.")
        return {"draft": draft}
    if action == "summary":
        ids = data.get("ids")
        drafts = data.get("drafts")
        if not isinstance(ids, list) or not isinstance(drafts, list):
            raise ValidationError(INVALID)
        wanted = {str(bill_id(pk)) for pk in ids}
        selected = [s for s in _catalogue(budget) if s["id"] in wanted]
        if len(selected) != len(ids):
            raise Http404
        selected.extend(new_bill(d) for d in drafts)
        return {
            key: sum(
                (
                    row["amount"]
                    for row in selected
                    if row["frequency"] == key and not row.get("ended")
                ),
                Decimal("0"),
            )
            for key in ("monthly", "once")
        }
    pk = bill_id(data.get("id"))
    if action == "delete_unused" and data.get("confirmed") is True:
        delete_unused_series(budget, pk)
        return {}
    series = data.get("series")
    if type(series) is not bool:
        raise ValidationError(INVALID)
    occurrence = PaymentOccurrence.objects.filter(pk=pk, schedule__budget=budget).first()
    if not occurrence or occurrence.cancelled:
        raise Http404
    if action == "cancel":
        cancel_payment(budget, pk, series=series)
        return {}
    if action not in ("edit", "preview"):
        raise ValidationError(INVALID)
    key = data.get("field")
    value = bill_value(key, data.get("value"))
    edited = edit_payment(budget, pk, series=series, **{key: value})
    if action == "preview":
        through = max(edited.due_date, _month_end(occurrence.original_due_date, 2))
        rows = [edited] + [
            item
            for item in occurrences(budget, through)
            if item.schedule_id == occurrence.schedule_id
            and item.original_due_date > occurrence.original_due_date
        ]
        preview = [
            {
                "name": item.name,
                "date": item.due_date,
                "amount": item.amount,
                "individual": bool(
                    item.individual_amount is not None or item.individual_name or item.revised_date
                ),
            }
            for item in rows[:3]
        ]
        # Run the real series rules inside the same lock, then discard the entire preview.
        transaction.set_rollback(True)
        return {"preview": preview}
    return {}


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def manage(request: HttpRequest) -> JsonResponse:
    try:
        try:
            revision = int(request.POST.get("revision", ""))
            data = json.loads(request.POST.get("command", ""))
        except (ValueError, RecursionError):
            raise ValidationError(INVALID) from None
        if not isinstance(data, dict):
            raise ValidationError(INVALID)
        with budget_transaction(request.user, conflicts={}) as budget:
            check_revision(budget, revision)
            response = _command(budget, data)
            return JsonResponse(
                {
                    **response,
                    "revision": str(revision if "preview" in response else budget.revision),
                }
            )
    except ValidationError as error:
        return _rejected(error)
