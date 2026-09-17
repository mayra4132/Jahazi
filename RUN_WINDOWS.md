# JAHAZI — Run the Complete Project on Windows

This corrected version uses:

- Flutter frontend
- FastAPI backend on `http://127.0.0.1:8000`
- PostgreSQL 16
- PostgreSQL host port **3310**
- PostgreSQL container port `5432`
- Database name: `jahazi`

## 1. Required software

Install these first:

1. Docker Desktop (with Docker Compose)
2. Python 3.12
3. Flutter stable
4. Chrome (for Flutter web) or Android Studio/emulator

Check them in PowerShell:

```powershell
docker --version
docker compose version
py -3.12 --version
flutter --version
flutter doctor
```

## 2. Open the project

```powershell
cd C:\path\to\Jahazi
```

Create the root environment file:

```powershell
Copy-Item .env.example .env
```

The important PostgreSQL settings are already:

```env
POSTGRES_DB=jahazi
POSTGRES_USER=jahazi
POSTGRES_PASSWORD=jahazi_password
POSTGRES_PORT=3310
```

## 3. Recommended: run PostgreSQL + FastAPI with Docker

From the project root:

```powershell
docker compose down
docker compose up --build -d
```

Check status:

```powershell
docker compose ps
```

Both `db` and `api` should become healthy/running.

Read logs if something fails:

```powershell
docker compose logs -f db
docker compose logs -f api
```

The API container automatically runs:

```text
alembic upgrade head
```

before Uvicorn starts.

## 4. Verify backend and database

Open these URLs:

```text
http://127.0.0.1:8000/health
http://127.0.0.1:8000/health/database
http://127.0.0.1:8000/docs
```

Expected `/health/database` response includes:

```json
{
  "status": "healthy",
  "database": "connected"
}
```

Confirm PostgreSQL is exposed on port 3310:

```powershell
docker compose exec db psql -U jahazi -d jahazi -c "SELECT 1;"
docker compose exec db psql -U jahazi -d jahazi -c "\dt"
```

You should see the migrated tables, including `users`, `attractions`, `vendors`, `events`, `itineraries`, and others.

## 5. Prepare the Flutter frontend

The repository contains the JAHAZI Dart source but may not contain generated platform runner files. Run this once:

```powershell
cd apps\jahazi_app
flutter create --platforms=android,web --org tz.co.jahazi .
flutter pub get
```

This generates the standard Android/web runner files. Do not delete the existing `lib` folder.

## 6. Run Flutter Web and connect it to FastAPI

Still inside `apps\jahazi_app`:

```powershell
flutter run -d chrome --web-port 3000 --dart-define=JAHAZI_API_BASE_URL=http://127.0.0.1:8000
```

The browser should open the JAHAZI frontend.

On the home screen press:

```text
Test full connection
```

Expected result:

```text
healthy - database connected
```

It will also show the attraction count currently stored in PostgreSQL.

## 7. Verify a real database write from the frontend

In the Flutter app:

1. Press `Create account`.
2. Enter a name.
3. Enter an email.
4. Use a strong password such as `StrongPass123`.
5. Press `Create account`.

Expected result:

```text
Registered successfully: your@email.com
```

Verify the row directly in PostgreSQL:

```powershell
cd ..\..
docker compose exec db psql -U jahazi -d jahazi -c "SELECT id,email,full_name,is_active FROM users;"
```

If the user appears, the full connection is proven:

```text
Flutter -> FastAPI -> SQLAlchemy -> PostgreSQL
```

Then test `Sign in` using the same credentials.

## 8. Run Flutter on Android emulator

An Android emulator cannot use your Windows `localhost` for the host backend. Use `10.0.2.2`:

```powershell
cd apps\jahazi_app
flutter run --dart-define=JAHAZI_API_BASE_URL=http://10.0.2.2:8000
```

For a physical phone, use the Windows computer's LAN IP instead, for example:

```text
http://192.168.1.50:8000
```

The phone and computer must be on the same network, and Windows Firewall must allow the backend port.

## 9. Alternative: Docker only for PostgreSQL, FastAPI directly on Windows

Start only PostgreSQL:

```powershell
cd C:\path\to\Jahazi
docker compose up -d db
```

Then run FastAPI locally:

```powershell
cd services\api
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m pytest -q
python -m uvicorn app.main:app --reload --port 8000
```

The local backend uses:

```text
postgresql+psycopg://jahazi:jahazi_password@localhost:3310/jahazi
```

## 10. Useful reset commands

Stop the stack without deleting database data:

```powershell
docker compose down
```

Delete the local PostgreSQL data and rebuild from zero:

```powershell
docker compose down -v
docker compose up --build -d
```

Only use `-v` when you intentionally want to erase the local database.

## 11. Final verification checklist

Run:

```powershell
docker compose ps
curl.exe http://127.0.0.1:8000/health
curl.exe http://127.0.0.1:8000/health/database
curl.exe "http://127.0.0.1:8000/api/v1/attractions?page=1&page_size=10"
```

Then verify in Flutter:

- Home page loads.
- `Test full connection` says database connected.
- Registration creates a user.
- Sign-in succeeds.
- `/docs` loads in the browser.
- PostgreSQL is reachable on Windows port 3310.

If all of those pass, frontend, backend, migrations, and PostgreSQL are correctly connected.
