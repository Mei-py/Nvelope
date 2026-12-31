from datetime import date
from html import unescape

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from access.services import create_user
from accounts.models import Account
from accounts.services import create_account, new_creation_key

pytestmark = pytest.mark.django_db


def add(user, kind, name, amount, **options):
    user.budget.refresh_from_db()
    return create_account(
        user,
        account_type=kind,
        name=name,
        icon_id="home-house",
        color_id="01",
        opening_date=date(2020, 1, 1),
        opening_amount=amount,
        creation_key=new_creation_key(),
        revision=user.budget.revision,
        **options,
    )


def page_text(html):
    html = html.partition('<dialog id="create-account"')[0]
    return " ".join(unescape(strip_tags(html.replace(">", "> "))).split())


def test_empty_page_excludes_another_owners_cards_and_archive(client):
    other = create_user("other_example")
    add(other, "cash", "Чужой кошелёк", 9876)
    archived = add(other, "cash", "Закрытый кошелёк", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())

    client.force_login(create_user("reader_example"))
    response = client.get(reverse("accounts"), {"budget_id": other.budget.pk})
    text = page_text(response.content.decode())
    assert "Счетов пока нет" in text
    assert "Создать первый счёт" in text
    assert "Всего на счетах 0 ₽" in text
    assert "Средства в бюджете 0 ₽" in text
    assert "Архив (0)" in text
    assert "кошелёк" not in text
    assert "9 876" not in text


def test_signed_totals_are_scoped_to_the_current_owner(client):
    owner = create_user("reader_example")
    other = create_user("other_example")
    add(other, "debit", "Чужая карта", 9000)
    add(owner, "debit", "Основная", "100.10")
    debt = add(owner, "debit", "Овердрафт", 0, include_in_total=False)
    # Simulate a later overdraft. Opening balances cannot be negative.
    Account.objects.filter(pk=debt.pk).update(current_balance="-20.05")
    reserve = add(owner, "debit", "Резерв", "10.50")
    Account.objects.filter(pk=reserve.pk).update(include_in_budget=False)

    client.force_login(owner)
    response = client.get(reverse("accounts"), {"budget_id": other.budget.pk})
    text = page_text(response.content.decode())
    assert "Всего на счетах 110,60 ₽" in text
    assert "Средства в бюджете 90,55 ₽" in text
    assert "Дебетовые 3 90,55 ₽" in text
    assert "-20,05 ₽" in text
    assert "Чужая карта" not in text


def test_page_groups_active_cards_and_escapes_user_text(client):
    owner = create_user("owner_example")
    add(owner, "debit", "Карта <b>один</b>", "45000.50", bank_name="Банк <i>Тест</i>")
    add(owner, "savings", "Резерв", 40000)
    add(owner, "cash", "Кошелёк", "11999.50")
    add(owner, "other", "Вклад", 100000)
    add(owner, "debit", "Для покупок", 8000)
    archived = add(owner, "cash", "Старый счёт", 0)
    Account.objects.filter(pk=archived.pk).update(archived_at=timezone.now())

    client.force_login(owner)
    html = client.get(reverse("accounts")).content.decode()
    assert "Карта &lt;b&gt;один&lt;/b&gt;" in html
    assert "Банк &lt;i&gt;Тест&lt;/i&gt;" in html
    text = page_text(html)
    assert "Всего на счетах 205 000 ₽" in text
    assert "Средства в бюджете 205 000 ₽" in text
    assert "Дебетовые 2 53 000,50 ₽" in text
    assert "45 000,50 ₽" in text
    assert "По умолчанию" in text
    assert "Вне бюджета" not in text
    assert "Архив (1)" in text
    assert "Старый счёт" not in text
    assert "Создать первый счёт" not in text
    names = ["Карта <b>один</b>", "Для покупок", "Резерв", "Кошелёк", "Вклад"]
    assert all(text.count(name) == 1 for name in names)
    assert sorted(names, key=text.index) == names
