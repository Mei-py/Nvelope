from datetime import date
from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.http import QueryDict

from budgets.models import Budget
from shared.icons import IconField
from shared.names import normalize_name
from shared.palette import PaletteField

from .models import Account, AccountType
from .services import check_account_name
from .validators import parse_money


class AccountFields(forms.Form):
    name = forms.CharField(
        label="Название",
        max_length=100,
        strip=False,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )
    account_type = forms.ChoiceField(
        label="Тип счёта",
        choices=[("", "Выбери тип счёта"), *AccountType.choices],
        widget=forms.Select(attrs={"aria-describedby": "account-type-hint", "required": True}),
    )
    bank_name = forms.CharField(
        label="Банк",
        max_length=150,
        required=False,
        strip=False,
        widget=forms.TextInput(attrs={"list": "account-banks", "autocomplete": "off"}),
    )
    icon_id = IconField()
    color_id = PaletteField()
    comment = forms.CharField(
        label="Комментарий",
        required=False,
        max_length=1000,
        strip=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    include_in_total = forms.BooleanField(
        label="Учитывать в общей сумме на счетах", initial=True, required=False
    )
    include_in_budget = forms.BooleanField(
        label="Использовать средства в бюджете", initial=True, required=False
    )
    is_default = forms.BooleanField(label="Сделать основным счётом", required=False)

    def __init__(self, data: QueryDict | None, *, budget: Budget) -> None:
        super().__init__(data)
        self.budget = budget
        for key in ("include_in_total", "include_in_budget", "is_default"):
            self.fields[key].widget.attrs["role"] = "switch"
        # Preserve overlong pasted text so the user can correct it in place.
        for key in ("name", "bank_name", "comment"):
            attrs = self.fields[key].widget.attrs
            attrs["data-maxlength"] = attrs.pop("maxlength")

    def clean_name(self) -> str:
        return normalize_name(self.cleaned_data["name"])

    def clean_bank_name(self) -> str:
        bank = self.cleaned_data["bank_name"]
        if self.cleaned_data.get("account_type") == AccountType.CASH and bank:
            raise ValidationError("Для наличных банк не указывается.")
        return normalize_name(bank) if bank.strip() else ""


class AccountEditForm(AccountFields):
    replacement_id = forms.IntegerField(required=False, min_value=1, max_value=2**63 - 1)

    def __init__(self, data: QueryDict, *, account: Account) -> None:
        super().__init__(data, budget=account.budget)
        self.account = account

    def clean(self) -> dict:
        data = super().clean()
        if "name" in data and data["name"] != self.account.name:
            check_account_name(self.budget, data["name"], exclude_pk=self.account.pk)
        if {"current_balance", "opening_amount", "opening_date"} & self.data.keys():
            raise ValidationError("Остаток нельзя изменить в этой форме.")
        return data


class OpeningCorrectionForm(forms.Form):
    opening_amount = forms.CharField(label="Начальный остаток")
    opening_date = forms.DateField(label="На дату", input_formats=["%Y-%m-%d"])

    def clean_opening_amount(self) -> Decimal:
        return parse_money(self.cleaned_data["opening_amount"])


class AccountCreateForm(AccountFields):
    opening_amount = forms.CharField(
        label="Начальный остаток",
        initial="0",
        widget=forms.TextInput(attrs={"inputmode": "decimal"}),
    )
    opening_date = forms.DateField(
        label="На дату",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )

    def __init__(
        self,
        data: QueryDict | None = None,
        *,
        budget: Budget,
        first: bool,
        check_name: bool = True,
    ) -> None:
        super().__init__(data, budget=budget)
        self.check_name = check_name
        self.today = budget.local_date()
        self.fields["opening_date"].initial = self.today
        self.fields["opening_date"].widget.attrs["max"] = self.today.isoformat()
        self.fields["is_default"].initial = first
        self.fields["is_default"].disabled = first

    def clean_opening_amount(self) -> Decimal:
        amount = parse_money(self.cleaned_data["opening_amount"])
        if amount < 0:
            raise ValidationError("Начальный остаток не может быть отрицательным.")
        return amount

    def clean_opening_date(self) -> date:
        day = self.cleaned_data["opening_date"]
        if day > self.today:
            raise ValidationError("Дата не может быть в будущем.")
        return day

    def clean(self) -> dict:
        data = super().clean()
        if self.check_name and "name" in data:
            check_account_name(self.budget, data["name"])
        return data
