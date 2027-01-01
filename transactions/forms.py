from collections.abc import Mapping

from django import forms

from .receipt_funding import parse_choices


def validate_transfer_fields(data: Mapping) -> None:
    if data.keys() & {
        "source_envelope_id",
        "destination_envelope_id",
        "envelope_amount",
    }:
        raise forms.ValidationError("Указания для конвертов в этой форме недоступны.")
    if hasattr(data, "getlist") and len(data.getlist("fee_envelope_id")) > 1:
        raise forms.ValidationError("Выберите один источник комиссии.")


class PostingForm(forms.Form):
    submission_key = forms.UUIDField()
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1)
    amount = forms.CharField(max_length=32)
    effective_date = forms.DateField(input_formats=["%Y-%m-%d"])
    effective_time = forms.TimeField(input_formats=["%H:%M"])
    comment = forms.CharField(max_length=1000, required=False, strip=False)


class MovementForm(PostingForm):
    account_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)


class TransferForm(PostingForm):
    source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    destination_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    has_fee = forms.BooleanField(required=False)
    fee_envelope_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    fee = forms.CharField(required=False, max_length=32, empty_value=None)
    confirmation = forms.CharField(required=False, max_length=128, empty_value=None)

    def clean(self) -> dict:
        data = super().clean()
        validate_transfer_fields(self.data)
        if data.get("fee_envelope_id") and not data.get("has_fee"):
            raise forms.ValidationError("Укажите сумму комиссии.")
        return data

    def clean_fee(self) -> str | None:
        if not self.cleaned_data["has_fee"]:
            return None
        if not self.cleaned_data["fee"]:
            raise forms.ValidationError("Укажите сумму комиссии.")
        return self.cleaned_data["fee"]


class CoverageForm(forms.Form):
    contributions = forms.CharField(max_length=65536, required=False)
    confirm_required = forms.TypedChoiceField(
        choices=(("1", "Подтверждаю"),),
        required=False,
        coerce=lambda v: v == "1",
        empty_value=False,
    )

    def clean_contributions(self) -> dict | None:
        if hasattr(self.data, "getlist") and len(self.data.getlist("contributions")) > 1:
            raise forms.ValidationError("Проверьте источники покрытия.")
        raw = self.cleaned_data["contributions"]
        return parse_choices(raw, allow_free=True) if raw else None


class BillDecisionForm(forms.Form):
    remainder = forms.ChoiceField(
        choices=(("later", "Доплачу позже"), ("close", "Закрыть платёж")), required=False
    )

    def clean(self) -> dict:
        data = super().clean()
        if hasattr(self.data, "getlist") and any(
            len(self.data.getlist(key)) > 1 for key in ("occurrence_id", "remainder")
        ):
            raise forms.ValidationError("Выберите один платёж и одно решение по остатку.")
        return data


class ExpensePreviewForm(MovementForm, CoverageForm, BillDecisionForm):
    occurrence_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    envelope_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    subcategory_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    new_envelope = forms.JSONField(required=False)
    new_subcategory = forms.JSONField(required=False)
    use_free = forms.TypedChoiceField(
        choices=[("1", "Да"), ("0", "Нет")],
        coerce=lambda v: v == "1",
        required=False,
        empty_value=False,
    )
    defer_coverage = forms.TypedChoiceField(
        choices=[("1", "Да"), ("0", "Нет")],
        coerce=lambda v: v == "1",
        required=False,
        empty_value=False,
    )

    def clean_new_envelope(self) -> dict | None:
        value = self.cleaned_data.get("new_envelope")
        if value is not None and (
            not isinstance(value, dict)
            or not value
            or not all(isinstance(v, str) for v in value.values())
            or set(value)
            - {
                "name",
                "icon_id",
                "color_id",
                "description",
                "envelope_type",
                "target_amount",
                "deadline",
            }
        ):
            raise forms.ValidationError("Проверьте данные конверта.")
        return value


class ExpenseForm(ExpensePreviewForm):
    # Only for replaying a successful submission made before envelope entry.
    category_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    confirmation = forms.CharField(required=False, max_length=128, empty_value=None)


class IncomeForm(MovementForm):
    income_source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)


class ReconciliationPreviewForm(forms.Form):
    releases = forms.CharField(max_length=65536, required=False)

    def clean_releases(self) -> dict:
        if hasattr(self.data, "getlist") and len(self.data.getlist("releases")) > 1:
            raise forms.ValidationError("Проверьте выбранные конверты и суммы.")
        return parse_choices(self.cleaned_data["releases"])

    account_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1)
    observed_balance = forms.CharField(max_length=32)


class ReconciliationForm(ReconciliationPreviewForm):
    confirm_overdraft = forms.TypedChoiceField(
        choices=(("1", "Подтверждаю отрицательный остаток"),),
        required=False,
        coerce=lambda value: value == "1",
        empty_value=False,
    )
    submission_key = forms.UUIDField()
    # Only an explicit adjustment action may change the balance.
    adjust = forms.TypedChoiceField(
        choices=(("0", "Баланс верный"), ("1", "Сохранить корректировку")),
        coerce=lambda value: value == "1",
    )
    comment = forms.CharField(max_length=1000, required=False, strip=False)
