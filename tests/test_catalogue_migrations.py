from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import SESSION_KEY
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from access.models import UserPreferences
from access.services import create_user
from accounts.models import Account
from accounts.services import create_account, new_creation_key
from budgets.models import Budget


@pytest.mark.django_db(transaction=True)
def test_catalogue_schema_upgrade_preserves_existing_accounts_and_personal_data(client):
    executor = MigrationExecutor(connection)
    latest = executor.loader.graph.leaf_nodes()
    tables = {"categories_expensecategory", "categories_incomesource"}
    initial = [("categories", "0001_initial")]
    empty = [("categories", None)]
    try:
        # A previous-version budget has existing accounts and preferences.
        owner = create_user("catalogue_upgrade_example", password="Pine-River-194!")
        client.force_login(owner)
        UserPreferences.objects.create(user=owner, theme="dark")
        account = create_account(
            owner,
            name="Кошелёк",
            account_type="cash",
            icon_id="finance-wallet",
            color_id="01",
            opening_amount="123,45",
            opening_date=date(2020, 1, 1),
            creation_key=new_creation_key(),
            revision=owner.budget.revision,
        )
        # Removing the catalogues also removes the new income source FK.
        old_apps = executor.migrate(empty).apps
        assert tables.isdisjoint(connection.introspection.table_names())
        AccountMovement = old_apps.get_model("accounts", "AccountMovement")
        budget_before = Budget.objects.values().get(owner=owner)
        account_before = Account.objects.values().get(pk=account.pk)
        movement_before = AccountMovement.objects.values().get(account_id=account.pk)
        assert movement_before["amount"] == Decimal("123.45")
        password_before = owner.password
        session_before = client.session.session_key

        for target in (initial, empty, initial):
            apps = MigrationExecutor(connection).migrate(target).apps
            actual_tables = connection.introspection.table_names()
            if target == initial:
                assert tables.issubset(actual_tables)
                for model in ("ExpenseCategory", "IncomeSource"):
                    assert not apps.get_model("categories", model).objects.exists()
            else:
                assert tables.isdisjoint(actual_tables)
            owner.refresh_from_db()
            assert owner.password == password_before
            assert client.session.session_key == session_before
            assert client.session[SESSION_KEY] == str(owner.pk)
            assert UserPreferences.objects.get(user=owner).theme == "dark"
            assert Budget.objects.values().get(owner=owner) == budget_before
            assert Account.objects.values().get(pk=account.pk) == account_before
            assert AccountMovement.objects.values().get(account_id=account.pk) == movement_before
    finally:
        MigrationExecutor(connection).migrate(latest)
