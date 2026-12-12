# TournamentHall
A tournament hall commissioned by the Lord Baelor

## Requirements

- Python 3.11+
- PostgreSQL

## Setup

```bash
python -m venv venv
pip install -r requirements.txt
cp .env.example .env    #then fill the DB settings and secrets
```

`SECRET_KEY` and `JWT_SECRET_KEY` must be long random strings:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

`JWT_COOKIE_SECURE=true` makes the login cookie HTTPS-only. Keep it `false` locally and on any setup without HTTPS, otherwise login won't work.

## Health check

`GET /health` checks the database with `SELECT 1`:

- `200 {"status": "ok", "db": "ok"}` when the database answers;
- `503 {"status": "fail", "db": "fail"}` when it doesn't (connection timeout is 3 s).

Use it for the Consul service check.

## Running tests

```bash
pip install -r requirements-dev.txt
pytest                                   # all tests
pytest --cov --cov-report=term-missing   # with a coverage report
```

Tests don't need PostgreSQL or object storage: database calls and storage are mocked.

- `tests/unit/` covers game rules without Flask or the database: contest scoring, tie re-rolls, rewards, equipment bonuses, tournament and registration validation, validators, photo checks.
- `tests/routes/` covers HTTP behavior with Flask's test client: login redirects, role checks, home page per role, error pages, the request size limit and `/health`.

## Run locally

```bash
alembic upgrade head
python run.py         # http://127.0.0.1:5000
```

## Demo data

```bash
python -m database.seed # from the repo root, after 'alembic upgrade head'
```

All demo accounts use the password "12345678"

Seed lords and knights get avatars from `database/seed_photos/` (uploaded to object storage as `photos/seed/<login>.png`). If object storage is unavailable, the seed prints a warning and finishes without photos. Re-running the seed fills photos for existing seed users and never replaces photos users uploaded themselves.

| Login                         | Role | House | Notes |
|-------------------------------|---|---|---|
| `lord_eddard`, `lady_catelyn` | Lord | House Stark | two lords in one house, Eddard is the head |
| `lord_robb`                   | Lord | House Stark | request pending, Eddard (head) decides |
| `lord_tywin`                  | Lord | House Lannister | head |
| `lord_mace`                   | Lord | House Tyrell | head |
| `lord_doran`                  | Lord | House Martell | head |
| `lord_balon`                  | Lord | House Greyjoy | head |
| `lord_stannis`                | Lord | House Baratheon | head of an unrecognized house, 1 of 3 approvals (from Eddard) |
| `knight_jory`                 | Knight | House Stark | |
| `knight_jaime`                | Knight | House Lannister | |
| `knight_loras`                | Knight | House Tyrell | |
| `knight_oberyn`               | Knight | House Martell | |
| `knight_brienne`              | Knight | — | no house |
| `knight_barristan`            | Knight | — | White Knight, stats visible to everyone |
| `folk_hotpie`, `folk_gendry`  | Common Folk | — | |

The seed also creates four tournaments (one already over) with enrolled knights.

To start from scratch (local development only; deletes all data, asks for confirmation):

```bash
python -m database.clear_data
python -m database.seed
```

Knights start with 50 gold; holding a discipline gives the winner 100 and every other participant 10. Gold is shown in the cabinet and, like stats, in the Book of Knights.

## Houses

Every house has a head. A lord who creates a new house becomes its head, and a lord who joins a house without a head becomes its head too. The head can't leave the house.

A new house stays unrecognized until three heads of other recognized houses approve it in their cabinets ("House recognition"), or until the admin recognizes it while fewer than three houses are recognized. Unrecognized houses can't be chosen at registration or in Edit profile.

A lord who joins a house with a head sends a request; the head approves or declines it in the cabinet. Until then, and without a house, a lord has no lord rights: no tournaments, no decisions on knights, no returns from the Wall, no house stats.

To try it with the demo data: sign in as `lord_tywin`, then as `lord_mace`, and approve House Baratheon. The second approval makes it the third and recognizes the house.

## Admin

The admin role can't be chosen at registration. Create an admin account from the repo root, after `alembic upgrade head`:

```bash
python -m database.create_admin
```

The command asks for a login and a password. The password is entered twice and follows the same rules as at registration. A login that's already taken is refused.

The admin has no profile and doesn't appear in the Books. Their login in the header leads to `/admin` instead of the cabinet. Login and password can be changed on the Edit profile page.

On `/admin` the admin sees houses waiting for recognition and can recognize one alone while fewer than three houses are recognized. After that, new houses are approved by heads of houses (see Houses).

## Project structure

```
app/
  blueprints/     routes (auth, books, knight_key)
  services/       business logic, one transaction per action
  templates/      Jinja templates
  static/         CSS, JS, images
  utils/          validators, spy access
database/
  models.py       SQLAlchemy models
  repositories/   DB queries
migrations/       Alembic migrations
run.py            entry point
```

## DB Migrations
```bash
alembic upgrade head                            # apply all migrations (fresh DB or update)
alembic current                                 # show current revision
alembic revision --autogenerate -m "message"    # create a migration after changing models.py
```

Always review an autogenerated migration before committing: Alembic sees a column rename as drop + add (data loss) and does not detect CHECK constraints or server defaults.

## Dependencies

Pinned in `requirements.txt`. To add or update a package: install it, check the app, regenerate the file, and update `pyproject.toml` if it is a direct dependency.

```bash
pip freeze > requirements.txt                                # Linux / macOS
pip freeze | Set-Content -Encoding ascii requirements.txt    # Windows PowerShell
```

## Infrastructure

VMs, nginx, database and object storage provisioning are moving to the TournamentHall-Infra repository.