from django import forms
from django.core.exceptions import ValidationError
from django.http import Http404, QueryDict

from budgets.models import Budget
from shared.icons import IconField
from shared.names import normalize_name
from shared.palette import PaletteField

from .models import ExpenseCategory, IncomeSource, SpendingType
from .services import check_category_name
from .sources import check_source_name, normalize_source_name


class CatalogueStyleForm(forms.Form):
    revision = forms.IntegerField(min_value=0, max_value=2**63 - 1, widget=forms.HiddenInput)
    name = forms.CharField(
        label="Название",
        strip=False,
        widget=forms.TextInput(attrs={"data-maxlength": 100, "autocomplete": "off"}),
    )
    icon_id = IconField()
    color_id = PaletteField()

    def __init__(
        self,
        data: QueryDict | None = None,
        *,
        budget: Budget | None = None,
        auto_id: str | bool = "id_%s",
    ) -> None:
        super().__init__(data, auto_id=auto_id)
        if self.is_bound and budget is None:
            raise ValueError("A bound catalogue form requires a budget.")
        self.budget = budget

    def clean(self) -> dict:
        data = super().clean()
        if set(self.data) - set(self.fields) - {"csrfmiddlewaretoken"}:
            self.add_error(None, "Недопустимые поля формы.")
        return data


class CategoryForm(CatalogueStyleForm):
    envelope_choice = forms.CharField(required=False, max_length=19, widget=forms.HiddenInput)
    confirmation = forms.CharField(required=False, widget=forms.HiddenInput)
    kind = forms.ChoiceField(
        choices=[("root", "Категория"), ("child", "Подкатегория")],
        initial="root",
        widget=forms.HiddenInput,
    )
    color_id = PaletteField(required=False)
    spending_type = forms.ChoiceField(
        label="Тип расходов",
        required=False,
        choices=[("", "Выбери тип расходов"), *SpendingType.choices],
    )
    parent_id = forms.IntegerField(
        label="Родительская категория",
        required=False,
        min_value=1,
        max_value=2**63 - 1,
        widget=forms.Select(choices=[("", "Выбери категорию")]),
    )

    def __init__(
        self,
        data: QueryDict | None = None,
        *,
        budget: Budget | None = None,
        category: ExpenseCategory | None = None,
        auto_id: str | bool = "id_%s",
    ) -> None:
        super().__init__(data, budget=budget, auto_id=auto_id)
        self.category = category

    def clean_name(self) -> str:
        name = normalize_name(self.cleaned_data["name"])
        if len(name) > 100:
            raise ValidationError("Не более 100 символов.")
        return name

    def clean_parent_id(self) -> int | None:
        parent_id = self.cleaned_data["parent_id"]
        if parent_id is None:
            return None
        # Reject foreign or archived identifiers before other validation feedback.
        try:
            parent = self.budget.expense_categories.get(pk=parent_id, archived_at__isnull=True)
        except ExpenseCategory.DoesNotExist:
            raise Http404 from None
        if parent.parent_id is not None:
            raise ValidationError("Допускаются только два уровня категорий.")
        return parent_id

    def clean(self) -> dict:
        data = super().clean()

        for field in ("envelope_choice", "confirmation"):
            if len(self.data.getlist(field)) > 1:
                self.add_error(field, "Повторяющееся поле.")
        kind = data.get("kind")
        if self.category is not None:
            expected_kind = "child" if self.category.parent_id is not None else "root"
            if kind is not None and kind != expected_kind:
                self.add_error("kind", "Нельзя изменить уровень категории.")
            kind = expected_kind

        if self.category is not None or kind == "root":
            if "parent_id" in self.data:
                self.add_error("parent_id", "Родительскую категорию нельзя изменить.")

        if kind == "child":
            if (
                self.category is None
                and not data.get("parent_id")
                and "parent_id" not in self.errors
            ):
                self.add_error("parent_id", "Выбери родительскую категорию.")
            for field in ("color_id", "spending_type"):
                if field in self.data:
                    self.add_error(field, "Это поле наследуется от родительской категории.")
        elif kind == "root":
            if not data.get("color_id") and "color_id" not in self.errors:
                self.add_error("color_id", "Выбери цвет категории.")
            if not data.get("spending_type") and "spending_type" not in self.errors:
                self.add_error("spending_type", "Выбери тип расходов.")

        if "name" in data:
            check_category_name(
                self.budget, data["name"], exclude_pk=self.category.pk if self.category else None
            )
        return data


class IncomeSourceForm(CatalogueStyleForm):
    def __init__(
        self,
        data: QueryDict | None = None,
        *,
        budget: Budget | None = None,
        source: IncomeSource | None = None,
        auto_id: str | bool = "id_%s",
    ) -> None:
        super().__init__(data, budget=budget, auto_id=auto_id)
        self.source = source

    def clean(self) -> dict:
        data = super().clean()
        if "name" in data:
            data["name"] = normalize_source_name(data["name"])
            check_source_name(
                self.budget, data["name"], exclude_pk=self.source.pk if self.source else None
            )
        return data
