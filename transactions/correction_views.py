from django import forms
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods

from budgets.models import Budget
from budgets.selectors import get_budget

from .corrections import apply_correction, read_entry


class CorrectionForm(forms.Form):
    action = forms.ChoiceField(choices=(("edit", "Изменить"), ("delete", "Удалить")))
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1)
    kind = forms.CharField(max_length=32, required=False)
    account_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    destination_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    category_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    income_source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    amount = forms.CharField(max_length=32, required=False)
    fee = forms.CharField(max_length=32, required=False)
    effective_date = forms.DateField(input_formats=["%Y-%m-%d"], required=False)
    effective_time = forms.TimeField(
        input_formats=["%H:%M", "%H:%M:%S", "%H:%M:%S.%f"], required=False
    )
    comment = forms.CharField(max_length=1000, strip=False, required=False)
    confirmation = forms.CharField(max_length=128, required=False)
    confirm_overdraft = forms.CharField(max_length=1, required=False)


def _context(budget: Budget, movement_id: int) -> dict:
    movement, entry = read_entry(budget, movement_id)
    destination = None
    name = movement.get_movement_type_display()
    if entry.kind == "transfer":
        destination = movement.outgoing_transfer.incoming.account
        name = "Перевод"
    elif entry.kind == "expense":
        name = movement.category_name
    elif entry.income_source_id:
        name = movement.income_source.name
    categories = (
        budget.expense_categories.select_related("parent")
        .filter(Q(parent=None) | Q(parent__budget=budget))
        .filter(Q(archived_at=None, parent__archived_at=None) | Q(pk=entry.category_id))
        .order_by("created_at", "pk")
    )
    sources = budget.income_sources.filter(
        Q(archived_at=None) | Q(pk=entry.income_source_id)
    ).order_by("created_at", "pk")
    return {
        "movement": movement,
        "kind": entry.kind,
        "name": name,
        "amount": entry.amount,
        "fee": entry.fee,
        "accounts": budget.accounts.filter(archived_at=None).order_by("created_at", "pk"),
        "categories": categories,
        "sources": sources,
        "category_id": entry.category_id,
        "destination_id": entry.destination_id,
        "destination_name": destination.name if destination else None,
        "revision": budget.revision,
        "archived": bool(movement.account.archived_at or (destination and destination.archived_at)),
        "today": budget.local_date(),
    }


@never_cache
@login_required
@require_http_methods(["GET", "HEAD", "POST"])
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables()
def transaction_detail(request: HttpRequest, movement_id: int) -> HttpResponse:
    if request.method != "POST":
        return render(
            request, "transactions/detail.html", _context(get_budget(request.user), movement_id)
        )
    form = CorrectionForm(request.POST)
    if not form.is_valid():
        return JsonResponse({"error": next(iter(form.errors.values()))[0]}, status=400)
    try:
        return JsonResponse(apply_correction(request.user, movement_id, form.cleaned_data))
    except ValidationError as error:
        return JsonResponse({"error": error.messages[0]}, status=400)
