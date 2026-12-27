from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from access.shell import shell_context
from accounts.forms import AccountCreateForm
from budgets.selectors import get_budget
from categories.forms import CategoryForm, IncomeSourceForm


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
            "create_form": AccountCreateForm(budget=budget, first=True),
            "category_form": CategoryForm(auto_id="id_category_%s"),
            "source_form": IncomeSourceForm(auto_id="id_source_%s"),
        },
    )
