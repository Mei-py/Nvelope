import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import budgets.validators


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Budget',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('owner', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='budget', to=settings.AUTH_USER_MODEL)),
                ('timezone', models.CharField(default='Europe/Moscow', max_length=64, validators=[budgets.validators.validate_timezone])),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('revision', models.BigIntegerField(default=0)),
            ],
            options={
                'constraints': [models.CheckConstraint(condition=models.Q(('revision__gte', 0)), name='budgets_nonnegative_revision')],
            },
        ),
    ]
