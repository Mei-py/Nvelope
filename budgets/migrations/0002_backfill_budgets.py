from django.conf import settings
from django.db import migrations


def backfill_budgets(apps, schema_editor):
    alias = schema_editor.connection.alias
    users = apps.get_model(settings.AUTH_USER_MODEL).objects.using(alias)
    budgets = apps.get_model("budgets", "Budget").objects.using(alias)
    missing = users.exclude(pk__in=budgets.values("owner_id"))
    for owner_id in missing.values_list("pk", flat=True).iterator():
        budgets.create(owner_id=owner_id)
    if missing.exists():
        raise RuntimeError("Personal budget coverage is incomplete.")


class Migration(migrations.Migration):
    dependencies = [("budgets", "0001_initial")]

    operations = [
        migrations.RunPython(backfill_budgets, reverse_code=migrations.RunPython.noop),
    ]
