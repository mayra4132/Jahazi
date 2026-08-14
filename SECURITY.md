# Security Policy

## Reporting

Do not open a public issue for a suspected vulnerability or exposed credential. Notify the Project Manager and the relevant technical owner through the private project channel and include reproduction steps, affected environment, and observed impact.

## Secret Handling

- Store local secrets only in ignored `.env` files.
- Store CI/CD secrets in GitHub Actions secret management.
- Keep staging and production credentials separate.
- Maintain recovery access for two authorized members per essential service.
- Rotate any secret immediately if it may have been exposed.

## Data Handling

- Do not commit database backups, production exports, private user data, or bulk scraped datasets.
- Use test or approved prototype data in local environments.
- Avoid logging passwords, tokens, full authorization headers, or sensitive user fields.

## Supported Versions

Security fixes target the current `main` branch and the latest tagged release.

