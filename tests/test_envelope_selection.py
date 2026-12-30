"""Stage 2.5. Exercise the complete selection posted by the envelope editor."""

import pytest
from django.core.exceptions import ValidationError

from access.services import create_user
from budgets.models import Budget
from categories.envelope_links import ReassignmentRequired
from categories.models import ExpenseCategory, SpendingType
from categories.services import create_category
from envelopes.models import EnvelopeVersion
from envelopes.services import EnvelopeDraft, create_envelope, edit_envelope

pytestmark = pytest.mark.django_db


@pytest.fixture
def branch():
    owner = create_user("selection_example")
    categories = owner.budget.expense_categories
    parent = categories.create(
        name="Транспорт",
        icon_id="transport-taxi",
        color_id="17",
        spending_type=SpendingType.EVERYDAY,
    )
    taxi = categories.create(name="Такси", icon_id="transport-taxi", parent=parent)
    bus = categories.create(name="Автобус", icon_id="transport-taxi", parent=parent)
    return owner, parent, taxi, bus


def draft(*rows, name="Поездки", whole=()):
    return EnvelopeDraft(
        name=name,
        envelope_type="everyday",
        icon_id="transport-taxi",
        color_id="17",
        category_ids=[row.pk for row in rows],
        whole_ids=[row.pk for row in whole],
    )


def links(*rows):
    return list(
        ExpenseCategory.objects.filter(pk__in=[row.pk for row in rows])
        .order_by("pk")
        .values_list("default_envelope_id", "exclude_from_parent")
    )


def test_individual_selection_never_implies_parent_and_whole_branch_inherits(branch):
    owner, parent, taxi, bus = branch
    card = create_envelope(owner, revision=0, draft=draft(taxi, bus))
    direct = (card.pk, False)
    assert links(parent, taxi, bus) == [(None, False), direct, direct]

    selection = draft(parent, taxi, bus, whole=[parent])
    with pytest.raises(ReassignmentRequired) as required:
        edit_envelope(owner, card.pk, revision=1, draft=selection)
    preview = required.value.preview
    assert {item["name"] for item in preview["conflicts"]} == {taxi.name, bus.name}
    assert links(parent, taxi, bus) == [(None, False), direct, direct]
    edit_envelope(
        owner,
        card.pk,
        revision=1,
        draft=selection,
        category_confirmation=preview["category_confirmation"],
    )
    assert links(parent, taxi, bus) == [direct, (None, False), (None, False)]
    new = create_category(
        owner, revision=2, name="Метро", parent_id=parent.pk, icon_id="transport-taxi"
    )
    assert new.default_envelope_id is None and new.effective_envelope_id == card.pk
    assert EnvelopeVersion.objects.count() == 1


def test_noop_preserves_explicit_matching_child_and_unchecked_exclusion(branch):
    owner, parent, taxi, bus = branch
    selection = draft(parent, taxi)
    card = create_envelope(owner, revision=0, draft=selection)
    assert links(taxi, bus) == [(None, False), (None, True)]
    ExpenseCategory.objects.filter(pk=taxi.pk).update(default_envelope=card)
    edit_envelope(owner, card.pk, revision=1, draft=selection)
    assert links(taxi, bus) == [(card.pk, False), (None, True)]
    assert Budget.objects.get(owner=owner).revision == 1


def test_partial_move_keeps_unchecked_child_and_rejects_stale_confirmation(branch):
    owner, parent, taxi, bus = branch
    old = create_envelope(owner, revision=0, draft=draft(parent, taxi, bus))
    card = create_envelope(owner, revision=1, draft=draft(name="Работа"))
    selection = draft(parent, taxi, name="Работа", whole=[parent])
    with pytest.raises(ReassignmentRequired) as required:
        edit_envelope(owner, card.pk, revision=2, draft=selection)
    token = required.value.preview["category_confirmation"]
    new = create_category(
        owner, revision=2, name="Метро", parent_id=parent.pk, icon_id="transport-taxi"
    )
    for revision, field in ((2, "revision"), (3, "confirmation")):
        with pytest.raises(ValidationError) as error:
            edit_envelope(
                owner, card.pk, revision=revision, draft=selection, category_confirmation=token
            )
        assert field in error.value.message_dict
    assert links(parent, taxi, bus, new) == [(old.pk, False)] + [(None, False)] * 3
    with pytest.raises(ReassignmentRequired) as fresh:
        edit_envelope(owner, card.pk, revision=3, draft=selection)
    edit_envelope(
        owner,
        card.pk,
        revision=3,
        draft=selection,
        category_confirmation=fresh.value.preview["category_confirmation"],
    )
    assert links(parent, taxi, bus, new) == [
        (card.pk, False),
        (None, False),
        (old.pk, False),
        (old.pk, False),
    ]
    assert Budget.objects.get(owner=owner).revision == 4
    # Detaching the override must not silently switch the child to its parent's new default.
    edit_envelope(owner, old.pk, revision=4, draft=draft(new))
    assert links(bus, new) == [(None, True), (old.pk, False)]
