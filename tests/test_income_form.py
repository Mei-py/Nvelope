from contextlib import contextmanager
from datetime import date, time, timedelta
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

from access.models import UserPreferences
from access.services import create_user
from accounts.services import create_account, new_creation_key

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def owner(client):
    user = create_user("income_form_example")
    client.force_login(user)
    return user


def seed(user):
    return create_account(
        user,
        name="Карта",
        account_type="debit",
        icon_id="finance-card",
        color_id="18",
        opening_amount=15000,
        opening_date=date(2020, 1, 1),
        creation_key=new_creation_key(),
        revision=0,
    )


def source(account, name="Аванс", **kwargs):
    return account.budget.income_sources.create(
        name=name, color_id="18", icon_id="finance-card", **kwargs
    )


@pytest.fixture
def account(owner):
    return seed(owner)


@pytest.fixture
def receipt(client, account):
    draft = client.get(reverse("income")).json()
    return {
        "account_id": str(account.pk),
        "amount": "50 000,55",
        "effective_date": draft["effective_date"],
        "effective_time": "23:59",
        "submission_key": draft["submission_key"],
        "revision": draft["revision"],
        "comment": "За апрель",
    }


@pytest.mark.parametrize("route", ["income", "income_preview"])
def test_income_requires_login_and_csrf(route, owner, client):
    url = reverse(route)
    strict = Client(enforce_csrf_checks=True)
    assert strict.post(url).status_code == 403
    assert Client().post(url).url == f"{reverse('login')}?next={url}"
    strict.force_login(owner)
    assert strict.post(url).status_code == 403
    assert client.put(url).status_code == 405
    assert not owner.budget.submissions.exists()


def test_income_draft_and_preview_hide_unavailable_choices(client, account, receipt):
    other = seed(create_user("foreign_income_example"))
    foreign = source(other)
    archived = source(account, "Премия", archived_at=timezone.now())
    response = client.get(reverse("income"))
    assert "no-store" in response["Cache-Control"]
    draft = response.json()
    assert [row["id"] for row in draft["accounts"]] == [str(account.pk)]
    assert draft["sources"] == []
    assert draft["effective_date"] == account.budget.local_date().isoformat()
    time.fromisoformat(draft["effective_time"])
    for route in ["income_preview", "income"]:
        for field, pk in (
            ("account_id", other.pk),
            ("income_source_id", foreign.pk),
            ("income_source_id", archived.pk),
        ):
            assert client.post(reverse(route), receipt | {field: pk}).status_code == 404
    assert account.movements.count() == other.movements.count() == 1


def test_preview_then_save_without_source_and_retry(client, account, receipt):
    preview = client.post(reverse("income_preview"), receipt).json()
    assert preview["current_balance"] == "15000.00"
    assert preview["projected_balance"] == "65000.55"
    assert preview["free_before"] == "15000.00"
    assert preview["free_after"] == "65000.55"
    assert preview["gap_before"] == preview["gap_after"] == "0.00"
    assert account.movements.count() == 1 and not account.budget.submissions.exists()
    url = reverse("income")
    saved = client.post(url, receipt)
    assert saved.status_code == 201
    assert saved.json()["draft"]["submission_key"] != receipt["submission_key"]
    assert client.post(url, receipt).json()["id"] == saved.json()["id"]
    assert client.post(url, receipt | {"amount": "10"}).status_code == 422
    assert (
        client.post(
            url, receipt | {"submission_key": saved.json()["draft"]["submission_key"]}
        ).status_code
        == 409
    )
    account.refresh_from_db()
    assert account.current_balance == Decimal("65000.55")
    movement = account.movements.get(movement_type="income")
    assert movement.income_source_id is None and movement.comment == "За апрель"
    assert movement.effective_time == time(23, 59)
    assert not movement.expense_lines.exists()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("amount", "-15"),
        ("amount", "0"),
        ("amount", "0,001"),
        ("effective_date", "2019-12-31"),
        ("effective_time", ""),
        ("comment", "я" * 1001),
        ("income_source_id", "abc"),
    ],
)
def test_invalid_income_rejected_before_writing(client, account, receipt, field, value):
    for route in ("income_preview", "income"):
        result = client.post(reverse(route), receipt | {field: value})
        assert result.status_code == 422 and field in result.json()["errors"]
    assert account.movements.count() == 1 and not account.budget.submissions.exists()


def test_source_shortcuts_use_ninety_day_frequency_then_recency(client, account, receipt):
    sources = [source(account, name) for name in ("Аванс", "Премия", "Оклад", "Подарки", "Гонорар")]
    today = account.budget.local_date()
    for index, days in [(0, 7), (0, 10), (1, 1), (2, 2), (3, 95)]:
        result = client.post(
            reverse("income"),
            receipt
            | {
                "income_source_id": sources[index].pk,
                "effective_date": (today - timedelta(days=days)).isoformat(),
            },
        )
        assert result.status_code == 201
        draft = result.json()["draft"]
        receipt.update(revision=draft["revision"], submission_key=draft["submission_key"])
    assert [row["name"] for row in draft["sources"]] == [
        "Аванс",
        "Премия",
        "Оклад",
        "Гонорар",
        "Подарки",
    ]


@pytest.fixture
def open_income(live_server, request, settings, owner, client):
    @contextmanager
    def open_dialog(*, mobile=False):
        if mobile:
            UserPreferences.objects.update_or_create(user=owner, defaults={"theme": "dark"})
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=request.config.getoption("--browser-channel")
            )
            width, height = (390, 844) if mobile else (1366, 768)
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(6000)
            cookie = settings.SESSION_COOKIE_NAME
            page.context.add_cookies(
                [{"name": cookie, "value": client.cookies[cookie].value, "url": live_server.url}]
            )
            page.goto(live_server.url + reverse("transactions"))
            page.locator("[data-open-income]").click()
            dialog = page.locator("#income-dialog")
            expect(dialog.locator("[name=amount]")).to_be_focused()
            assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
            try:
                yield page, dialog
            finally:
                browser.close()

    return open_dialog


def button(dialog, name):
    return dialog.get_by_role("button", name=name, exact=True)


def select_style(dialog):
    dialog.locator(".icon-trigger").click()
    dialog.locator('[data-icon="finance-card"]').click()
    dialog.locator(".icon-apply").click()
    dialog.locator('[name=color_id][value="18"]').check()


@pytest.mark.browser
def test_income_preview_covers_gap_before_adding_free_cash(open_income, account, allocate):
    from test_standalone_funding import envelope

    user = account.budget.owner
    vacation = envelope(user, "Отпуск", "savings")
    allocate(account.budget.envelopes.get(pk=vacation), 20000)
    with open_income(mobile=True) as (page, dialog):
        amount = dialog.locator("[name=amount]")
        amount.fill("2000")
        expect(dialog.locator("[data-gap-before]")).to_have_text("5 000 ₽")
        expect(dialog.locator("[data-gap-after]")).to_have_text("3 000 ₽")
        amount.fill("7000")
        expect(dialog.locator("[data-free-after]")).to_have_text("2 000 ₽")
        expect(dialog.locator("[data-gap-after]")).to_have_text("0 ₽")
        page.evaluate("document.fonts.ready")
        assert dialog.locator(".modal-body").evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        amount.fill("")
        expect(dialog.locator("[data-income-free]")).to_be_hidden()
        expect(dialog.locator("[data-income-gap]")).to_be_hidden()


@pytest.mark.browser
def test_income_settings_keep_fields_still_without_transient_scroll(open_income, account):
    with open_income() as (page, dialog):
        page.set_viewport_size({"width": 1366, "height": 960})
        expect(dialog.locator("[name=account_id]")).to_have_value(str(account.pk))
        page.emulate_media(reduced_motion="no-preference")
        page.evaluate("document.fonts.ready")
        geometry = dialog.evaluate(
            """async dialog => {
                const body = dialog.querySelector(".modal-body");
                const toggle = dialog.querySelector(".expense-settings-toggle");
                const panel = dialog.querySelector(".movement-settings");
                const amount = dialog.querySelector("[name=amount]");
                function measure() {
                    const {x, y, width} = amount.getBoundingClientRect();
                    return [x, y, width, body.scrollHeight - body.clientHeight];
                }
                const samples = [measure()];
                for (const expanded of [true, false]) {
                    toggle.click();
                    const slide = panel.getAnimations()[0];
                    slide.pause();
                    for (const fraction of [0, 0.1, 0.5, 0.9]) {
                        slide.currentTime = fraction * slide.effect.getTiming().duration;
                        samples.push(measure());
                    }
                    const done = new Promise(resolve => slide.addEventListener("finish", resolve));
                    slide.finish();
                    await done;
                }
                return samples;
            }"""
        )
        assert geometry[0][-1] == 0
        for frame in geometry:
            assert frame == pytest.approx(geometry[0], abs=1)


@pytest.mark.browser
@pytest.mark.parametrize("count", [0, 1, 2, 3])
def test_income_source_shortcut_layout(open_income, account, count):
    for name in ["Аванс", "Премия", "Оклад"][:count]:
        source(account, name)
    with open_income(mobile=True) as (page, dialog):
        shortcuts = dialog.locator(".expense-tiles button")
        expect(shortcuts).to_have_count(count)
        for width in (320, 390, 1366):
            page.set_viewport_size({"width": width, "height": 844})
            section = dialog.locator(".entry-choice").bounding_box()
            picker = button(dialog, "Все источники").bounding_box()
            if count or width <= 760:
                assert picker["x"] + picker["width"] == pytest.approx(
                    section["x"] + section["width"], abs=1
                )
            if width > 760:
                for tile in shortcuts.all():
                    box = tile.bounding_box()
                    assert box["y"] == picker["y"]
                    assert box["height"] == picker["height"]
                if count:
                    assert shortcuts.first.bounding_box()["x"] == section["x"]
                continue
            expect(dialog.locator("[name=account_id]")).to_have_css("padding-left", "12px")
            heading = dialog.locator(".entry-choice h3").bounding_box()
            assert picker["y"] + picker["height"] / 2 == pytest.approx(
                heading["y"] + heading["height"] / 2, abs=1
            )
            if not count:
                continue
            row = dialog.locator(".expense-tiles").bounding_box()
            assert picker["y"] + picker["height"] <= row["y"]
            assert row["width"] == pytest.approx(section["width"], abs=1)
            tile_width = (row["width"] - (count - 1) * 8) / count
            for index, tile in enumerate(shortcuts.all()):
                expect(tile).to_have_css("border-radius", "12px")
                left = row["x"] + index * (tile_width + 8)
                assert tile.bounding_box() == pytest.approx(
                    row | {"x": left, "width": tile_width}, abs=1
                )
                icon = tile.locator(".expense-icon").bounding_box()
                label = tile.locator("span:last-child").bounding_box()
                if count == 1:
                    assert row["height"] == 44
                    assert icon["x"] + icon["width"] < label["x"]
                else:
                    assert icon["y"] + icon["height"] < label["y"]


@pytest.mark.browser
def test_mobile_optional_source_and_lost_response(open_income, account):
    account.include_in_budget = False
    account.save(update_fields=["include_in_budget"])
    for i in range(7):
        source(account, f"Выплата {i}")
    with open_income(mobile=True) as (page, dialog):
        expect(dialog.locator(".income-excluded")).to_have_count(0)
        shortcuts = dialog.locator(".expense-tiles button")
        expect(shortcuts).to_have_count(3)
        amount = dialog.locator(".expense-amount .expense-field").bounding_box()
        destination = dialog.locator(".expense-account .expense-field").bounding_box()
        assert amount["x"] + amount["width"] < destination["x"]
        assert destination["width"] == pytest.approx(amount["width"], abs=1)
        assert destination["y"] == pytest.approx(amount["y"], abs=1)
        assert shortcuts.first.bounding_box()["y"] > amount["y"] + amount["height"]
        initial = shortcuts.all_text_contents()
        before = dialog.bounding_box()
        button(dialog, "Все источники").click()
        search = dialog.get_by_label("Поиск источника")
        expect(search).to_be_focused()
        assert dialog.bounding_box() == pytest.approx(before, abs=1)
        button(dialog, "Все источники").click()
        expect(search).to_be_hidden()
        button(dialog, "Все источники").click()
        expect(search).to_be_focused()
        results = dialog.locator(".expense-results button")
        expect(results).to_have_count(7)
        choices = dialog.locator(".expense-results")
        assert choices.evaluate("el => el.scrollHeight > el.clientHeight")
        results.last.scroll_into_view_if_needed()
        assert choices.evaluate("el => el.scrollTop > 0")
        assert dialog.bounding_box() == pytest.approx(before, abs=1)
        fourth = results.nth(3).inner_text()
        search.fill(fourth)
        expect(results).to_have_count(1)
        results.first.click()
        expect(search).to_be_hidden()
        expect(shortcuts).to_have_text([*initial[:2], fourth])
        expect(shortcuts.last).to_have_attribute("aria-pressed", "true")
        shortcuts.last.click()
        expect(shortcuts).to_have_text(initial)
        expect(dialog.locator("[name=income_source_id]")).to_have_value("")
        dialog.locator("[name=amount]").fill("250")
        settings = button(dialog, "Доп. настройки")
        expect(settings).to_have_attribute("aria-expanded", "false")
        expect(dialog.locator("[name=effective_date]")).to_be_hidden()
        expect(dialog.locator("[name=effective_time]")).to_be_hidden()
        expect(dialog.locator("[name=comment]")).to_be_hidden()
        settings.click()
        dialog.locator("[name=comment]").fill("Возврат")
        dialog.locator("[name=effective_time]").fill("11:30")
        dialog.locator("[name=effective_date]").fill("2024-01-02")
        expect(dialog.locator("[name=effective_time]")).to_have_value("11:30")
        expect(dialog.locator("[data-projected]")).to_contain_text("250")
        settings.click()
        expect(dialog.locator("[name=comment]")).to_be_hidden()

        def lose_response(route):
            assert route.fetch().status == 201
            route.abort()

        page.route("**" + reverse("income"), lose_response, times=1)
        button(dialog, "Сохранить").click()
        expect(dialog.locator("[name=comment]")).to_have_value("Возврат")
        button(dialog, "Повторить").click()
        expect(dialog).to_be_hidden()
    movement = account.movements.get(movement_type="income")
    assert movement.income_source_id is None and movement.effective_time == time(11, 30)
    assert movement.effective_date == date(2024, 1, 2) and movement.comment == "Возврат"
    account.refresh_from_db()
    assert account.current_balance == 15250


@pytest.mark.browser
def test_first_account_and_source_survive_cancel(open_income, owner):
    with open_income() as (page, dialog):
        dialog.locator("[name=amount]").fill("250")
        button(dialog, "Доп. настройки").click()
        dialog.locator("[name=comment]").fill("За май")
        dialog.locator("[name=effective_date]").fill("2024-01-02")
        button(dialog, "Создать первый счёт").click()
        editor = page.locator("#create-account")
        expect(editor.locator("[name=opening_date]")).to_have_value("2024-01-02")
        editor.locator("[name=name]").fill("Карта")
        editor.locator("[name=account_type]").select_option("debit")
        editor.locator("[name=opening_amount]").fill("100")
        select_style(editor)
        editor.locator("[type=submit]").click()
        expect(dialog.locator("[data-projected]")).to_contain_text("350")
        button(dialog, "Все источники").click()
        dialog.get_by_label("Поиск источника").fill("Премия")
        button(dialog, "Создать источник").click()
        editor = page.locator("#source-dialog")
        expect(editor.locator("[name=name]")).to_have_value("Премия")
        editor.locator("[name=name]").fill("Премия за май")
        select_style(editor)
        editor.locator("[type=submit]").click()
        expect(button(dialog, "Премия за май")).to_have_attribute("aria-pressed", "true")
        expect(dialog.locator("[name=comment]")).to_have_value("За май")
        expect(dialog.locator("[name=effective_date]")).to_have_value("2024-01-02")
        expect(dialog.locator("[data-projected]")).to_contain_text("350")
        button(dialog, "Отмена").click()
        page.locator("#discard-dialog [value=confirm]").click()
        expect(dialog).to_be_hidden()
    assert owner.budget.income_sources.get().name == "Премия за май"
    assert owner.budget.accounts.get().current_balance == 100


@pytest.mark.browser
def test_pending_source_editor_blocks_income_submission(open_income, account):
    source(account)
    with open_income() as (page, dialog):
        dialog.locator("[name=amount]").fill("250")
        button(dialog, "Все источники").click()
        pending = []
        page.route("**" + reverse("source_create"), pending.append, times=1)
        with page.expect_request("**" + reverse("source_create")):
            button(dialog, "Создать источник").click()
        expect(button(dialog, "Сохранить")).to_be_disabled()
        page.keyboard.press("Escape")
        expect(dialog).to_be_visible()
        pending[0].abort()
        expect(dialog.locator("#income-error")).to_be_visible()
        expect(button(dialog, "Сохранить")).to_be_enabled()
        button(dialog, "Аванс").first.click()
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    assert account.movements.get(movement_type="income").income_source.name == "Аванс"


@pytest.mark.browser
def test_archived_selection_requires_explicit_source_choice(open_income, account):
    selected = source(account)
    with open_income() as (page, dialog):
        button(dialog, "Аванс").click()
        # A concurrent settings request archives the selected source.
        url = page.url.removesuffix(reverse("transactions"))
        revision = page.request.get(url + reverse("income")).json()["revision"]
        archive = url + reverse("source_archive", args=[selected.pk])
        data = {
            "revision": revision,
            "csrfmiddlewaretoken": dialog.locator("[name=csrfmiddlewaretoken]").input_value(),
        }
        preview = page.request.post(archive, form=data).json()
        assert page.request.post(archive, form=data | {"confirmation": preview["confirmation"]}).ok
        dialog.locator("[name=amount]").fill("250")
        expect(dialog.locator("[data-source-unavailable]")).to_be_visible()
        button(dialog, "Сохранить").click()
        expect(dialog.get_by_label("Поиск источника")).to_be_focused()
        button(dialog, "Без источника").click()
        button(dialog, "Сохранить").click()
        expect(dialog).to_be_hidden()
    assert account.movements.get(movement_type="income").income_source_id is None
