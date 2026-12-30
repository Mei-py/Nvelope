from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST, require_safe

from access.shell import shell_context
from budgets.selectors import get_budget
from shared.months import month_navigation, selected_month

from .forms import EnvelopeForm, FavoriteForm, RevisionForm
from .models import FAVORITE_LIMIT, Envelope
from .selectors import envelope_details, envelope_overview, preview_card, type_change_details
from .services import (
    _NO_SLOT,
    EnvelopeDraft,
    create_envelope,
    edit_envelope,
    get_envelope,
    preview_type_change,
    set_favorite,
)


@never_cache
@login_required
@require_safe
def overview(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    first = selected_month(request, budget.local_date())
    return render(
        request,
        "envelopes/overview.html",
        {
            **shell_context(request, "envelopes"),
            "month_picker": month_navigation(first),
            "month_name": date_format(first, "F").lower(),
            "overview": envelope_overview(budget),
            "revision": budget.revision,
            "favorite_limit": FAVORITE_LIMIT,
            "favorite_warning": _NO_SLOT,
            "form": EnvelopeForm(initial={"revision": budget.revision}),
            "preview_card": preview_card(),
        },
    )


def _result(envelope: Envelope, *, status: int = 200) -> JsonResponse:
    # Keep the budget instance returned by the service. A fresh query could give
    # this draft a newer revision than the settings the user actually saw.
    return JsonResponse(
        {"revision": str(envelope.budget.revision), "envelope": envelope_details(envelope)},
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
def details(request: HttpRequest, pk: int) -> JsonResponse:
    return _result(get_envelope(request.user, pk))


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
    form = EnvelopeForm(request.POST)
    if not form.is_valid():
        return _invalid(request, pk, form)
    fields = form.cleaned_data.copy()
    revision = fields.pop("revision")
    confirmation = fields.pop("confirmation")
    draft = EnvelopeDraft(**fields)
    try:
        if pk is None:
            envelope = create_envelope(request.user, revision=revision, draft=draft)
        elif preview:
            change = preview_type_change(request.user, pk, revision=revision, draft=draft)
            return JsonResponse(type_change_details(change))
        else:
            envelope = edit_envelope(
                request.user, pk, revision=revision, draft=draft, confirmation=confirmation
            )
    except ValidationError as error:
        return _rejected(error)
    messages.success(request, "Конверт создан." if pk is None else "Изменения сохранены.")
    return _result(envelope, status=201 if pk is None else 200)
