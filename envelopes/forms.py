import json

from django import forms

from shared.icons import IconField
from shared.palette import PaletteField

from .models import EnvelopeType


class RevisionForm(forms.Form):
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1, widget=forms.HiddenInput)

    def clean(self) -> dict:
        data = super().clean()
        if set(self.data) - set(self.fields) - {"csrfmiddlewaretoken"}:
            raise forms.ValidationError("Недопустимые поля формы.")
        return data


class LifecycleForm(RevisionForm):
    action = forms.ChoiceField(choices=[(key, key) for key in ("archive", "restore", "delete")])
    confirmation = forms.CharField(required=False, max_length=128, strip=False)
    name = forms.CharField(required=False, strip=False)

    def clean(self) -> dict:
        data = super().clean()
        if any(len(values) != 1 for _, values in self.data.lists()):
            raise forms.ValidationError("Повторяющееся поле.")
        return data


class FavoriteForm(RevisionForm):
    is_favorite = forms.TypedChoiceField(
        choices=(("true", "В избранное"), ("false", "Убрать из избранного")),
        coerce=lambda value: value == "true",
    )


class CategoryIdsField(forms.Field):
    """Keep 64-bit keys as strings in the browser, accept only canonical positive IDs."""

    def to_python(self, value: str | None) -> list[int] | None:
        if value is None:
            return None
        try:
            ids = json.loads(value)
            if isinstance(ids, list) and all(
                type(item) in (str, int)
                and str(item).isascii()
                and str(item).isdecimal()
                and not str(item).startswith("0")
                and len(str(item)) <= 19
                and int(item) < 2**63
                for item in ids
            ):
                return [int(item) for item in ids]
        except (ValueError, RecursionError):
            pass
        raise forms.ValidationError("Проверьте выбор категорий.")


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
    category_ids = CategoryIdsField(required=False, widget=forms.HiddenInput)
    whole_ids = CategoryIdsField(required=False, widget=forms.HiddenInput)
    category_confirmation = forms.CharField(
        required=False, max_length=128, empty_value=None, strip=False, widget=forms.HiddenInput
    )

    def clean_description(self) -> str:
        # FormData sends textarea line breaks as CRLF, the browser counts each as one.
        return self.cleaned_data["description"].replace("\r\n", "\n").replace("\r", "\n")

    def clean_is_favorite(self) -> bool:
        # A checkbox normally treats any nonempty string except "false" as checked.
        if self.data.get("is_favorite", "false") not in {"true", "false"}:
            raise forms.ValidationError("Проверьте отметку избранного.")
        return self.cleaned_data["is_favorite"]
