from django import forms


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
    fee = forms.CharField(required=False, max_length=32, empty_value=None)
    confirmation = forms.CharField(required=False, max_length=128, empty_value=None)

    def clean_fee(self) -> str | None:
        if not self.cleaned_data["has_fee"]:
            return None
        if not self.cleaned_data["fee"]:
            raise forms.ValidationError("Укажите сумму комиссии.")
        return self.cleaned_data["fee"]


class ExpensePreviewForm(MovementForm):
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
    confirmation = forms.CharField(required=False, max_length=128, empty_value=None)


class IncomeForm(MovementForm):
    income_source_id = forms.IntegerField(min_value=1, max_value=2**63 - 1, required=False)


class ReconciliationPreviewForm(forms.Form):
    account_id = forms.IntegerField(min_value=1, max_value=2**63 - 1)
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1)
    observed_balance = forms.CharField(max_length=32)


class ReconciliationForm(ReconciliationPreviewForm):
    submission_key = forms.UUIDField()
    # Only an explicit adjustment action may change the balance.
    adjust = forms.TypedChoiceField(
        choices=(("0", "Баланс верный"), ("1", "Сохранить корректировку")),
        coerce=lambda value: value == "1",
    )
    comment = forms.CharField(max_length=1000, required=False, strip=False)
