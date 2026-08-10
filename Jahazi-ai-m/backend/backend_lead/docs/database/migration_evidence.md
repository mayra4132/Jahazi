# Initial Migration Evidence

## Environment

- Database: SQLite local verification; Docker is configured for MySQL 8.4
- ORM: SQLAlchemy
- Migration system: Alembic
- Test database: `C:\tmp\jahazi_migration_check.sqlite`
- Starting condition: empty database

## Initial Upgrade

Command:

```powershell
python -m alembic upgrade head
```

Result:

```text
Running upgrade  -> d23250b760c4, create initial database schema
```

Created tables:

```text
alembic_version
attractions
events
favourites
itineraries
itinerary_days
itinerary_items
source_records
users
vendors
```

## Downgrade

Command:

```powershell
python -m alembic downgrade base
```

Result:

```text
Running downgrade d23250b760c4 -> , create initial database schema
```

## Re-Upgrade

Command:

```powershell
python -m alembic upgrade head
```

Result:

```text
Running upgrade  -> d23250b760c4, create initial database schema
```
