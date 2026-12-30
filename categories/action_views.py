import re
from dataclasses import dataclass

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db.models import Q
from django.http import Http404, HttpRequest, JsonResponse, QueryDict
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST

from budgets.models import Budget
from budgets.selectors import get_budget

from .archiving import (
    RestoreNameConflict,
    archive_category,
    preview_category_archive,
    preview_category_restore,
    restore_category,
)
from .confirmations import CategoryPreviewEntry
from .deletion import delete_category, preview_category_delete
from .models import IncomeSource
from .sources import (
    archive_income_source,
    normalize_source_name,
    preview_source_archive,
    preview_source_restore,
    restore_income_source,
)
from .transactions import check_revision
from .views import legacy_category_budget

_MAX_BIGINT = 2**63 - 1
_REVISION = re.compile(r"0|[1-9][0-9]{0,18}")
_ID = re.compile(r"[1-9][0-9]{0,18}")


@dataclass(frozen=True)
class ActionInput:
    revision: int
    confirmation: str | None
    names: dict[int, str]
    name: str | None


def _positive_id(value: str) -> int:
    if not _ID.fullmatch(value) or int(value) > _MAX_BIGINT:
        raise Http404
    return int(value)


def _parse_action(data: QueryDict, *, action: str, category: bool) -> ActionInput:
    names = {}
    for key, values in data.lists():
        if len(values) != 1:
            raise ValidationError("Повторяющиеся поля запроса.")
        if key in {"csrfmiddlewaretoken", "revision", "confirmation"}:
            continue
        if action == "restore":
            if category and key.startswith("names."):
                try:
                    replacement_id = _positive_id(key.removeprefix("names."))
                except Http404:
                    raise ValidationError(
                        {"replacement_names": "Некорректный идентификатор."}
                    ) from None
                names[replacement_id] = values[0]
                continue
            if not category and key == "name":
                continue
        raise ValidationError("Недопустимые поля запроса.")

    revision = data.get("revision", "")
    if not _REVISION.fullmatch(revision) or int(revision) > _MAX_BIGINT:
        raise ValidationError(
            {"revision": ValidationError("Некорректная ревизия.", code="invalid")}
        )
    confirmation = data.get("confirmation")
    if confirmation is not None and (not confirmation or not confirmation.isascii()):
        raise ValidationError({"confirmation": "Проверьте изменения и подтвердите их заново."})
    return ActionInput(int(revision), confirmation, names, data.get("name"))


def _errors(error: ValidationError) -> dict:
    fields = getattr(error, "error_dict", None)
    if fields is None:
        fields = {NON_FIELD_ERRORS: error.error_list}
    return {
        key: [{"message": message, "code": item.code or ""} for item in items for message in item]
        for key, items in fields.items()
    }


def _error_response(error: ValidationError, data: dict | None = None) -> JsonResponse:
    fields = getattr(error, "error_dict", {})
    # A malformed revision is a validation failure, rather than a stale revision.
    if "confirmation" in fields or (
        "revision" in fields and all(item.code != "invalid" for item in fields["revision"])
    ):
        return JsonResponse({"error": error.messages[0]}, status=409)
    return JsonResponse({"errors": _errors(error), **(data or {})}, status=422)


def _category_metadata(
    request: HttpRequest,
    budget: Budget,
    revision: int,
    category_id: int,
    entries: tuple[CategoryPreviewEntry, ...],
    retained_names: tuple[str, ...],
) -> dict:
    categories = budget.expense_categories.all()
    rows = {row.pk: row for row in categories.filter(pk__in=[entry.id for entry in entries])}
    parents = {
        row.pk: row
        for row in categories.filter(
            pk__in={row.parent_id for row in rows.values()}, parent__isnull=True
        )
    }
    # Preview work is deliberately unlocked. Never display metadata from a
    # different supported revision alongside the signed or unsigned proposal.
    check_revision(get_budget(request.user), revision)
    serialized = []
    for entry in entries:
        row = rows.get(entry.id)
        if row is None:
            raise Http404
        parent = parents.get(row.parent_id)
        if row.parent_id is not None and parent is None:
            raise Http404
        style = parent if parent is not None else row
        serialized.append(
            {
                "id": str(row.pk),
                "name": entry.name,
                "proposed_name": entry.proposed_name,
                "icon_id": row.icon_id,
                "color_id": style.color_id,
                "parent_id": str(parent.pk) if parent else None,
                "parent_name": parent.name if parent else None,
                "spending_type_label": style.get_spending_type_display(),
            }
        )
    return {
        "revision": str(revision),
        "target_id": str(category_id),
        "entries": serialized,
        "count": len(entries),
        "retained_names": retained_names,
    }


def _source_metadata(source: IncomeSource, revision: int, name: str, proposed_name: str) -> dict:
    return {
        "revision": str(revision),
        "target_id": str(source.pk),
        "entries": [
            {
                "id": str(source.pk),
                "name": name,
                "proposed_name": proposed_name,
                "icon_id": source.icon_id,
                "color_id": source.color_id,
                "parent_id": None,
                "parent_name": None,
                "spending_type_label": None,
            }
        ],
        "count": 1,
        "retained_names": [],
    }


_CATEGORY_ACTIONS = {
    "archive": (preview_category_archive, archive_category, "Категория в архиве."),
    "restore": (preview_category_restore, restore_category, "Категория восстановлена."),
    "delete": (preview_category_delete, delete_category, "Категория удалена."),
}
_SOURCE_ACTIONS = {
    "archive": (preview_source_archive, archive_income_source, "Источник дохода в архиве."),
    "restore": (preview_source_restore, restore_income_source, "Источник дохода восстановлен."),
}


@never_cache
@login_required
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables()
@require_POST
def category_action(request: HttpRequest, category_id: str, action: str) -> JsonResponse:
    budget = legacy_category_budget(request)
    target_id = _positive_id(category_id)
    # Fail closed on an invalid parent association, including deletion requests.
    get_object_or_404(
        budget.expense_categories.filter(
            Q(parent__isnull=True) | Q(parent__budget_id=budget.pk, parent__parent__isnull=True)
        ),
        pk=target_id,
    )
    preview_action, write_action, message = _CATEGORY_ACTIONS[action]
    try:
        data = _parse_action(request.POST, action=action, category=True)
        fields = {"replacement_names": data.names} if action == "restore" else {}
        if data.confirmation is not None:
            write_action(
                request.user,
                target_id,
                revision=data.revision,
                confirmation=data.confirmation,
                **fields,
            )
            messages.success(request, message)
            return JsonResponse({"message": message})
        try:
            preview = preview_action(request.user, target_id, revision=data.revision, **fields)
        except RestoreNameConflict as error:
            metadata = _category_metadata(
                request, budget, data.revision, target_id, error.entries, error.retained_names
            )
            return _error_response(error, metadata)
        metadata = _category_metadata(
            request, budget, preview.revision, target_id, preview.entries, preview.retained_names
        )
        return JsonResponse({**metadata, "confirmation": preview.token})
    except ValidationError as error:
        return _error_response(error)


@never_cache
@login_required
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables()
@require_POST
def source_action(request: HttpRequest, source_id: str, action: str) -> JsonResponse:
    budget = get_budget(request.user)
    target_id = _positive_id(source_id)
    source = get_object_or_404(budget.income_sources.all(), pk=target_id)
    preview_action, write_action, message = _SOURCE_ACTIONS[action]
    try:
        data = _parse_action(request.POST, action=action, category=False)
        fields = {"replacement_name": data.name} if action == "restore" else {}
        if data.confirmation is not None:
            write_action(
                request.user,
                target_id,
                revision=data.revision,
                confirmation=data.confirmation,
                **fields,
            )
            messages.success(request, message)
            return JsonResponse({"message": message})
        try:
            preview = preview_action(request.user, target_id, revision=data.revision, **fields)
        except ValidationError as error:
            if action != "restore" or "name" not in getattr(error, "error_dict", {}):
                raise
            check_revision(get_budget(request.user), data.revision)
            proposed = source.name if data.name is None else data.name
            try:
                proposed = normalize_source_name(proposed)
            except ValidationError:
                pass
            return _error_response(
                error, _source_metadata(source, data.revision, source.name, proposed)
            )
        check_revision(get_budget(request.user), preview.revision)
        return JsonResponse(
            {
                **_source_metadata(source, preview.revision, preview.name, preview.proposed_name),
                "confirmation": preview.token,
            }
        )
    except ValidationError as error:
        return _error_response(error)
