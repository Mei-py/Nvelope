"""Block 5 distribution. Drafts never post account or envelope movements."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST, require_safe

from access.models import FundingPeriod, UserPreferences
from access.shell import shell_context
from budgets.models import Budget
from budgets.selectors import get_budget
from shared.money import parse_money
from transactions.services import check_revision, lock_budget, new_submission_key

from .allocations import distribute
from .funding import ZERO, balances, position
from .models import EnvelopeEntry, EnvelopeType
from .payments import autofill, coverage, link_payment, period_end
from .selectors import active_envelope_groups

_SALT = "envelopes.allocation.review"


def queue_prompt(
    request: HttpRequest, amount: Decimal, *, opening: bool = False, revision: int | None = None
) -> None:
    if amount <= 0 or (not opening and amount < 1000):
        return
    pending = request.session.get("allocation_prompts", [])
    pending.append([str(amount), opening, revision or int(request.POST["revision"]) + 1])
    request.session["allocation_prompts"] = pending


@never_cache
@login_required
@require_POST
@transaction.atomic
def warnings(request: HttpRequest) -> JsonResponse:
    budget = lock_budget(request.user)
    needed = _shortfall(budget, balances(budget))
    return JsonResponse({"gap": int(needed * 100), "revision": str(budget.revision)})


def _shortfall(budget: Budget, current: dict[int, Decimal]) -> Decimal:
    through = period_end(budget.local_date(), "days30")
    required = set(
        budget.envelopes.filter(envelope_type=EnvelopeType.REQUIRED, archived_at=None).values_list(
            "pk", flat=True
        )
    )
    return sum(
        (
            x.shortfall
            for x in coverage(budget, through, current)
            if x.occurrence.envelope_id in required
        ),
        ZERO,
    )


@never_cache
@login_required
@require_POST
@transaction.atomic
def prompt(request: HttpRequest) -> JsonResponse:
    pending = request.session.pop("allocation_prompts", [])
    if not pending:
        return JsonResponse({})
    budget = lock_budget(request.user)
    current = balances(budget)
    state = position(budget, current)
    if state.blocked or not state.free:
        return JsonResponse({})
    need = _shortfall(budget, current)
    recent = all(item[-1] == budget.revision - i for i, item in enumerate(reversed(pending)))
    return JsonResponse(
        {
            "entries": pending,
            "recent": recent,
            "free": state.free,
            "need": need,
            "url": reverse("allocation"),
        }
    )


@never_cache
@login_required
@require_safe
def page(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    today = budget.local_date()
    groups = active_envelope_groups(budget)
    amounts = {card.id: card.balance for group in groups for card in group.cards}
    state = position(budget, amounts)
    selected = request.GET.get("envelope", "")
    if selected and selected not in {str(pk) for pk in amounts}:
        raise Http404
    contributions = dict(
        EnvelopeEntry.objects.filter(
            event__budget=budget,
            envelope__budget=budget,
            amount__gt=0,
            event__effective_date__range=(today.replace(day=1), today),
            event__kind__in=["allocation", "opening_savings", "reallocation"],
        )
        .values("envelope_id")
        .annotate(total=Sum("amount"))
        .values_list("envelope_id", "total")
    )
    prefs = getattr(request.user, "preferences", None)
    return render(
        request,
        "envelopes/allocation.html",
        {
            **shell_context(request, "envelopes"),
            "title": "Распределить деньги",
            "allocation_page": True,
            "periods": FundingPeriod.choices,
            "period": getattr(prefs, "funding_period", "days30"),
            "today": today.isoformat(),
            "key": str(new_submission_key()),
            "revision": str(budget.revision),
            "blocked": state.blocked,
            "deficits": any(v < 0 for v in amounts.values()),
            "available": int(state.free * 100),
            "selected": selected,
            "groups": [
                {
                    "name": g.name,
                    "code": g.code,
                    "cards": [
                        (c, contributions.get(c.id, ZERO) if g.code == "savings" else c.spent)
                        for c in g.cards
                    ],
                }
                for g in groups
                if g.cards
            ],
        },
    )


def _values(request: HttpRequest, prefix: str, allowed: set[int]) -> dict[int, Decimal]:
    result = {}
    for key, values in request.POST.lists():
        if not key.startswith(prefix):
            continue
        pk = int(key.removeprefix(prefix))
        if pk not in allowed or pk in result or len(values) != 1:
            raise Http404
        value = parse_money(values[0].strip() or "0")
        if value < 0:
            raise ValidationError("Введите неотрицательную сумму.")
        result[pk] = value
    return result


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
def draft(request: HttpRequest) -> JsonResponse:
    try:
        with transaction.atomic():
            return _preview(request)
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=409)
    except (ValueError, TypeError, OverflowError):
        return JsonResponse({"error": "Проверьте суммы и период."}, status=422)


@sensitive_variables()
def _preview(request: HttpRequest) -> JsonResponse:
    budget = lock_budget(request.user)
    data = request.POST
    check_revision(budget, int(data["revision"]))
    key = UUID(data["key"])
    groups = active_envelope_groups(budget)
    current = {c.id: c.balance for g in groups for c in g.cards}
    state = position(budget, current)
    if state.blocked:
        raise ValidationError("Распределение недоступно. Проверьте остатки.")
    values = _values(request, "amount_", set(current))
    if any(v and current[pk] < 0 for pk, v in values.items()):
        raise ValidationError("Сначала покройте дефицит конверта.")
    required = {c.id for g in groups if g.code == EnvelopeType.REQUIRED for c in g.cards}
    period = data["period"]
    if period not in FundingPeriod.values:
        raise ValidationError("Выберите период.")
    if data.get("remember"):
        UserPreferences.objects.update_or_create(
            user=request.user, defaults={"funding_period": period}
        )
    today = budget.local_date()
    custom = date.fromisoformat(data["end"]) if period == "custom" and data.get("end") else None
    through = period_end(today, period, custom) if period != "custom" or custom else None
    if data.get("action") == "link":
        target = int(data["target"])
        schedule = int(data["schedule"])
        if (
            target not in required
            or not budget.payment_schedules.filter(pk=schedule, envelope=None).exists()
        ):
            raise Http404
        link_payment(budget, schedule, target)
    before = coverage(budget, through, current) if through else []
    if data.get("action") == "fill":
        if not through:
            raise ValidationError("Выберите дату.")
        manual = {pk: v for pk, v in values.items() if data.get(f"manual_{pk}")}
        if sum(manual.values(), ZERO) > state.free:
            raise ValidationError("Уменьшите суммы, введённые вручную.")
        eligible = [
            b
            for b in before
            if b.occurrence.envelope_id in required and current[b.occurrence.envelope_id] >= 0
        ]
        values = autofill(eligible, state.free, manual)
    projected = {pk: parse_money(v + values.get(pk, ZERO)) for pk, v in current.items()}
    after = coverage(budget, through, projected) if through else []
    response = {
        "revision": str(budget.revision),
        "until": date_format(through, "j E Y") if through else "",
        "values": {str(k): int(v * 100) for k, v in values.items()},
        "unlinked": [
            {
                "id": str(b.occurrence.schedule_id),
                "monthly": b.occurrence.version.frequency == "monthly",
                "name": b.occurrence.name,
                "date": date_format(b.occurrence.due_date, "j E Y"),
                "amount": int(b.shortfall * 100),
            }
            for b in before
            if b.occurrence.envelope_id is None
        ],
        "bills": [
            {
                "id": str(a.occurrence.envelope_id),
                "name": a.occurrence.name,
                "date": date_format(a.occurrence.due_date, "j E Y"),
                "need": int(b.shortfall * 100),
                "covered": int(a.covered * 100),
                "gap": int(a.shortfall * 100),
                "paid": int(a.occurrence.paid * 100),
            }
            for b, a in zip(before, after, strict=True)
            if a.occurrence.envelope_id in required
        ],
    }
    if data.get("action") == "review":
        total = sum(values.values(), ZERO)
        if not ZERO < total <= state.free:
            raise ValidationError("Проверьте итоговую сумму распределения.")
        response["groups"] = {
            g.name: sum((values.get(c.id, ZERO) for c in g.cards), ZERO) for g in groups
        }
        response["token"] = signing.dumps(
            [
                request.user.pk,
                budget.revision,
                str(key),
                {str(pk): str(v) for pk, v in values.items() if v},
            ],
            salt=_SALT,
        )
    return JsonResponse(response)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def confirm(request: HttpRequest) -> JsonResponse:
    try:
        owner, revision, key, entries = signing.loads(
            request.POST.get("token", ""), salt=_SALT, max_age=3600
        )
        if owner != request.user.pk:
            raise Http404
        distribute(
            request.user,
            destinations={int(pk): v for pk, v in entries.items()},
            key=UUID(key),
            revision=revision,
        )
    except signing.BadSignature:
        return JsonResponse({"error": "Проверьте распределение ещё раз."}, status=422)
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=409)
    messages.success(request, "Деньги распределены.")
    return JsonResponse({"url": reverse("envelopes")})
