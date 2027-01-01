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
from envelopes.funding import ZERO, balances

from .bill_payments import linked_bill
from .corrections import Entry, apply_correction, read_entry
from .forms import BillDecisionForm, CoverageForm, validate_transfer_fields
from .receipt_funding import parse_choices
from .transfer_funding import fee_choices


class CorrectionForm(CoverageForm, BillDecisionForm):
    action = forms.ChoiceField(choices=(("edit", "Изменить"), ("delete", "Удалить")))
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1)
    kind = forms.CharField(max_length=32, required=False)
    account_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    destination_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    purpose = forms.RegexField(r"^(child|envelope):[1-9][0-9]{0,18}\Z", required=False)
    category_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    income_source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    amount = forms.CharField(max_length=32, required=False)
    fee = forms.CharField(max_length=32, required=False)
    fee_envelope_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    effective_date = forms.DateField(input_formats=["%Y-%m-%d"], required=False)
    effective_time = forms.TimeField(
        input_formats=["%H:%M", "%H:%M:%S", "%H:%M:%S.%f"], required=False
    )
    comment = forms.CharField(max_length=1000, strip=False, required=False)
    confirmation = forms.CharField(max_length=128, required=False)
    confirm_overdraft = forms.CharField(max_length=1, required=False)
    receipt_amounts = forms.CharField(max_length=65536, required=False)
    coverage = forms.ChoiceField(
        choices=(("free", "Покрыть сейчас"), ("later", "Позже")), required=False
    )

    def clean(self) -> dict:
        validate_transfer_fields(self.data)
        data = super().clean()
        if "fee_envelope_id" not in self.data:
            data.pop("fee_envelope_id", None)
        return data

    def clean_receipt_amounts(self) -> dict:
        if hasattr(self.data, "getlist") and len(self.data.getlist("receipt_amounts")) > 1:
            raise forms.ValidationError("Проверьте выбранные суммы.")
        return parse_choices(self.cleaned_data["receipt_amounts"])


def _purposes(budget: Budget, entry: Entry) -> list[dict]:
    # Keep historical choices tied to their original category IDs.
    amounts = balances(budget)
    legacy = bool(entry.category_id)
    if legacy:
        rows = (
            budget.expense_categories.select_related(
                "legacy_map__envelope", "legacy_map__subcategory"
            )
            .filter(Q(parent=None) | Q(parent__budget=budget))
            .order_by("parent_id", "name")
        )
    else:
        rows = budget.envelopes.prefetch_related("subcategories").order_by("name")
    groups = {}
    children = []
    for row in rows:
        link = getattr(row, "legacy_map", None) if legacy else None
        if link and link.envelope.budget_id != budget.pk:
            link = None
        env = link.envelope if link else row
        current = row.pk == (entry.category_id if legacy else entry.envelope_id)
        archived = bool(row.archived_at or env.archived_at)
        if legacy and row.parent_id:
            child = link.subcategory if link and link.subcategory_id else row
            children.append((row.parent_id, child, str(row.pk), current, archived))
            continue
        groups[row.pk] = dict(
            name=env.name,
            icon_id=env.icon_id,
            color_id=env.color_id,
            balance=str(amounts.get(env.pk, ZERO)) if link or not legacy else None,
            value=str(row.pk) if legacy else f"envelope:{row.pk}",
            selected=current and not entry.subcategory_id,
            archived=archived,
            subcategories=[],
        )
        if not legacy:
            children.extend(
                (row.pk, c, f"child:{c.pk}", c.pk == entry.subcategory_id, archived)
                for c in row.subcategories.all()
            )
    for pk, child, value, current, archived in children:
        group = groups.get(pk)
        if group and (current or not (archived or group["archived"] or child.archived_at)):
            group["subcategories"].append(
                dict(
                    name=child.name,
                    icon_id=child.icon_id,
                    value=value,
                    selected=current,
                    archived=bool(child.archived_at or archived or group["archived"]),
                )
            )
    return sorted(
        (g for g in groups.values() if not g["archived"] or g["selected"] or g["subcategories"]),
        key=lambda g: g["name"].casefold(),
    )


def _context(budget: Budget, movement_id: int) -> dict:
    movement, entry = read_entry(budget, movement_id)
    destination = None
    fee_envelopes = []
    name = movement.get_movement_type_display()
    if entry.kind == "transfer":
        destination = movement.outgoing_transfer.incoming.account
        fee_envelopes = fee_choices(budget, entry.fee_envelope_id)
        name = "Перевод"
    elif entry.kind == "expense":
        name = movement.category_name
    elif entry.income_source_id:
        name = movement.income_source.name
    sources = budget.income_sources.filter(
        Q(archived_at=None) | Q(pk=entry.income_source_id)
    ).order_by("created_at", "pk")
    return {
        "movement": movement,
        "bill": linked_bill(budget, entry.occurrence_id) if entry.occurrence_id else None,
        "kind": entry.kind,
        "name": name,
        "amount": entry.amount,
        "fee": entry.fee,
        "fee_envelopes": fee_envelopes,
        "fee_envelope_id": entry.fee_envelope_id,
        "fee_envelope_name": next(
            (item["name"] for item in fee_envelopes if item["id"] == entry.fee_envelope_id), None
        ),
        "accounts": budget.accounts.filter(archived_at=None).order_by("created_at", "pk"),
        "purposes": _purposes(budget, entry) if entry.kind == "expense" else None,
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
