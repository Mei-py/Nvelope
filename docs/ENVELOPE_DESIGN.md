# Envelope storage · 0.3.0, stage 1.3

**Verified locally and accepted (D370–D371).** Stage 1.3 implements the [models](../envelopes/models.py), [storage services](../envelopes/services.py) and [initial migration](../envelopes/migrations/0001_initial.py). The [stage 1.4 overview](../envelopes/selectors.py) reads current settings. The [stage 1.5 forms](../envelopes/forms.py) submit drafts, type previews and favorite changes through the same services. The editor needs no additional tables.

## Relationships

```mermaid
erDiagram
    Budget ||--o{ Envelope : owns
    Envelope ||--|{ EnvelopeVersion : records
    Budget {
        bigint id PK
        bigint owner_id FK
        bigint revision
    }
    Envelope {
        bigint id PK
        bigint budget_id FK
        varchar name
        varchar envelope_type
        numeric target_amount
        date deadline
        smallint favorite_slot
        timestamptz archived_at
    }
    EnvelopeVersion {
        bigint id PK
        bigint envelope_id FK
        bigint budget_revision
        date effective_date
        timestamptz created_at
        varchar name
        varchar envelope_type
        numeric target_amount
        date deadline
    }
```

Reuse [Budget](../budgets/models.py). Each envelope belongs to one budget. Each version inherits ownership through its envelope. Use Django `PROTECT` and PostgreSQL foreign keys on both links. Scope all reads, previews and writes to the authenticated active owner's budget. Never accept an owner or budget from the form.

Keep one current row for fast card reads and database checks on active names and favorites. This duplicates four values in history. A single transaction must keep them equal to the latest version. Each envelope starts at zero. Block 3 will design the assignment ledger. Block 1 stores no account link, balance, spending total or progress percentage.

## Current settings

The Django model `Envelope` uses [TimestampedModel](../shared/models.py). Table `envelopes_envelope` has required columns unless marked nullable.

| Column | PostgreSQL type | Rule |
| --- | --- | --- |
| `id`, `budget_id` | `bigint` | Generated primary key and protected reference to `budgets_budget` respectively |
| `name` | `varchar(100)` | Single line, canonical spacing, nonempty |
| `envelope_type` | `varchar(32)` | Five stable codes in Django `TextChoices` and a database check |
| `icon_id`, `color_id` | `varchar(64)`, `varchar(2)` | Reuse [style identifiers](DATABASE.md#style-identifiers) and [catalogue validation](../shared/validators.py). Preserve leading zeros |
| `description` | `text` | Default empty string, up to 1,000 characters, checked in Django and PostgreSQL |
| `target_amount` | `numeric(12,2)`, nullable | RUB, exact to the kopeck (D258) |
| `deadline` | `date`, nullable | Calendar date in the budget's time zone |
| `favorite_slot` | `smallint`, nullable | First free slot from 1 to 6, or the selected empty Home slot (D454). NULL means unstarred |
| `archived_at` | `timestamptz`, nullable | NULL means active. Archived rows must have a NULL slot |
| `created_at`, `updated_at` | `timestamptz` | Creation and latest settings change |

The text limits follow D259. Reuse [name normalization](../shared/names.py) and its canonical format check. A unique index on `(budget_id, lower(name)) WHERE archived_at IS NULL` covers all five types together. Reusing an archived name is allowed. Check for conflicts again on restoration.

### Type and goal checks

| Stored code | Group | Target | Deadline |
| --- | --- | --- | --- |
| `required` | Обязательные | NULL | NULL |
| `everyday` | Повседневные | NULL | NULL |
| `discretionary` | Свободные | NULL | NULL |
| `savings` | Накопительные | Required | Optional |
| `reserve` | Резервные | Optional | NULL |

Both tables enforce the same checks. Any supplied target must be between 0.01 and 9,999,999,999.99 RUB inclusive. Savings explicitly require `IS NOT NULL`. The [money parser](../shared/money.py) rejects fractional kopecks before storage. Deadlines may pass. Ordinary reserves have no deadline in 0.3.0. The [savings rules](BUSINESS_LOGIC.md#savings-and-reserves) cover later goal management.

### Favorites

Use a partial unique index on `(budget_id, favorite_slot) WHERE favorite_slot IS NOT NULL` plus the range and archive checks. This enforces the six-star limit even for concurrent writes. The slot is internal. Derive favorite status from its presence. A star request specifies the desired state. Removing the star frees its slot. A seventh selection preserves all six and shows the [corner warning](UI_UX.md#envelope-confirmations-and-errors-030-stage-12) (D368). Archiving clears the slot. Restoration leaves it empty.

## Version history

`EnvelopeVersion` maps to `envelopes_envelopeversion`. Each row has a generated `bigint` primary key, protected `envelope_id`, positive `bigint budget_revision`, `date effective_date` and `timestamptz created_at`. Capture one aware instant under the lock. Derive its financial date with `Budget.local_date(at)`. A unique index on `(envelope_id, budget_revision)` orders saves even on the same day. Revisions may have gaps.

Append the first version on creation. Append one more when any of `name`, `envelope_type`, `target_amount` or `deadline` changes. Store all four values together using the current table's types and checks. Editing just appearance, description, star or archive status leaves history untouched. Keep previous versions immutable while the envelope exists.

**Backdated purchases accepted (D408).** Follow the [classification rule](BUSINESS_LOGIC.md#backdated-purchase-classification). A newly recorded purchase uses the current type of the selected envelope. Existing purchases retain their recorded classification and display the current name (D90, D93).

Multiple changes on the purchase date need no special handling. If Health changed twice on June 5 and is a Reserve when the purchase is entered on June 10, all June 5 purchase times give the same Reserve classification for that new entry. The [entry form](../transactions/forms.py) keeps its date and time behavior (D281).

**Storage design (D411).** Under the budget lock, bind the [expense line](DATABASE.md#purchase-relationships) to the current version of the chosen envelope. The expense and its linked top-up share that reference. Recheck stale drafts. The selected version can postdate the purchase. Preserve the creation dates of the envelope and goal. Do not look up a version by the purchase timestamp.

**Correction proposal.** Preserve the saved classification through changes to amount, date, time, paying account or comment while the envelope stays the same. If the owner selects another envelope, capture its current version when saving the change. Preserve the special treatment of older classification-only purchases.

## Save protocol

1. Validate the draft. A type-change preview is read-only. Bind confirmation to the owner, budget, envelope, proposed values, financial date and revision.
2. Follow the [shared budget write protocol](../budgets/transactions.py) (D267, D271). In one durable transaction, lock the owner's budget first, then affected envelopes by ascending ID. Recheck ownership, revision, confirmation and applicable business rules under the lock.
3. Save changed settings and append any required snapshot with the new revision. Advance `Budget.revision` once per successful change. Reject stale submissions and preserve the draft. Reads, cancellations, failed writes and unchanged saves leave the revision intact.
4. Block 2 adds archive and deletion. Keep versions on archive. Only confirmed deletion of an eligible unused envelope can remove its technical snapshots, then its current row, in one transaction. Protect financial and plan references.

Use `create_envelope`, `edit_envelope` and `set_favorite` for application writes. Pass the entire desired `EnvelopeDraft` for creation or editing, including favorite status. Clear inapplicable goal fields before requesting a type change with `preview_type_change`. The owner must confirm the same validated draft on the same financial day.

The service owns the cross-table invariant. Ordinary model saves cannot overwrite stored rows. The default querysets reject updates and deletes. Direct inserts, bulk imports, the base manager and raw SQL can bypass the service. They cannot ensure a matching version or advance the budget revision automatically. Keep those paths out of application writes.

## Example

Assume a later funded budget. “Здоровье” already holds 4,000 RUB. The example uses one envelope ID throughout.

| Action | Budget revision | Current type | Target | Slot | Versions retained |
| --- | --- | --- | --- | --- | --- |
| Before conversion | 42 | Everyday | — | — | 1, created at revision 38 |
| Confirm savings goal | 43 | Savings | 20,000 RUB | — | 2, at 38 and 43 |
| Add a star | 44 | Savings | 20,000 RUB | 2 | 2, at 38 and 43 |

Slot 1 was occupied. Existing funds give 20% progress. Neither action posts a movement. Switching back to everyday spending clears the current target and deadline and adds a third version. The goal survives in version two.

## Migration and rollback

The [initial migration](../envelopes/migrations/0001_initial.py) depends only on [budgets.0002_backfill_budgets](../budgets/migrations/0002_backfill_budgets.py). It creates two empty tables with their indexes and checks. It leaves 0.2.0 migrations, financial records, IDs and revisions untouched. The last operation follows the [reconciliation migration](../transactions/migrations/0003_reconciliation.py). On reversal it locks both tables before checking them and raises `IrreversibleError` if either contains rows. Once data exists, use a forward fix or a verified compatible backup.

## Verification plan

- Migrate a fresh database and a populated 0.2.0 fixture. Compare budgets, revisions, account balances, cash movements and transaction IDs and amounts before and after. Expect zero envelopes and versions. Reverse empty tables and reapply. Verify reversal with data fails without loss.
- Check every type against absent, zero, negative, minimum, maximum and excessive targets and dates. Test canonical Cyrillic names, archived reuse, restoration conflicts, catalogue IDs and text limits.
- Isolate two owners with matching names. Deny cross-budget reads and writes. Race two requests for the last favorite slot and duplicate active names. Check database constraints independently of forms.
- Verify creation, rename, same-day type changes, goal edits, a return to the original type and a change near local midnight. Compare the current row with the newest snapshot after each save. Test a stale confirmation, retry, cancellation and rollback after a simulated snapshot failure.
- Check that visual edits and stars advance the budget revision without adding snapshots. Repeat the funded example after the ledger ships.
