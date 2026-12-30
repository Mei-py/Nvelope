# Working on Nvelope

Write project documentation in English. After each interview round, update the affected documents with accepted decisions. Keep proposals and open questions clearly labeled. Record significant trade-offs in [Decisions](docs/DECISIONS.md).

Follow the [engineering requirements and coding conventions](docs/ENGINEERING.md) and the [development plan](docs/DEVELOPMENT_PLAN.md). Review each working feature block with the owner before starting the next one.

## Where to look

Start with the current stage in the development plan. Read the relevant sections for the task.

- Scope and timing. Check [requirements](docs/PRD.md), [user stories](docs/USER_STORIES.md) and the [release boundaries](docs/ROADMAP.md#personal-mvp-scope-review).
- Data and access. Follow [architecture](docs/ARCHITECTURE.md), [schema](docs/DATABASE.md) and [security](docs/SECURITY.md). For accounts and categories, start with the [block 4 design](docs/BLOCK_4_DESIGN.md).
- Screens. Find current references in [interface requirements](docs/UI_UX.md). Check the release before using a preview.
- Verification. Select scenarios from [Testing](docs/TESTING.md). Check [Decisions](docs/DECISIONS.md) for rationale or changes to earlier choices.

## Shared interface rules

Apply these rules to every new or changed screen, form and dialog. Use [Home](templates/transactions/home.html) as the visual reference. Follow the [shared controls](docs/UI_UX.md#shared-controls-d237) and [dialog layout](docs/UI_UX.md#modal-dialogs) even when an older mockup differs.

- Use the CSS variables in [theme.css](static/shared/theme.css). Reuse [shell.css](static/shared/shell.css), [controls.css](static/shared/controls.css) and [dialogs.css](static/shared/dialogs.css). Keep shared dimensions, colors and responsive rules in these files. Avoid page-specific copies and overrides.
- Use `.card` for standard panels and `.card-surface` when a table or custom layout needs the same surface, border, radius and shadow. Place the title and its action in `.card-heading`. Inherit the Home heading style and keep headings on the same surface as the content. Use `.list-heading` for column labels. Reserve the summary gradient for the mascot area.
- Reuse `.modal-header`, `.modal-body` and `.modal-footer` for dialogs. Keep the shared title typography, close control and field states. Compare new and existing layouts at the same width, including long labels, empty lists and selected values.
- Before drafting mockups, check existing screens and templates for the same workflow. Reuse or extend the closest match. Show only new or changed states unless the owner requests a full comparison.
- Compare related create and edit forms side by side. Keep common fields, appearance controls, previews and actions in consistent positions. On phones use the shared `.live-preview` for account and catalogue forms. Verify each icon and color change without scrolling back, including when a single choice has been made.
- Use the shared `.appearance-editor` and `.editor-columns` layout for account, expense category and income source dialogs. On desktop keep the 930 px width cap, equal columns and `.editor-preview` at the bottom of `.editor-fields`. Align the name with the icon picker in `.editor-design`. Use [catalogue_fields.html](templates/categories/catalogue_fields.html) for categories and sources in both Settings and transaction entry.
- Use `--field-gap` (6 px) between labels, fields and hints, `--form-gap` (12 px) between fields or groups, `--action-gap` (8 px) between actions and `--card-gap` (8 px) inside cards.
- Use `--section-row-gap` (32 px, 18 px at widths up to 860 px) and `--section-column-gap` (20 px) between panels. Inherit `--card-padding`, `--dialog-padding` and `--dialog-bar-padding` at each breakpoint.
- Use `--control-height` (44 px minimum), `--control-radius` (12 px for fields) and `--button-radius` (30 px for action buttons). Dialog footer buttons start at `--action-width` (132 px) on desktop. Allow longer labels to expand and action groups to wrap on phones.
- Use `.btn` for primary actions. Add `.btn-secondary` for mint secondary actions, `.btn-danger` for outlined deletion and `.btn-delete` for final deletion confirmation. Use native `disabled` and preserve shared hover, focus and disabled styles.
- In edit dialogs, group archive and delete on the left of the footer. Group cancel and save on the right, in that order. Keep any deletion restriction visible next to the action.
- Verify both themes at desktop and phone widths with [Playwright](docs/TESTING.md#review-after-020). Compare computed card, heading, spacing and button styles with Home and the shared forms. Check keyboard focus, horizontal overflow and access to all actions in short windows. Keep mobile adaptations scoped to their breakpoints and compare desktop captures before and after the change.
- When changing shared static assets, update their version in every consuming template so a cached stylesheet cannot override a new layout.

## Git workflow

Before pushing, run the [full Linux checks](docs/ENGINEERING.md#local-checks) on the final code and wait for success. Run focused tests during development. For browser geometry assertions, wait for the relevant layout and fonts before measuring. Do not mask failures with sleeps or retries.

Use one branch and one pull request per feature block. Branch from `main` and keep fixes for the block on the same branch. Review the GitHub Actions results with the owner. Merge into `main` only after the owner reviews and approves the block.

After each pull request merges into `main`, clean up its source branch as part of the merge workflow.

1. Fetch from `origin`, switch to `main` and fast-forward it to `origin/main`.
2. Verify that `main` contains the merge result and that each existing copy of the source branch still points to the PR's final head commit. For squash merges, use the merged PR on GitHub to identify both commits.
3. Delete the verified source branch locally and on GitHub, then prune stale remote-tracking references. Never delete `main`. If a branch has new work, is in use in another worktree or cannot be verified, keep it and report why.

## Project agents

Use the [project roles](.codex/agents/) for substantive, separable work. Keep small tasks local. The main agent coordinates scope, checks results, resolves conflicts and reports to the owner. Respect explicit instructions about delegation.

- Ask `architect` to assess changes spanning modules or data boundaries.
- Assign implementation to `backend` or `frontend` and test work to `qa`. Give each writer a disjoint set of files.
- Request an independent `finance` review for financial rule changes and a `security` review for ownership, authentication or deployment changes.
- Use `designer` to compare implemented screens with approved mockups and `reviewer` for independent review of a completed block.
- Review roles report findings without editing files. They share the parent session's permissions. Avoid duplicate reviews and share only relevant context.

## Before changing financial behavior

- Read the [glossary](docs/GLOSSARY.md) and [business rules](docs/BUSINESS_LOGIC.md). Keep the formulas there and link to them from other documents.
- Distinguish planned amounts, actual cash movements and envelope allocations. Check the grocery example in [Testing](docs/TESTING.md) when changing any of them.
- Use fictional examples in repository files. The owner's previous budget is reference material. The first budget starts empty.

## Reporting changes

After each feature block, give the owner a short teaching summary in plain Russian. Explain what changed and why, the tools used, and the purpose of new or changed files. Walk through one concrete example and suggest what the owner can inspect in VS Code, the browser or pgAdmin.

Keep [requirements](docs/PRD.md) and [user stories](docs/USER_STORIES.md) aligned. Run the [quality checks](docs/ENGINEERING.md#local-checks) on Python changes and relevant tests when available. Mark features as implemented only after verifying them. Report the checks run and any gaps. Record setup and test commands when they become available.
