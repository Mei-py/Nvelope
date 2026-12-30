from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_safe

from access.shell import shell_context
from budgets.models import Budget
from budgets.selectors import get_budget
from envelopes.selectors import active_envelope_groups

from .envelope_links import ReassignmentRequired
from .forms import CatalogueStyleForm, CategoryForm, IncomeSourceForm
from .models import ExpenseCategory, IncomeSource
from .services import create_category, edit_category
from .sources import create_income_source, edit_income_source
from .transactions import check_revision


@never_cache
@login_required
@require_safe
def overview(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    sources = list(budget.income_sources.order_by("created_at", "pk"))
    archived = [source for source in sources if source.archived_at is not None]
    return render(
        request,
        "categories/settings.html",
        {
            **shell_context(request, "settings"),
            "password_form": PasswordChangeForm(request.user),
            "income_sources": [source for source in sources if source.archived_at is None],
            "income_archive_count": len(archived),
            "catalogue_revision": str(budget.revision),
            "archived_income_sources": archived,
            "source_form": IncomeSourceForm(auto_id="id_source_%s"),
        },
    )


def legacy_category_budget(request: HttpRequest) -> Budget:
    """A reviewed mapping retires the old category editor for the whole budget."""
    budget = get_budget(request.user)
    if budget.expense_categories.filter(legacy_map__isnull=False).exists():
        raise Http404
    return budget


def _category_target(budget: Budget, category_id: int) -> ExpenseCategory:
    active = budget.expense_categories.filter(archived_at__isnull=True).filter(
        Q(parent__isnull=True)
        | Q(
            parent__budget_id=budget.pk,
            parent__archived_at__isnull=True,
            parent__parent__isnull=True,
        )
    )
    return get_object_or_404(active.select_related("parent"), pk=category_id)


def _envelope_choice(category: ExpenseCategory) -> str:
    if category.default_envelope_id:
        return str(category.default_envelope_id)
    return "inherit" if category.parent_id and not category.exclude_from_parent else ""


def _draft(budget: Budget, category: ExpenseCategory | None = None) -> JsonResponse:
    parents = list(
        budget.expense_categories.filter(archived_at__isnull=True, parent__isnull=True).order_by(
            "created_at", "pk"
        )
    )
    if category is not None and category.parent_id is not None:
        if category.parent_id not in {parent.pk for parent in parents}:
            raise Http404
    groups = active_envelope_groups(budget)
    available = {card.id for group in groups for card in group.cards}
    for row in [*parents, category]:
        if row and row.default_envelope_id and row.default_envelope_id not in available:
            raise Http404
    data = {
        "revision": str(budget.revision),
        "envelope_groups": [
            {
                "name": group.name,
                "cards": [
                    {"id": str(card.id), "name": card.name, "icon": card.icon, "color": card.color}
                    for card in group.cards
                ],
            }
            for group in groups
            if group.cards
        ],
        "parents": [
            {
                "id": str(parent.pk),
                "name": parent.name,
                "color_id": parent.color_id,
                "spending_type": parent.spending_type,
                "spending_type_label": parent.get_spending_type_display(),
                "envelope_id": _envelope_choice(parent) or None,
            }
            for parent in parents
        ],
        "category": (
            {
                "id": str(category.pk),
                "name": category.name,
                "icon_id": category.icon_id,
                "color_id": category.color_id,
                "spending_type": category.spending_type,
                "parent_id": str(category.parent_id) if category.parent_id is not None else None,
                "envelope_choice": _envelope_choice(category),
            }
            if category is not None
            else None
        ),
    }
    if category is not None:
        if category.parent_id is None:
            children = category.children.filter(budget=budget, archived_at__isnull=True)
            data["child_count"] = children.count()
            data["inherited_count"] = children.filter(
                default_envelope__isnull=True, exclude_from_parent=False
            ).count()
        data["actions"] = {
            "archive_url": reverse("category_archive", args=[category.pk]),
            "delete_url": reverse("category_delete", args=[category.pk]),
            "can_delete": category.effective_envelope_id is None
            and not category.children.exists()
            and not category.expense_lines.exists(),
        }
    return JsonResponse(data)


def _validation_response(form: CatalogueStyleForm, error: ValidationError) -> JsonResponse:
    if hasattr(error, "error_dict"):
        if "revision" in error.error_dict:
            return JsonResponse({"error": error.messages[0]}, status=409)
        for field, errors in error.error_dict.items():
            field = "parent_id" if field == "parent" else field
            form.add_error(field if field in form.fields else None, errors)
    else:
        form.add_error(None, error)
    return JsonResponse({"errors": form.errors.get_json_data()}, status=422)


@sensitive_variables()
def _submit(
    request: HttpRequest, budget: Budget, category: ExpenseCategory | None = None
) -> JsonResponse:
    form = CategoryForm(request.POST, budget=budget, category=category)
    form.is_valid()
    data = form.cleaned_data
    # Compare against the revision captured before the target lookup. The service
    # rechecks it inside the write lock, even after a valid advisory form check.
    try:
        if "revision" in data:
            check_revision(budget, data["revision"])
        if form.errors:
            return JsonResponse({"errors": form.errors.get_json_data()}, status=422)

        fields = {"name": data["name"], "icon_id": data["icon_id"]}
        if "envelope_choice" in request.POST:
            fields["envelope_choice"] = data["envelope_choice"]
        if data["kind"] == "root":
            fields.update(color_id=data["color_id"], spending_type=data["spending_type"])
        if category is None:
            if data["kind"] == "child":
                fields["parent_id"] = data["parent_id"]
            saved = create_category(request.user, revision=data["revision"], **fields)
            message = "Категория создана."
            status = 201
        else:
            saved = edit_category(
                request.user,
                category.pk,
                revision=data["revision"],
                confirmation=data["confirmation"] or None,
                **fields,
            )
            message = "Изменения сохранены."
            status = 200
    except ReassignmentRequired as preview:
        return JsonResponse({"reassignment": preview.preview})
    except ValidationError as error:
        return _validation_response(form, error)

    if request.headers.get("X-Inline-Create") != "1":
        messages.success(request, message)
    return JsonResponse({"message": message, "category_id": str(saved.pk)}, status=status)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def category_create(request: HttpRequest) -> JsonResponse:
    budget = legacy_category_budget(request)
    if request.method == "POST":
        return _submit(request, budget)
    return _draft(budget)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def category_edit(request: HttpRequest, category_id: int) -> JsonResponse:
    budget = legacy_category_budget(request)
    category = _category_target(budget, category_id)
    if request.method == "POST":
        return _submit(request, budget, category)
    return _draft(budget, category)


def _source_draft(budget: Budget, source: IncomeSource | None = None) -> JsonResponse:
    data = {
        "revision": str(budget.revision),
        "source": (
            {
                "id": str(source.pk),
                "name": source.name,
                "icon_id": source.icon_id,
                "color_id": source.color_id,
            }
            if source is not None
            else None
        ),
    }
    if source is not None:
        data["actions"] = {"archive_url": reverse("source_archive", args=[source.pk])}
    return JsonResponse(data)


@sensitive_variables()
def _source_submit(
    request: HttpRequest, budget: Budget, source: IncomeSource | None = None
) -> JsonResponse:
    form = IncomeSourceForm(request.POST, budget=budget, source=source)
    form.is_valid()
    data = form.cleaned_data
    try:
        if "revision" in data:
            check_revision(budget, data["revision"])
        if form.errors:
            return JsonResponse({"errors": form.errors.get_json_data()}, status=422)

        fields = {"name": data["name"], "icon_id": data["icon_id"], "color_id": data["color_id"]}
        if source is None:
            saved = create_income_source(request.user, revision=data["revision"], **fields)
            message = "Источник дохода создан."
            status = 201
        else:
            saved = edit_income_source(request.user, source.pk, revision=data["revision"], **fields)
            message = "Изменения сохранены."
            status = 200
    except ValidationError as error:
        return _validation_response(form, error)

    if request.headers.get("X-Inline-Create") != "1":
        messages.success(request, message)
    return JsonResponse({"message": message, "source_id": str(saved.pk)}, status=status)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def source_create(request: HttpRequest) -> JsonResponse:
    budget = get_budget(request.user)
    if request.method == "POST":
        return _source_submit(request, budget)
    return _source_draft(budget)


@never_cache
@login_required
@sensitive_post_parameters()
@require_http_methods(["GET", "POST"])
def source_edit(request: HttpRequest, source_id: int) -> JsonResponse:
    budget = get_budget(request.user)
    source = get_object_or_404(budget.income_sources.filter(archived_at__isnull=True), pk=source_id)
    if request.method == "POST":
        return _source_submit(request, budget, source)
    return _source_draft(budget, source)
