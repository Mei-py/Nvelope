"""Owner-scoped previews and replay-safe confirmation for manual reallocation."""

import hashlib
import json
import re
from uuid import UUID
from zoneinfo import ZoneInfo

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404, HttpRequest, JsonResponse
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST

from access.models import FundingPeriod, UserPreferences
from budgets.models import Budget
from transactions.services import lock_budget, new_submission_key, saved_result_id

from .funding import position
from .payments import active_links, occurrences
from .reallocation import ACTION, LINKABLE, post, project, summary
from .selectors import active_envelope_groups

_SALT = "envelopes.reallocation"
_REVIEW = "Проверьте перераспределение ещё раз."
_DRAFT_FIELDS = {"key", "revision", "source", "release", "comment", "archive", "period", "end"}


def _read_fields(request: HttpRequest, *, draft: bool = False) -> dict[str, str]:
    allowed = _DRAFT_FIELDS if draft else {"token", "ack"}
    data = {}
    for field, values in request.POST.lists():
        if field == "csrfmiddlewaretoken":
            continue
        dynamic = draft and re.fullmatch(r"(?:amount|link)_[1-9][0-9]{0,18}", field)
        if len(values) != 1 or (field not in allowed and not dynamic):
            raise ValidationError(_REVIEW)
        data[field] = values[0]
    return data


def _digest(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _invalid(error: ValidationError) -> JsonResponse:
    stale = "revision" in getattr(error, "error_dict", {})
    return JsonResponse({"error": error.messages[0]}, status=409 if stale else 400)


def _period(request: HttpRequest) -> str:
    return getattr(
        getattr(request.user, "preferences", None), "funding_period", FundingPeriod.DAYS30
    )


def _schedules(budget: Budget) -> list:
    today = budget.local_date()
    items = occurrences(budget, today, include_materialized=True)
    earliest = {}
    for item in items:
        if item.outstanding:
            earliest.setdefault(item.schedule_id, item)
    result = []
    for pk, schedule in active_links(budget, today, items).items():
        row = earliest.get(pk)
        result.append(
            dict(
                id=str(pk),
                envelope_id=str(schedule.envelope_id),
                name=row.name if row else schedule.name,
                due_date=date_format(row.due_date, "j E Y") if row else "",
                amount=int(row.amount * 100) if row else 0,
                paid=int(row.paid * 100) if row else 0,
                outstanding=int(row.outstanding * 100) if row else 0,
            )
        )
    return result


@never_cache
@login_required
@require_POST
@transaction.atomic
def start(request: HttpRequest) -> JsonResponse:
    budget = lock_budget(request.user)
    schedules = _schedules(budget)
    linked = {row["envelope_id"] for row in schedules}
    groups = active_envelope_groups(budget)
    amounts = {card.id: card.balance for group in groups for card in group.cards}
    return JsonResponse(
        dict(
            **summary(position(budget, amounts), amounts),
            key=str(new_submission_key()),
            revision=str(budget.revision),
            today=budget.local_date().isoformat(),
            period=_period(request),
            periods=FundingPeriod.choices,
            schedules=schedules,
            max_comment=1000,
            envelopes=[
                dict(
                    id=str(c.id),
                    name=c.name,
                    type=c.type_code,
                    group=g.name,
                    balance=c.kopecks,
                    icon=c.icon,
                    color=c.color,
                    progress=c.progress,
                    has_bills=str(c.id) in linked,
                    can_link=c.type_code in LINKABLE,
                )
                for g in groups
                for c in g.cards
            ],
        )
    )


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def preview(request: HttpRequest) -> JsonResponse:
    try:
        data = _read_fields(request, draft=True)
        data.setdefault("period", _period(request))
        with transaction.atomic():
            budget = lock_budget(request.user)
            today = budget.local_date()
            result = project(budget, data, today).result
            if result["has_bills"] and data["period"] != _period(request):
                UserPreferences.objects.update_or_create(
                    user=request.user, defaults={"funding_period": data["period"]}
                )
            payload = dict(
                owner=request.user.pk,
                budget=budget.pk,
                day=today.isoformat(),
                draft=data,
                review=_digest(result),
            )
            result["token"] = (
                signing.dumps(payload, salt=_SALT, compress=True) if result["complete"] else ""
            )
            return JsonResponse(result)
    except ValidationError as error:
        return _invalid(error)
    except (ValueError, KeyError, OverflowError):
        return JsonResponse({"error": _REVIEW}, status=400)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def confirm(request: HttpRequest) -> JsonResponse:
    try:
        fields = _read_fields(request)
        payload = signing.loads(fields.get("token", ""), salt=_SALT, max_age=3600)
        data = payload["draft"]
        key = UUID(data["key"])
        ack = fields.get("ack") == "1"
        digest = _digest(dict(payload=payload, ack=ack))
        with transaction.atomic(durable=True):
            budget = lock_budget(request.user)
            if payload["owner"] != request.user.pk or payload["budget"] != budget.pk:
                raise Http404
            if saved_result_id(budget, key, ACTION, digest) is not None:
                return JsonResponse({"ok": True})
            local = timezone.localtime(timezone=ZoneInfo(budget.timezone))
            if payload["day"] != local.date().isoformat():
                raise ValidationError(_REVIEW)
            proposal = project(budget, data, local.date())
            if not proposal.result["complete"] or payload["review"] != _digest(proposal.result):
                raise ValidationError(_REVIEW)
            if proposal.result["needs_ack"] and not ack:
                raise ValidationError("Подтвердите нехватку на обязательные платежи.")
            post(budget, proposal, key, digest, local, data.get("comment", ""))
    except ValidationError as error:
        return _invalid(error)
    except (signing.BadSignature, ValueError, OverflowError):
        return JsonResponse({"error": _REVIEW}, status=400)
    messages.success(
        request, "Конверт в архиве." if proposal.archive else "Деньги перераспределены."
    )
    return JsonResponse({"ok": True})
