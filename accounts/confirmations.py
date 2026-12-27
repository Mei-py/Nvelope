import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.signing import Signer
from django.utils.crypto import constant_time_compare

from budgets.models import Budget

from .models import Account
from .selectors import AccountTotals


@dataclass(frozen=True)
class AccountPreview:
    before: AccountTotals
    after: AccountTotals
    old_amount: Decimal
    new_amount: Decimal
    old_date: date | None
    new_date: date | None
    token: str

    def verify(self, confirmation: str | None) -> None:
        if not (
            isinstance(confirmation, str)
            and confirmation.isascii()
            and constant_time_compare(self.token, confirmation)
        ):
            raise ValidationError({"confirmation": "Проверьте изменения и подтвердите их заново."})


def build_preview(
    budget: Budget,
    account: Account,
    before: AccountTotals,
    after: AccountTotals,
    old_amount: Decimal,
    today: date,
    *,
    proposal: dict[str, object],
    action: str = "edit",
    old_date: date | None = None,
    new_date: date | None = None,
) -> AccountPreview:
    # Send only the signature. Rebuild the entire message under lock on confirmation.
    message = json.dumps(
        [
            budget.owner_id,
            budget.pk,
            budget.revision,
            account.pk,
            "opening" if new_date else action,
            today,
            proposal,
            old_amount,
            account.current_balance,
            old_date,
            new_date,
            before.total,
            before.budget,
            after.total,
            after.budget,
        ],
        default=str,
        sort_keys=True,
    )
    token = Signer(salt="accounts.preview").signature(message)
    return AccountPreview(
        before, after, old_amount, account.current_balance, old_date, new_date, token
    )
