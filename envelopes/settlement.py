"""Settle a current envelope deficit independently of any purchase (D407, D409)."""

import hashlib
import json
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from budgets.models import Budget
from budgets.selectors import get_budget
from transactions.forms import CoverageForm
from transactions.models import SubmissionAction
from transactions.services import (
    check_revision,
    finish_posting,
    lock_budget,
    saved_result_id,
    validate_reference_ids,
    validate_submission,
)

from .allocations import record_assignment
from .coverage import FREE, project_sources
from .forms import RevisionForm
from .funding import ZERO, Position, assigned, balances, position, set_free_preview
from .models import Envelope


class SettlementForm(RevisionForm, CoverageForm):
    submission_key = forms.UUIDField()
    preview = forms.ChoiceField(choices=[("1", "Предпросмотр")], required=False)

    def clean(self) -> dict:
        data = super().clean()
        if any(len(values) != 1 for _, values in self.data.lists()):
            raise ValidationError("Проверьте параметры покрытия.")
        return data


@sensitive_variables()
def _project(
    budget: Budget, target: Envelope, choices: dict[int, Decimal], confirmed: bool
) -> dict:
    amounts = balances(budget)
    before = amounts.get(target.pk, ZERO)
    if before >= ZERO:
        raise ValidationError("Дефицита больше нет. Обновите данные.")
    current = position(budget, amounts)
    sources = project_sources(
        budget,
        amounts=amounts,
        target_id=target.pk,
        needed=-before,
        free=ZERO if current.blocked else current.free,
        contributions=choices,
        confirm_required=confirmed,
    )
    amounts[target.pk] = before + sum(choices.values(), ZERO)
    for pk, value in choices.items():
        if pk != FREE:
            amounts[pk] -= value
    set_free_preview(sources, Position(current.cash, assigned(amounts)))
    sources.update(
        name=target.name,
        before=format(before, ".2f"),
        after=format(amounts[target.pk], ".2f"),
    )
    return sources


@transaction.atomic(durable=True)
@sensitive_variables()
def _submit(request: HttpRequest, envelope_id: int) -> dict:
    form = SettlementForm(request.POST)
    if not form.is_valid():
        raise ValidationError(next(iter(form.errors.values()))[0])
    data = form.cleaned_data
    budget = get_budget(request.user) if data["preview"] else lock_budget(request.user)
    target = get_object_or_404(budget.envelopes, pk=envelope_id, archived_at=None)
    key = data["submission_key"]
    validate_submission(request.user, key, "")
    choices = data["contributions"] or {}
    confirmed = data["confirm_required"]
    action = (
        SubmissionAction.REALLOCATION if choices.keys() - {FREE} else SubmissionAction.ALLOCATION
    )
    signed = [(pk, format(value, ".2f")) for pk, value in sorted(choices.items())]
    digest = hashlib.sha256(
        json.dumps(["settlement", target.pk, signed, confirmed]).encode()
    ).hexdigest()
    if not data["preview"] and saved_result_id(budget, key, action, digest) is not None:
        return {"ok": True}

    check_revision(budget, data["revision"])
    sources = _project(budget, target, choices, confirmed)
    if data["preview"]:
        return {"sources": sources}
    if not choices:
        raise ValidationError("Укажите сумму покрытия.")
    if not sources["ready"]:
        raise ValidationError("Подтвердите снятие денег с обязательного конверта.")

    # Each source keeps its own history row. All rows share a single atomic
    # revision, local timestamp and retry key. Never change the purchase line.
    local = timezone.localtime(timezone=ZoneInfo(budget.timezone))
    for pk, amount in sorted(choices.items()):
        entries = {target.pk: amount}
        if pk != FREE:
            entries[pk] = -amount
        kind = SubmissionAction.ALLOCATION if pk == FREE else SubmissionAction.REALLOCATION
        event = record_assignment(budget, local, kind, entries)
    finish_posting(budget, key, action, digest, event.pk)
    return {"ok": True}


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables()
def settle_deficit(request: HttpRequest, envelope_id: int) -> JsonResponse:
    validate_reference_ids(envelope_id)
    try:
        if request.method == "POST":
            return JsonResponse(_submit(request, envelope_id))
        budget = get_budget(request.user)
        target = get_object_or_404(budget.envelopes, pk=envelope_id, archived_at=None)
        sources = _project(budget, target, {}, False)
        return JsonResponse(
            {
                "name": target.name,
                "amount": sources["limit"],
                "revision": str(budget.revision),
                "submission_key": str(uuid4()),
                "sources": sources,
            }
        )
    except ValidationError as error:
        stale = "revision" in getattr(error, "error_dict", {})
        return JsonResponse({"error": error.messages[0]}, status=409 if stale else 400)
