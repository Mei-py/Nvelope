from decimal import Decimal

import django.core.validators
import django.db.models.deletion
import django.db.models.functions.text
import django.db.models.lookups
from django.db import migrations, models

import accounts.validators


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('budgets', '0002_backfill_budgets'),
    ]

    operations = [
        migrations.CreateModel(
            name='Account',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('name', models.CharField(max_length=100)),
                ('account_type', models.CharField(choices=[('debit', 'Дебетовая карта'), ('cash', 'Наличные'), ('savings', 'Накопительный счёт'), ('other', 'Другой')], max_length=32)),
                ('bank_name', models.CharField(blank=True, default='', max_length=150)),
                ('comment', models.TextField(blank=True, default='', max_length=1000, validators=[django.core.validators.MaxLengthValidator(1000)])),
                ('icon_id', models.CharField(max_length=64, validators=[accounts.validators.validate_icon])),
                ('color_id', models.CharField(max_length=2, validators=[accounts.validators.validate_color])),
                ('include_in_total', models.BooleanField()),
                ('include_in_budget', models.BooleanField()),
                ('is_default', models.BooleanField()),
                ('current_balance', models.DecimalField(decimal_places=2, max_digits=12)),
                ('creation_key', models.UUIDField()),
                ('creation_digest', models.CharField(max_length=64, validators=[django.core.validators.RegexValidator('^[0-9a-f]{64}$')])),
                ('archived_at', models.DateTimeField(blank=True, null=True)),
                ('budget', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='accounts', to='budgets.budget')),
            ],
        ),
        migrations.CreateModel(
            name='AccountMovement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('movement_type', models.CharField(choices=[('opening', 'Начальный остаток')], max_length=32)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(0)])),
                ('effective_date', models.DateField()),
                ('account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='movements', to='accounts.account')),
            ],
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('account_type__in', ['debit', 'cash', 'savings', 'other'])), name='account_valid_type'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('archived_at__isnull', True), ('is_default', False), _connector='OR'), name='account_archived_not_default'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.UniqueConstraint(condition=models.Q(('archived_at__isnull', True), ('is_default', True)), fields=('budget',), name='account_one_active_default'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.UniqueConstraint(fields=('budget', 'creation_key'), name='account_unique_creation_key'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.UniqueConstraint(models.F('budget'), django.db.models.functions.text.Lower('name'), condition=models.Q(('archived_at__isnull', True)), name='account_unique_active_name'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('name__regex', r'^[^\s\u001c-\u001f\u0085\u00a0\u2007\u202f]+( [^\s\u001c-\u001f\u0085\u00a0\u2007\u202f]+)*$')), name='account_canonical_name'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=django.db.models.lookups.LessThanOrEqual(django.db.models.functions.text.Length('comment'), 1000), name='account_comment_limit'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('icon_id__regex', '^[a-z0-9-]+$')), name='account_icon_format'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('color_id__regex', '^[0-9]{2}$')), name='account_color_format'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('creation_digest__regex', '^[0-9a-f]{64}$')), name='account_digest_format'),
        ),
        migrations.AddConstraint(
            model_name='account',
            constraint=models.CheckConstraint(condition=models.Q(('current_balance__lte', Decimal('9999999999.99'))), name='account_finite_balance'),
        ),
        migrations.AddConstraint(
            model_name='accountmovement',
            constraint=models.CheckConstraint(condition=models.Q(('movement_type__in', ['opening'])), name='movement_valid_type'),
        ),
        migrations.AddConstraint(
            model_name='accountmovement',
            constraint=models.CheckConstraint(condition=models.Q(('amount__gte', 0), ('amount__lte', Decimal('9999999999.99'))), name='movement_valid_amount'),
        ),
        migrations.AddConstraint(
            model_name='accountmovement',
            constraint=models.UniqueConstraint(condition=models.Q(('movement_type', 'opening')), fields=('account',), name='movement_one_opening'),
        ),
    ]
