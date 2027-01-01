from calendar import monthrange
from dataclasses import asdict
from datetime import date

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from access.shell import shell_context
from accounts.selectors import account_totals
from budgets.models import Budget
from budgets.selectors import get_budget
from envelopes.views import envelope_context
from shared.months import month_navigation, selected_month

from .history import home_activity
from .page import transaction_forms


def home_summary(budget: Budget, first: date, today: date) -> dict[str, object]:
    last = first.replace(day=monthrange(first.year, first.month)[1])
    accounts = list(budget.accounts.filter(archived_at__isnull=True))
    totals, rows = home_activity(budget, first, last)
    recent = []
    for row in rows:
        item = asdict(row)
        if row.destination:
            item["name"] = f"{row.account_name} → {row.destination}"
        recent.append(item)

    return {
        "total": account_totals(accounts).total,
        "has_accounts": bool(accounts),
        "can_transfer": len(accounts) >= 2,
        "income": totals.income,
        "spending": totals.spending,
        "difference": totals.difference,
        "recent": recent,
        **month_navigation(first),
        "today": today.isoformat(),
        "revision": str(budget.revision),
    }


@never_cache
@login_required
@require_safe
def home(request: HttpRequest) -> HttpResponse:
    budget = get_budget(request.user)
    today = budget.local_date()
    first = selected_month(request, today)
    summary = home_summary(budget, first, today)
    envelopes = envelope_context(budget, first)
    # A writer may have committed between reading balances and reading movements.
    # Only serialize with writers when the optimistic read actually raced.
    if not Budget.objects.filter(pk=budget.pk, revision=budget.revision).exists():
        with transaction.atomic():
            budget = get_budget(request.user)
            budget.refresh_from_db(from_queryset=Budget.objects.select_for_update())
            today = budget.local_date()
            first = selected_month(request, today)
            summary = home_summary(budget, first, today)
            envelopes = envelope_context(budget, first)
    state = envelopes["overview"]
    envelopes["form"].auto_id = "id_home_envelope_%s"
    return render(
        request,
        "transactions/home.html",
        {
            **shell_context(request, "home"),
            "can_allocate": not state.overdraft and not state.gap and state.free > 0,
            **transaction_forms(budget),
            **envelopes,
            "home": summary,
            "month_picker": summary,
            "can_transfer": summary["can_transfer"],
        },
    )
