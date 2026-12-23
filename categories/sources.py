import json
from dataclasses import dataclass

from django.contrib.auth.models import AnonymousUser, User
from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.db.models import Value
from django.http import Http404
from django.utils import timezone
from django.utils.crypto import constant_time_compare

from budgets.models import Budget
from budgets.selectors import get_budget
from shared.names import normalize_name, normalized_name

from .models import IncomeSource
from .transactions import advance_revision, catalogue_transaction, check_revision

_EDIT_FIELDS = {"name", "icon_id", "color_id"}


@dataclass(frozen=True)
class SourcePreview:
    source_id: int
    name: str
    proposed_name: str
    revision: int
    token: str

    def verify(self, confirmation: str | None) -> None:
        if not (
            isinstance(confirmation, str)
            and confirmation.isascii()
            and constant_time_compare(self.token, confirmation)
        ):
            raise ValidationError({"confirmation": "Проверьте изменения и подтвердите их заново."})


def _validate_text(field: str, value: str) -> None:
    if not isinstance(value, str) or "\x00" in value:
        raise ValidationError({field: "Неверное текстовое значение."})


def normalize_source_name(value: str) -> str:
    _validate_text("name", value)
    try:
        name = normalize_name(value)
    except ValidationError as error:
        raise ValidationError({"name": error}) from error
    if len(name) > 100:
        raise ValidationError({"name": "Не более 100 символов."})
    if name.lower() == "без источника":
        raise ValidationError({"name": "Это название зарезервировано."})
    return name


def check_source_name(budget: Budget, name: str, *, exclude_pk: int | None = None) -> None:
    if (
        budget.income_sources.filter(archived_at__isnull=True)
        .exclude(pk=exclude_pk)
        .alias(key=normalized_name("name"))
        .filter(key=normalized_name(Value(name)))
        .exists()
    ):
        raise ValidationError({"name": "Активный источник с таким названием уже существует."})


def _source(budget: Budget, source_id: int, *, lock: bool, active_only: bool) -> IncomeSource:
    if type(source_id) is not int:
        raise Http404
    sources = budget.income_sources.all()
    if active_only:
        sources = sources.filter(archived_at__isnull=True)
    if lock:
        sources = sources.select_for_update()
    try:
        return sources.get(pk=source_id)
    except IncomeSource.DoesNotExist:
        raise Http404 from None


def create_income_source(
    user: User | AnonymousUser,
    *,
    revision: int,
    name: str,
    icon_id: str,
    color_id: str,
) -> IncomeSource:
    with catalogue_transaction(user) as budget:
        check_revision(budget, revision)
        name = normalize_source_name(name)
        _validate_text("icon_id", icon_id)
        _validate_text("color_id", color_id)
        check_source_name(budget, name)
        source = IncomeSource(budget=budget, name=name, icon_id=icon_id, color_id=color_id)
        source.save()
        advance_revision(budget)
        return source


def edit_income_source(
    user: User | AnonymousUser, source_id: int, *, revision: int, **changes: str
) -> IncomeSource:
    with catalogue_transaction(user) as budget:
        source = _source(budget, source_id, lock=True, active_only=True)
        check_revision(budget, revision)
        changed = set()
        for field, value in changes.items():
            if field not in _EDIT_FIELDS:
                raise ValidationError({field: "Это поле нельзя изменить."})
            if field == "name":
                value = normalize_source_name(value)
            else:
                _validate_text(field, value)
            if value != getattr(source, field):
                setattr(source, field, value)
                changed.add(field)

        if changed:
            if "name" in changed:
                check_source_name(budget, source.name, exclude_pk=source.pk)
            source.save(update_fields=[*changed, "updated_at"])
            advance_revision(budget)
        return source


def _preview(
    budget: Budget, source: IncomeSource, action: str, proposed_name: str
) -> SourcePreview:
    message = json.dumps(
        [
            budget.owner_id,
            budget.pk,
            budget.revision,
            source.pk,
            action,
            source.name,
            source.icon_id,
            source.color_id,
            source.archived_at,
            source.updated_at,
            proposed_name,
        ],
        default=str,
        sort_keys=True,
    )
    token = Signer(salt="categories.source-preview").signature(message)
    return SourcePreview(source.pk, source.name, proposed_name, budget.revision, token)


def _prepare_archive(
    budget: Budget, source_id: int, revision: int, *, lock: bool
) -> tuple[IncomeSource, SourcePreview]:
    source = _source(budget, source_id, lock=lock, active_only=False)
    check_revision(budget, revision)
    if source.archived_at is not None:
        raise ValidationError({"source": "Источник уже в архиве."})
    return source, _preview(budget, source, "archive", source.name)


def preview_source_archive(
    user: User | AnonymousUser, source_id: int, *, revision: int
) -> SourcePreview:
    _, preview = _prepare_archive(get_budget(user), source_id, revision, lock=False)
    return preview


def archive_income_source(
    user: User | AnonymousUser,
    source_id: int,
    *,
    revision: int,
    confirmation: str | None = None,
) -> int:
    with catalogue_transaction(user) as budget:
        source, preview = _prepare_archive(budget, source_id, revision, lock=True)
        preview.verify(confirmation)
        source.archived_at = timezone.now()
        source.save(update_fields=["archived_at", "updated_at"])
        advance_revision(budget)
        return source.pk


def _prepare_restore(
    budget: Budget,
    source_id: int,
    revision: int,
    replacement_name: str | None,
    *,
    lock: bool,
) -> tuple[IncomeSource, SourcePreview]:
    source = _source(budget, source_id, lock=lock, active_only=False)
    check_revision(budget, revision)
    if source.archived_at is None:
        raise ValidationError({"source": "Источник уже активен."})
    name = normalize_source_name(source.name if replacement_name is None else replacement_name)
    check_source_name(budget, name, exclude_pk=source.pk)
    return source, _preview(budget, source, "restore", name)


def preview_source_restore(
    user: User | AnonymousUser,
    source_id: int,
    *,
    revision: int,
    replacement_name: str | None = None,
) -> SourcePreview:
    _, preview = _prepare_restore(
        get_budget(user), source_id, revision, replacement_name, lock=False
    )
    return preview


def restore_income_source(
    user: User | AnonymousUser,
    source_id: int,
    *,
    revision: int,
    replacement_name: str | None = None,
    confirmation: str | None = None,
) -> int:
    with catalogue_transaction(user) as budget:
        source, preview = _prepare_restore(budget, source_id, revision, replacement_name, lock=True)
        preview.verify(confirmation)
        source.name = preview.proposed_name
        source.archived_at = None
        source.save(update_fields=["name", "archived_at", "updated_at"])
        advance_revision(budget)
        return source.pk
