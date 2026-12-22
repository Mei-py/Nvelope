from unittest.mock import patch

import pytest
from django.db import OperationalError, connection, connections
from playwright.sync_api import sync_playwright


@pytest.mark.django_db
def test_health_checks_postgresql(client, django_assert_num_queries):
    assert connection.vendor == "postgresql"
    with django_assert_num_queries(1):
        response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.django_db
def test_database_outage_returns_safe_error(client):
    outage = OperationalError("private-db.example")
    with patch.object(connections["default"], "cursor", side_effect=outage):
        response = client.get("/health/")

    assert response.status_code == 503
    assert b"private-db.example" not in response.content


@pytest.mark.browser
def test_browser_can_reach_health_endpoint(live_server, request):
    # Close Playwright's event loop before Django flushes the test database.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=request.config.getoption("--browser-channel"))
        try:
            page = browser.new_page()
            response = page.goto(f"{live_server.url}/health/")
            assert response.status == 200
            assert response.json() == {"status": "ok"}
        finally:
            browser.close()
