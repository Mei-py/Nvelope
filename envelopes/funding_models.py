"""Envelope allocations and purchases. Cash is posted in accounts."""

from django.db import models
from django.db.models import Q


class FundingKind(models.TextChoices):
    PURCHASE = "expense", "Расход"
    TOP_UP = "allocation", "Из свободных средств"
    REALLOCATION = "reallocation", "Перераспределение"
    OPENING_SAVINGS = "opening_savings", "Начальные накопления"
    RECEIPT_RELEASE = "receipt_release", "Уменьшение дохода"
    RECEIPT_REFILL = "receipt_refill", "Восстановление после уменьшения дохода"
    TRANSFER = "transfer", "Перевод"
    TRANSFER_FEE = "transfer_fee", "Комиссия за перевод"
    ADJUSTMENT = "adjustment", "Сверка баланса"


def _source(*kinds: FundingKind, required: str | None = None) -> Q:
    """Each permitted source shape has at most one non-null reference."""
    references = ("line", "movement", "receipt_uuid", "release_event")
    return Q(kind__in=kinds, **{f"{key}__isnull": key != required for key in references})


class FundingEvent(models.Model):
    Kind = FundingKind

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
    movement = models.ForeignKey(
        "accounts.AccountMovement",
        on_delete=models.PROTECT,
        related_name="funding_events",
        null=True,
        blank=True,
    )
    # Keep a release independent of the receipt's deletion and revision expiry.
    receipt_uuid = models.UUIDField(null=True, blank=True, db_index=True)
    release_event = models.ForeignKey(
        "self", on_delete=models.PROTECT, related_name="refills", null=True, blank=True
    )
    comment = models.CharField(max_length=1000, blank=True, default="")
    kind = models.CharField(max_length=16, choices=Kind.choices)
    budget_revision = models.PositiveBigIntegerField()
    effective_date = models.DateField()
    effective_time = models.TimeField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=_source(FundingKind.PURCHASE, FundingKind.TOP_UP, required="line")
                | _source(FundingKind.TOP_UP, FundingKind.REALLOCATION, FundingKind.OPENING_SAVINGS)
                | _source(FundingKind.RECEIPT_RELEASE, required="receipt_uuid")
                | _source(FundingKind.RECEIPT_REFILL, required="release_event")
                | _source(
                    FundingKind.TRANSFER,
                    FundingKind.TRANSFER_FEE,
                    FundingKind.ADJUSTMENT,
                    required="movement",
                ),
                name="funding_valid_source",
            ),
            models.CheckConstraint(
                condition=Q(budget_revision__gt=0), name="funding_positive_revision"
            ),
            models.CheckConstraint(
                condition=Q(kind=FundingKind.REALLOCATION) | Q(comment=""),
                name="funding_reallocation_comment",
            ),
            models.UniqueConstraint(fields=["line", "kind"], name="funding_line_kind"),
            models.UniqueConstraint(fields=["movement", "kind"], name="funding_movement_kind"),
            models.UniqueConstraint(
                fields=["release_event", "budget_revision"], name="funding_one_refill_per_revision"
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
