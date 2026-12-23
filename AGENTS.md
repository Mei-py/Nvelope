# Working on Nvelope

Write project documentation in English. After each interview round, update the affected documents with accepted decisions. Keep proposals and open questions clearly labeled. Record significant trade-offs in [Decisions](docs/DECISIONS.md).

Follow the [engineering requirements and coding conventions](docs/ENGINEERING.md) and the [development plan](docs/DEVELOPMENT_PLAN.md). Review each working feature block with the owner before starting the next one.

## Where to look

Start with the current stage in the development plan. Read the relevant sections for the task.

- Scope and timing. Check [requirements](docs/PRD.md), [user stories](docs/USER_STORIES.md) and the [release boundaries](docs/ROADMAP.md#personal-mvp-scope-review).
- Data and access. Follow [architecture](docs/ARCHITECTURE.md), [schema](docs/DATABASE.md) and [security](docs/SECURITY.md). For accounts and categories, start with the [block 4 design](docs/BLOCK_4_DESIGN.md).
- Screens. Find current references in [interface requirements](docs/UI_UX.md). Check the release before using a preview.
- Verification. Select scenarios from [Testing](docs/TESTING.md). Check [Decisions](docs/DECISIONS.md) for rationale or changes to earlier choices.

## Git workflow

Use one branch and one pull request per feature block. Branch from `main` and keep fixes for the block on the same branch. Review the GitHub Actions results with the owner. Merge into `main` only after the owner reviews and approves the block.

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
