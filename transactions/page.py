from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from access.shell import shell_context
from accounts.forms import AccountCreateForm
from budgets.models import Budget
from budgets.selectors import get_budget
from categories.forms import CategoryForm, IncomeSourceForm


def selected_month(request: HttpRequest, today: date) -> date:
    value = request.GET.get("month")
    if value is None:
        return today.replace(day=1)
    try:
        first = date.fromisoformat(f"{value}-01")
    except ValueError:
        raise Http404 from None
    if first.isoformat()[:7] != value:
        raise Http404
    return first


def transaction_forms(budget: Budget) -> dict[str, object]:
    return {
        "create_form": AccountCreateForm(budget=budget, first=True),
        "category_form": CategoryForm(auto_id="id_category_%s"),
        "source_form": IncomeSourceForm(auto_id="id_source_%s"),
    }


@never_cache
@login_required
@require_safe
def operations(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    return render(
        request,
        "transactions/operations.html",
        {
            **shell_context(request, "transactions"),
            **transaction_forms(budget),
            "can_transfer": budget.accounts.filter(archived_at__isnull=True)[1:2].exists(),
            "month": selected_month(request, budget.local_date()).isoformat()[:7],
        },
    )
