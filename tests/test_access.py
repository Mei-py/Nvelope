from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

import pytest
from django.contrib.auth import SESSION_KEY
from django.db import connections
from django.test import Client
from django.utils import timezone
from playwright.sync_api import expect, sync_playwright

PASSWORD = "Marble-Pond-754!"
NEW_PASSWORD = "Lake-Sunset-487!"
CREDENTIALS = {"username": "anna_example", "password": PASSWORD}


@pytest.fixture
def anna(db, django_user_model):
    return django_user_model.objects.create_user(**CREDENTIALS)


@pytest.mark.parametrize("remember", [False, True])
def test_session_and_logout(client, anna, remember, settings):
    form = CREDENTIALS.copy()
    if remember:
        form["remember_me"] = "on"
    response = client.post("/login/", {**form, "next": "https://example.org/"})
    assert response.url == "/"
    cookie = response.cookies[settings.SESSION_COOKIE_NAME]
    assert cookie["httponly"]
    if remember:
        assert int(cookie["max-age"]) == pytest.approx(30 * 86400, abs=5)
    else:
        assert not cookie["expires"]
        assert not cookie["max-age"]

    assert client.get("/login/").url == "/"
    replay = Client()
    replay.cookies[settings.SESSION_COOKIE_NAME] = cookie.value
    assert client.get("/logout/").status_code == 405
    assert client.get("/").status_code == 200
    assert client.post("/logout/").url == "/login/"
    response = client.get("/login/")
    assert response.status_code == 200
    assert "form" in response.context
    for browser in (client, replay):
        assert browser.get("/").url.startswith("/login/")


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("/login/", "/"),
        ("/login/?next=/login/", "/"),
        ("./?next=/accounts/", "/"),
        ("/%6Cogin/?next=/accounts/", "/"),
        ("/login/%2e%2e/login/?next=/accounts/", "/"),
        ("https://example.org/", "/"),
        ("/accounts/", "/accounts/"),
    ],
)
def test_signed_in_bookmark_uses_safe_destination(client, anna, target, expected):
    client.force_login(anna)
    response = client.get("/login/", {"next": target})
    assert response.status_code == 302
    assert response.url == expected


def test_failed_sign_in_is_generic(client, anna, caplog):
    def error(credentials):
        response = client.post("/login/", credentials)
        assert response.status_code == 200
        assert SESSION_KEY not in client.session
        assert PASSWORD.encode() not in response.content
        return response.context["form"].non_field_errors().as_text()

    unknown = error({**CREDENTIALS, "username": "missing_example"})
    assert unknown
    assert error({**CREDENTIALS, "password": "wrong"}) == unknown
    anna.is_active = False
    anna.save()
    assert error(CREDENTIALS) == unknown
    assert PASSWORD not in caplog.text


@pytest.mark.django_db
def test_anonymous_requests(client):
    for path in ("/", "/password/change/", "/profile/fragment/"):
        assert client.get(path).url.startswith("/login/")
    assert client.post("/password/change/").url.startswith("/login/")
    assert client.get("/profile/fragment/", HTTP_HX_REQUEST="true").status_code != 200


def test_forms_require_csrf(anna):
    browser = Client(enforce_csrf_checks=True)
    assert browser.post("/login/", CREDENTIALS).status_code == 403
    browser.force_login(anna)
    for path in ("/logout/", "/password/change/"):
        assert browser.post(path).status_code == 403


def test_user_scope_and_password_change(client, anna, django_user_model):
    boris = django_user_model.objects.create_user(username="boris_example", password=PASSWORD)
    client.force_login(anna)
    other_device = Client()
    other_device.force_login(anna)
    second_user = Client()
    second_user.force_login(boris)
    for path in ("/settings/", "/profile/fragment/"):
        for browser, owner, other in ((client, anna, boris), (second_user, boris, anna)):
            response = browser.get(path, {"user_id": other.pk}, HTTP_HX_REQUEST="true")
            assert response.status_code == 200
            assert owner.username.encode() in response.content
            assert other.username.encode() not in response.content
    assert client.get("/admin/").url.startswith("/admin/login/")
    form = {
        "user_id": boris.pk,
        "old_password": PASSWORD,
        "new_password1": NEW_PASSWORD,
        "new_password2": NEW_PASSWORD,
    }
    for invalid in (
        {"old_password": "wrong"},
        {"new_password2": "typo"},
        {"new_password1": "123", "new_password2": "123"},
    ):
        response = client.post("/password/change/", form | invalid)
        assert response.context["form"].errors
    assert client.post("/password/change/", form).url == "/"
    assert client.get("/").status_code == 200
    assert other_device.get("/").url.startswith("/login/")
    assert second_user.get("/").status_code == 200
    assert not other_device.login(**CREDENTIALS)
    assert other_device.login(username=anna.username, password=NEW_PASSWORD)


@pytest.mark.django_db
def test_admin_user_management(admin_client, client, django_user_model):
    index = admin_client.get("/admin/")
    assert [
        model["object_name"] for app in index.context["app_list"] for model in app["models"]
    ] == ["User"]
    create = {
        "username": CREDENTIALS["username"],
        "password1": PASSWORD,
        "password2": PASSWORD,
        "usable_password": "true",
    }
    assert admin_client.post("/admin/auth/user/add/", create).status_code == 302
    assert client.login(**CREDENTIALS)
    user = django_user_model.objects.get(username=CREDENTIALS["username"])
    reset = {
        "password1": NEW_PASSWORD,
        "password2": NEW_PASSWORD,
        "usable_password": "true",
        "set-password": "1",
    }
    assert admin_client.post(f"/admin/auth/user/{user.pk}/password/", reset).status_code == 302
    assert client.get("/").url.startswith("/login/")
    assert not client.login(**CREDENTIALS)
    assert client.login(username=user.username, password=NEW_PASSWORD)


@pytest.mark.django_db
@pytest.mark.parametrize("path", ["/login/", "/admin/login/"])
def test_failed_attempt_window(path, admin_user, client, settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    admin_user.set_password(PASSWORD)
    admin_user.save()
    valid = {"username": admin_user.username, "password": PASSWORD}
    invalid = {**valid, "password": "wrong"}
    start = timezone.now()
    with patch("access.throttling.now", return_value=start) as clock:
        client.post(path, invalid)
        clock.return_value = start + timedelta(minutes=16)
        for _ in range(4):
            client.post(path, invalid)
        assert client.post(path, valid).status_code == 302
        client.logout()

        alternate = "/admin/login/" if path == "/login/" else "/login/"
        for endpoint in (path, path, path, path, alternate):
            client.post(endpoint, invalid)
        clock.return_value += timedelta(minutes=14, seconds=59)
        for endpoint in (path, alternate):
            assert client.post(endpoint, valid).status_code == 200
            assert SESSION_KEY not in client.session
        clock.return_value += timedelta(seconds=2)
        assert client.post(path, valid).status_code == 302


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("valid_count", [0, 2], ids=["all-failed", "mixed"])
def test_concurrent_sign_ins(client, django_user_model, settings, valid_count):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    other = {**CREDENTIALS, "username": "boris_example"}
    target = django_user_model.objects.create_user(**CREDENTIALS)
    django_user_model.objects.create_user(**other)
    ready = Barrier(5, timeout=15)

    def try_login(valid):
        try:
            browser = Client()
            ready.wait()
            response = browser.post(
                "/login/", CREDENTIALS if valid else {**CREDENTIALS, "password": "wrong"}
            )
            if valid:
                assert response.status_code == 302
                assert browser.session[SESSION_KEY] == str(target.pk)
            else:
                assert response.status_code == 200
                assert SESSION_KEY not in browser.session
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=5) as pool:
        attempts = [pool.submit(try_login, i < valid_count) for i in range(5)]
        for attempt in attempts:
            attempt.result()

    response = client.post("/login/", CREDENTIALS)
    if valid_count:
        assert response.url == "/"
    else:
        assert response.context["form"].has_error("__all__", "throttled")
        assert SESSION_KEY not in client.session
    assert Client().post("/login/", other).url == "/"


@pytest.mark.browser
def test_remembered_session_survives_restart_until_logout(
    live_server, request, django_user_model, tmp_path
):
    django_user_model.objects.create_user(**CREDENTIALS)
    with sync_playwright() as playwright:

        def reopen():
            return playwright.chromium.launch_persistent_context(
                tmp_path, channel=request.config.getoption("--browser-channel")
            )

        with reopen() as browser:
            page = browser.new_page()
            page.goto(live_server.url + "/login/")
            page.get_by_label("Логин", exact=True).fill(CREDENTIALS["username"])
            page.get_by_label("Пароль", exact=True).fill(PASSWORD)
            page.get_by_label("Запомнить меня").check()
            page.get_by_role("button", name="Войти").click()
            expect(page.locator("h1")).to_have_text("Главная")
        with reopen() as browser:
            page = browser.new_page()
            page.goto(live_server.url + "/settings/")
            page.get_by_role("button", name="Выйти").click(timeout=5000)
            expect(page.locator("h1")).to_have_text("Вход")
        with reopen() as browser:
            page = browser.new_page()
            page.goto(live_server.url + "/")
            expect(page.locator("h1")).to_have_text("Вход")


@pytest.mark.browser
@pytest.mark.parametrize("width, height", [(390, 844), (1366, 768)])
def test_access_journey(live_server, request, django_user_model, width, height):
    django_user_model.objects.create_user(**CREDENTIALS)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(f"{live_server.url}/login/")
            page.evaluate("document.fonts.ready")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_label("Логин", exact=True).fill(CREDENTIALS["username"])
            password = page.get_by_label("Пароль", exact=True)
            expect(page.get_by_label("Логин", exact=True)).to_have_attribute(
                "autocomplete", "username"
            )
            expect(password).to_have_attribute("autocomplete", "current-password")
            expect(password).to_have_attribute("type", "password")
            page.get_by_role("button", name="Показать пароль").click()
            expect(password).to_have_attribute("type", "text")
            page.get_by_role("button", name="Скрыть пароль").click()
            expect(password).to_have_attribute("type", "password")
            password.fill(PASSWORD)
            page.get_by_label("Запомнить меня").check()
            password.press("Enter")
            expect(page.locator("h1")).to_have_text("Главная")
            page.goto(live_server.url + "/settings/")
            page.get_by_role("link", name="Изменить пароль").click()
            page.get_by_label("Текущий пароль", exact=True).fill(PASSWORD)
            page.get_by_label("Новый пароль", exact=True).fill(NEW_PASSWORD)
            page.get_by_label("Повторите новый пароль", exact=True).fill(NEW_PASSWORD)
            page.get_by_role("button", name="Сохранить пароль").click()
            page.get_by_role("button", name="Выйти").click()
            expect(page.get_by_role("button", name="Войти")).to_be_visible()
        finally:
            browser.close()


def test_password_dialog_endpoint(anna):
    path = "/password/change/"
    client = Client(enforce_csrf_checks=True, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
    client.force_login(anna)
    data = {"old_password": PASSWORD, "new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD}
    assert client.post(path, data).status_code == 403
    client.get("/settings/")
    csrf = client.cookies["csrftoken"].value
    response = client.post(path, data | {"old_password": "wrong"}, HTTP_X_CSRFTOKEN=csrf)
    assert response.status_code == 422
    assert response.json()["errors"]["old_password"][0]["code"] == "password_incorrect"
    assert NEW_PASSWORD.encode() not in response.content
    response = client.post(path, data, HTTP_X_CSRFTOKEN=csrf)
    assert response.status_code == 200
    assert response.json() == {"message": "Пароль изменён."}
    assert client.get("/settings/").status_code == 200
    anna.refresh_from_db()
    assert anna.check_password(NEW_PASSWORD)
