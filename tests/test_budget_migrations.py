from datetime import timedelta

import pytest
from django.contrib.auth.hashers import make_password
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils.timezone import now


@pytest.mark.django_db(transaction=True)
def test_upgrade_preserves_existing_users_and_backfills_only_missing_budgets():
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    try:
        apps = executor.migrate([("budgets", None)]).apps
        User = apps.get_model("auth", "User")
        Preferences = apps.get_model("access", "UserPreferences")
        Session = apps.get_model("sessions", "Session")
        password = make_password("Winter-Ridge-825!")
        user = User.objects.create(username="ira_example", password=password)
        staff = User.objects.create(username="admin_example", is_superuser=True, is_staff=True)
        Preferences.objects.create(user=user, theme="dark")
        session = Session.objects.create(
            session_key="example_session",
            session_data="saved",
            expire_date=now() + timedelta(days=1),
        )

        schema = [("budgets", "0001_initial")]
        executor = MigrationExecutor(connection)
        executor.migrate(schema)
        Budget = executor.loader.project_state(schema).apps.get_model("budgets", "Budget")
        existing = Budget.objects.create(owner_id=staff.pk, timezone="UTC", revision=7)
        fill = [("budgets", "0002_backfill_budgets")]
        MigrationExecutor(connection).migrate(fill)
        new = Budget.objects.get(owner_id=user.pk)
        assert new.timezone == "Europe/Moscow"
        assert new.revision == 0

        # Reverse only the data migration, then exercise the same upgrade again.
        MigrationExecutor(connection).migrate(schema)
        assert Budget.objects.filter(pk=new.pk).exists()
        MigrationExecutor(connection).migrate(fill)
        assert Budget.objects.count() == 2
        assert Budget.objects.get(owner_id=user.pk).pk == new.pk
        existing.refresh_from_db()
        assert existing.timezone == "UTC"
        assert existing.revision == 7
        assert User.objects.get(pk=user.pk).password == password
        assert Preferences.objects.get(user_id=user.pk).theme == "dark"
        assert Session.objects.get(pk=session.pk).session_data == "saved"
    finally:
        MigrationExecutor(connection).migrate(latest)
