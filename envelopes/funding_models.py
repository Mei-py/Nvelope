"""Envelope allocations and purchases. Cash is posted in accounts."""

from django.db import models
from django.db.models import Q


class FundingEvent(models.Model):
    class Kind(models.TextChoices):
        PURCHASE = "expense", "Расход"
        TOP_UP = "allocation", "Из свободных средств"

    budget = models.ForeignKey(
        "budgets.Budget", on_delete=models.PROTECT, related_name="funding_events"
    )
    line = models.ForeignKey(
        "transactions.ExpenseLine",
        on_delete=models.PROTECT,
        related_name="funding_events",
        null=True,
        blank=True,
    )
    kind = models.CharField(max_length=16, choices=Kind.choices)
    budget_revision = models.PositiveBigIntegerField()
    effective_date = models.DateField()
    effective_time = models.TimeField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(kind="allocation") | Q(line__isnull=False),
                name="funding_purchase_needs_line",
            ),
            models.UniqueConstraint(fields=["line", "kind"], name="funding_line_kind"),
            models.CheckConstraint(
                condition=Q(kind__in=["expense", "allocation"], budget_revision__gt=0),
                name="funding_known_kind",
            ),
        ]
        indexes = [models.Index(fields=["budget", "effective_date"], name="funding_effective_date")]

    def __str__(self) -> str:
        return f"Funding event {self.pk}"


class EnvelopeEntry(models.Model):
    event = models.ForeignKey(FundingEvent, on_delete=models.CASCADE, related_name="entries")
    envelope = models.ForeignKey(
        "envelopes.Envelope", on_delete=models.PROTECT, related_name="entries"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["event", "envelope"], name="funding_one_entry_per_envelope"
            ),
            models.CheckConstraint(
                condition=~Q(amount=0) & Q(amount__lte="9999999999.99"),
                name="funding_amount_nonzero",
            ),
        ]

    def __str__(self) -> str:
        return f"Envelope entry {self.pk}"
