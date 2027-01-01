import json

from django import forms

from shared.icons import IconField
from shared.palette import PaletteField

from .models import FAVORITE_LIMIT, EnvelopeType


class RevisionForm(forms.Form):
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1, widget=forms.HiddenInput)

    def clean(self) -> dict:
        data = super().clean()
        if set(self.data) - set(self.fields) - {"csrfmiddlewaretoken"}:
            raise forms.ValidationError("Недопустимые поля формы.")
        return data


class AddChildForm(RevisionForm):
    name = forms.CharField(strip=False)
    icon_id = IconField()


class LifecycleForm(RevisionForm):
    action = forms.ChoiceField(choices=[(key, key) for key in ("archive", "restore", "delete")])
    confirmation = forms.CharField(required=False, max_length=128, strip=False)
    name = forms.CharField(required=False, strip=False)

    def clean(self) -> dict:
        data = super().clean()
        if any(len(values) != 1 for _, values in self.data.lists()):
            raise forms.ValidationError("Повторяющееся поле.")
        return data


class TargetSlotForm(RevisionForm):
    """Only creation and a new star can request a particular empty Home position."""

    target_slot = forms.TypedChoiceField(
        choices=[(str(i), str(i)) for i in range(1, FAVORITE_LIMIT + 1)],
        coerce=int,
        empty_value=None,
        required=False,
    )

    def clean(self) -> dict:
        data = super().clean()
        if "target_slot" in self.data:
            if hasattr(self.data, "lists") and any(len(v) != 1 for _, v in self.data.lists()):
                raise forms.ValidationError("Повторяющееся поле.")
            if not data.get("is_favorite") or data.get("target_slot") is None:
                raise forms.ValidationError("Проверьте выбранное место в избранном.")
        return data


class FavoriteForm(TargetSlotForm):
    is_favorite = forms.TypedChoiceField(
        choices=(("true", "В избранное"), ("false", "Убрать из избранного")),
        coerce=lambda value: value == "true",
    )


class SubcategoriesField(forms.Field):
    def to_python(self, value: str | None) -> list[dict] | None:
        if value is None:
            return None
        try:
            rows = json.loads(value)
        except (ValueError, RecursionError):
            raise forms.ValidationError("Проверьте список категорий.") from None
        if not isinstance(rows, list):
            raise forms.ValidationError("Проверьте список категорий.")
        return rows


class EnvelopeForm(RevisionForm):
    name = forms.CharField(
        label="Название",
        strip=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Например, Продукты",
                "autocomplete": "off",
                "data-maxlength": 100,
            }
        ),
    )
    envelope_type = forms.ChoiceField(
        label="Тип конверта",
        choices=[("", "Выбрать тип"), *EnvelopeType.choices],
    )
    icon_id = IconField()
    color_id = PaletteField()
    description = forms.CharField(
        label="Описание",
        required=False,
        strip=False,
        widget=forms.Textarea(
            attrs={"rows": 2, "placeholder": "Необязательно", "data-maxlength": 1000}
        ),
    )
    target_amount = forms.CharField(
        label="Сумма цели",
        required=False,
        max_length=32,
        empty_value=None,
        widget=forms.TextInput(attrs={"inputmode": "decimal", "placeholder": "0"}),
    )
    deadline = forms.DateField(
        label="Срок",
        required=False,
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    is_favorite = forms.BooleanField(
        label="В избранное",
        required=False,
        widget=forms.CheckboxInput(attrs={"role": "switch", "value": "true"}),
    )
    confirmation = forms.CharField(
        required=False, max_length=128, empty_value=None, strip=False, widget=forms.HiddenInput
    )
    subcategories = SubcategoriesField(required=False, widget=forms.HiddenInput)
    bill_links = forms.CharField(required=False, widget=forms.HiddenInput, max_length=100_000)

    def clean_bill_links(self) -> list | None:
        if hasattr(self.data, "getlist") and len(self.data.getlist("bill_links")) > 1:
            raise forms.ValidationError("Повторяющееся поле.")
        if not self.cleaned_data["bill_links"]:
            return None
        try:
            rows = json.loads(self.cleaned_data["bill_links"])
        except (ValueError, RecursionError):
            raise forms.ValidationError("Проверьте выбранные платежи.") from None
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise forms.ValidationError("Проверьте выбранные платежи.")
        return rows

    def clean_subcategories(self) -> list[dict] | None:
        if hasattr(self.data, "getlist") and len(self.data.getlist("subcategories")) > 1:
            raise forms.ValidationError("Повторяющееся поле.")
        return self.cleaned_data["subcategories"]

    def clean_description(self) -> str:
        # FormData sends textarea line breaks as CRLF, the browser counts each as one.
        return self.cleaned_data["description"].replace("\r\n", "\n").replace("\r", "\n")

    def clean_is_favorite(self) -> bool:
        # A checkbox normally treats any nonempty string except "false" as checked.
        if self.data.get("is_favorite", "false") not in {"true", "false"}:
            raise forms.ValidationError("Проверьте отметку избранного.")
        return self.cleaned_data["is_favorite"]


class CreateEnvelopeForm(EnvelopeForm, TargetSlotForm):
    """Keep targeted placement out of edits, type previews and inline purchases."""
