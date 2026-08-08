# infrastructure/backups

Database backup and restore procedures and evidence (handbook §4, §13; Task P1-W3-08).

Backups are never committed to Git (`archive/` is ignored except for
`.gitkeep`) - they are working artifacts, uploaded as CI/workflow evidence or
kept in provider-managed storage.

## Taking a backup

```text
./infrastructure/backups/backup.sh            # local, via docker compose
DATABASE_URL=postgresql://... ./infrastructure/backups/backup.sh staging
```

Writes a timestamped custom-format `pg_dump` file to
`infrastructure/backups/archive/`.

## Proving a restore works (do this after every full data load)

```text
./infrastructure/backups/restore_test.sh infrastructure/backups/archive/<file>.dump
```

This script:

1. Creates a new, isolated temporary database (never touches the source).
2. Restores the dump into it with `pg_restore`.
3. Compares per-table row counts between the source and the restored copy.
4. Runs a query against the restored database to prove it is readable.
5. Drops the temporary database on exit.

Save the terminal output (or CI job log) as the restore-test evidence linked
from the task/board.

## Recovery procedure (real incident, not a drill)

1. Identify the most recent good backup in `infrastructure/backups/archive/`
   (local) or the provider's backup store (staging/production).
2. Run `restore_test.sh` first, against a temporary database, to confirm the
   backup is valid before touching anything live.
3. Only after that passes, restore into the real target following the
   provider's documented restore procedure (or, for local,
   `docker compose exec -T db pg_restore --clean --username <user> --dbname
   <db> < <file>.dump`).
4. Re-run `/health` and a smoke test against the restored service.
5. Record what happened, when, and who performed the recovery in
   `DECISIONS.md` or an incident note.

## Recovery access

Two named members must be able to run this procedure independently
(handbook §13) - do not let backup/restore knowledge live with one person.
