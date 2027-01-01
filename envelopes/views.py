from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST, require_safe

from access.shell import shell_context
from budgets.models import Budget
from budgets.selectors import get_budget
from shared.months import month_navigation, selected_month

from .forms import (
    AddChildForm,
    CreateEnvelopeForm,
    EnvelopeForm,
    FavoriteForm,
    LifecycleForm,
    RevisionForm,
)
from .history import HISTORY_TYPES, movement_history
from .lifecycle import confirm_lifecycle, preview_lifecycle
from .models import FAVORITE_LIMIT, Envelope, PaymentSchedule
from .selectors import (
    archived_envelopes,
    envelope_details,
    envelope_overview,
    preview_card,
    type_change_details,
)
from .services import (
    _NO_SLOT,
    EnvelopeDraft,
    add_child,
    create_envelope,
    edit_envelope,
    get_envelope,
    preview_type_change,
    set_favorite,
)


def envelope_context(budget: Budget, first: date) -> dict:
    """Share current balances and dialog data between Home and Envelopes."""
    cards = envelope_overview(budget, first)
    active = [card for group in cards.groups for card in group.cards]
    pinned = {card.favorite_slot: card for card in active if card.favorite_slot is not None}
    return {
        "active_envelopes": active,
        "favorite_slots": [pinned.get(i) for i in range(1, FAVORITE_LIMIT + 1)],
        "month_picker": month_navigation(first),
        "month_name": date_format(first, "F").lower(),
        "overview": cards,
        "check_required": budget.payment_schedules.filter(
            envelope__budget=budget,
            envelope__archived_at=None,
            envelope__envelope_type="required",
        ).exists(),
        "deficits": [
            {"id": card.id, "name": card.name, "amount": -card.balance}
            for group in cards.groups
            for card in group.cards
            if card.balance < 0
        ],
        "subcategory_icon": EnvelopeForm(prefix="sub")["icon_id"],
        "history_types": HISTORY_TYPES,
        "revision": budget.revision,
        "favorite_limit": FAVORITE_LIMIT,
        "favorite_warning": _NO_SLOT,
        "form": EnvelopeForm(initial={"revision": budget.revision}),
        "preview_card": preview_card(),
    }


@never_cache
@login_required
@require_safe
def overview(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    first = selected_month(request, budget.local_date())
    return render(
        request,
        "envelopes/overview.html",
        {**shell_context(request, "envelopes"), **envelope_context(budget, first)},
    )


@never_cache
@login_required
@require_safe
def archive(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    first = selected_month(request, budget.local_date())
    cards = archived_envelopes(budget, first)
    return render(
        request,
        "envelopes/archive.html",
        {
            **shell_context(request, "envelopes"),
            "title": "Архив конвертов",
            "budget": budget,
            "archived_envelopes": cards,
            "archive_month_picker": month_navigation(first),
            "month_name": date_format(first, "F").lower(),
            "history_types": HISTORY_TYPES,
            "revision": budget.revision,
            "preview_card": preview_card(),
        },
    )


def _result(envelope: Envelope, *, status: int = 200) -> JsonResponse:
    # Keep the budget instance returned by the service. A fresh query could give
    # this draft a newer revision than the settings the user actually saw.
    details = envelope_details(envelope)
    details["bill_ids"] = [
        str(pk)
        for pk in PaymentSchedule.objects.filter(budget=envelope.budget, envelope=envelope)
        .order_by("pk")
        .values_list("pk", flat=True)
    ]
    return JsonResponse(
        {"revision": str(envelope.budget.revision), "envelope": details},
        status=status,
    )


def _invalid(request: HttpRequest, pk: int | None, form: RevisionForm) -> JsonResponse:
    # Even malformed submissions must not disclose whether a foreign ID exists.
    if pk is not None:
        get_envelope(request.user, pk)
    else:
        get_budget(request.user)
    errors = {key: list(values) for key, values in form.errors.items()}
    return JsonResponse({"errors": errors}, status=400)


def _rejected(error: ValidationError) -> JsonResponse:
    errors = error.message_dict if hasattr(error, "error_dict") else {"__all__": error.messages}
    stale = "revision" in errors or "confirmation" in errors
    return JsonResponse({"errors": errors}, status=409 if stale else 400)


@never_cache
@login_required
@require_safe
def details(request: HttpRequest, pk: int, *, archived: bool = False) -> JsonResponse:
    return _result(get_envelope(request.user, pk, archived=archived))


@never_cache
@login_required
@require_safe
def history(request: HttpRequest, pk: int, *, archived: bool = False) -> JsonResponse:
    envelope = get_envelope(request.user, pk, archived=archived)
    for key, values in request.GET.lists():
        if key not in {"month", "type", "category", "subcategory"} or len(values) != 1:
            raise Http404
    first = selected_month(request, envelope.budget.local_date())
    return JsonResponse(
        movement_history(
            envelope,
            first,
            kind=request.GET.get("type", ""),
            category=request.GET.get("category", ""),
            subcategory=request.GET.get("subcategory", ""),
        )
    )


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def add_subcategory(request: HttpRequest, pk: int) -> JsonResponse:
    form = AddChildForm(request.POST)
    if not form.is_valid():
        return _invalid(request, pk, form)
    try:
        envelope = add_child(request.user, pk, **form.cleaned_data)
    except ValidationError as error:
        return _rejected(error)
    return _result(envelope, status=201)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def lifecycle(request: HttpRequest, pk: int) -> JsonResponse:
    form = LifecycleForm(request.POST)
    if not form.is_valid():
        # Invalid actions cannot establish the expected archive state.
        budget = get_budget(request.user)
        if not 0 < pk < 2**63 or not budget.envelopes.filter(pk=pk).exists():
            raise Http404
        return JsonResponse({"errors": dict(form.errors)}, status=400)
    data = form.cleaned_data
    fields = {
        "action": data["action"],
        "revision": data["revision"],
        "name": data["name"] if "name" in request.POST else None,
    }
    try:
        if "confirmation" not in request.POST:
            proposal = preview_lifecycle(request.user, pk, **fields)
            return JsonResponse(
                {
                    "action": data["action"],
                    "revision": str(data["revision"]),
                    "envelope": envelope_details(proposal.envelope),
                    "name_conflict": proposal.name_conflict,
                    "unlink_bills": data["action"] == "archive"
                    and PaymentSchedule.objects.filter(
                        budget=proposal.envelope.budget, envelope=proposal.envelope
                    ).exists(),
                    "confirmation": proposal.confirmation,
                }
            )
        revision = confirm_lifecycle(request.user, pk, confirmation=data["confirmation"], **fields)
    except ValidationError as error:
        return _rejected(error)
    messages.success(
        request,
        {
            "archive": "Конверт отправлен в архив.",
            "restore": "Конверт восстановлен.",
            "delete": "Конверт удалён.",
        }[data["action"]],
    )
    return JsonResponse({"success": True, "revision": str(revision)})


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def favorite(request: HttpRequest, pk: int) -> JsonResponse:
    form = FavoriteForm(request.POST)
    if not form.is_valid():
        return _invalid(request, pk, form)
    try:
        envelope = set_favorite(request.user, pk, **form.cleaned_data)
    except ValidationError as error:
        return _rejected(error)
    return _result(envelope)


@never_cache
@login_required
@sensitive_post_parameters()
@require_POST
@sensitive_variables()
def save(request: HttpRequest, pk: int | None = None, *, preview: bool = False) -> JsonResponse:
    form_class = CreateEnvelopeForm if pk is None else EnvelopeForm
    form = form_class(request.POST)
    if not form.is_valid():
        return _invalid(request, pk, form)
    fields = form.cleaned_data.copy()
    revision = fields.pop("revision")
    confirmation = fields.pop("confirmation")
    target_slot = fields.pop("target_slot", None)
    draft = EnvelopeDraft(**fields)
    try:
        if pk is None:
            envelope = create_envelope(
                request.user,
                revision=revision,
                draft=draft,
                target_slot=target_slot,
            )
        elif preview:
            change = preview_type_change(request.user, pk, revision=revision, draft=draft)
            return JsonResponse(type_change_details(change))
        else:
            envelope = edit_envelope(
                request.user,
                pk,
                revision=revision,
                draft=draft,
                confirmation=confirmation,
            )
    except ValidationError as error:
        return _rejected(error)
    messages.success(request, "Конверт создан." if pk is None else "Изменения сохранены.")
    return _result(envelope, status=201 if pk is None else 200)
