import pytest
from django.contrib.auth import SESSION_KEY
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from access.models import UserPreferences
from access.services import create_user
from budgets.models import Budget


@pytest.mark.django_db(transaction=True)
def test_accounts_upgrade_and_empty_schema_reversal_preserve_personal_data(client):
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    tables = {"accounts_account", "accounts_accountmovement"}
    try:
        executor.migrate([("accounts", None)])
        assert tables.isdisjoint(connection.introspection.table_names())
        user = create_user("mira_example", password="Pine-River-194!")
        client.force_login(user)
        UserPreferences.objects.create(user=user, theme="dark")
        Budget.objects.filter(owner=user).update(revision=4, timezone="UTC")
        budget = Budget.objects.values().get(owner=user)
        password = user.password
        initial = [("accounts", "0001_initial")]
        for target in (initial, [("accounts", None)], initial):
            apps = MigrationExecutor(connection).migrate(target).apps
            if target == initial:
                assert tables.issubset(connection.introspection.table_names())
                for model in ("Account", "AccountMovement"):
                    assert not apps.get_model("accounts", model).objects.exists()
            else:
                assert tables.isdisjoint(connection.introspection.table_names())
            user.refresh_from_db()
            assert user.password == password
            assert client.session[SESSION_KEY] == str(user.pk)
            assert UserPreferences.objects.get(user=user).theme == "dark"
            assert Budget.objects.values().get(owner=user) == budget
    finally:
        MigrationExecutor(connection).migrate(latest)
