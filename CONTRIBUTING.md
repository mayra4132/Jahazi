# Contributing To JAHAZI

## Before Starting

1. Confirm the work has a Phase Task ID or GitHub issue.
2. Verify every upstream dependency has an accepted deliverable.
3. Pull the latest `main`.
4. Create a focused branch named `<type>/<task-id>-<short-description>`.

Examples:

- `feat/p1-w2-04-auth-endpoints`
- `fix/defect-014-session-expiry`
- `docs/p0-w1-05-demo-journey`

Direct work on `main` is prohibited.

## Development

- Keep commits small and related to one task.
- Preserve the architecture and ownership boundaries in `AGENTS.md`.
- Add migrations for schema changes.
- Add tests for changed behavior.
- Do not commit secrets, generated builds, database dumps, or bulk datasets.
- Update documentation and API examples when contracts or setup steps change.

## Pull Requests

Every pull request must include:

- Task ID and linked issue.
- Problem addressed and implementation summary.
- Tests run and results.
- Screenshots or recordings for visible UI work.
- Endpoint examples for API work.
- Migration, environment-variable, and data implications.
- Known limitations and a safe rollback method.

At least one human reviewer must approve the change. The closest technical owner must review frontend, backend, AI, data, and infrastructure changes.

## Definition Of Done

Work is Done only after checks pass, review is approved, the change is merged through a pull request, staging verification succeeds, QA records the result, and evidence is linked in the project board and phase workbook.

