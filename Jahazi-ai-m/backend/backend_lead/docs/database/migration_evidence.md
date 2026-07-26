# Initial Migration Evidence

## Environment

- Database: MySQL
- ORM: SQLAlchemy
- Migration system: Alembic
- Test database: attractions_migration_test
- Starting condition: Empty database

## Initial upgrade

Command:

```powershell
alembic upgrade head