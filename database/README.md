## Purpose

This directory contains the files related to data storages of TournamentHall: SQLAlchemy ORM models, repository classes for PostgreSQL, seed data, and a repository class for Garage object storage.

We use PostgreSQL as the main relational database to store application data: user accounts, credentials, roles (Lords, Knights, CommonFolk), houses, tournaments, entries, and store items. PostgreSQL gives us reliable transactions, foreign keys, and data constraints.

On top of PostgreSQL, we use SQLAlchemy ORM and repository classes (`database/models.py` and `database/repositories/`). This lets the backend team work with regular Python objects instead of writing raw SQL queries.

---

## Requirements

Before using the database classes, make sure the following setup is complete:

1. Python dependencies are installed from the repository root (`SQLAlchemy`, `psycopg2-binary`, `alembic`, `python-dotenv`):

```bash
pip install -r requirements.txt
```

2. A `.env` file exists in the repository root with database connection settings:

```env
DB_USER=postgresql
DB_PASS=postgresql
DB_HOST=192.168.56.253
DB_PORT=5432
DB_NAME=tournament_db
```

3. Database schema migrations are applied using Alembic:

```bash
alembic upgrade head
```

4. Load initial demo data (houses, lords, knights, tournaments, items, and photos):

```bash
python -m database.seed
```

---

## Usage

To complete a operation, we're using SQLAlchemy `Session` (imported from `database.models`) passed into the repository classes in `database/repositories/`:
- `UserRepository`
- `KnightRepository`
- `LordRepository`
- `CommonFolkRepository`
- `HouseRepository`
- `TournamentRepository`
- `ItemRepository`

Repositories call `session.flush()` on writes, so remember to call `session.commit()` to save changes.

### Reading data (pull)

```python
from database.models import Session
from database.repositories.house_repository import HouseRepository
from database.repositories.user_repository import UserRepository

with Session() as session:
    houses = HouseRepository(session).get_all()
    for house in houses:
        print(house.id, house.name)

    user = UserRepository(session).get_by_login("lord_eddard")
    if user:
        profile = UserRepository(session).get_profile(user)
        print(profile.full_name)
```

### Writing data (push)

```python
from datetime import date
from database.models import Session
from database.repositories.tournament_repository import TournamentRepository

with Session() as session:
    repo = TournamentRepository(session)
    tournament = repo.create(
        lord_id=1,
        name="Grand Tourney",
        held_on=date(2026, 6, 15),
        discipline="joust",
        description="Annual jousting tournament",
    )
    session.commit()
    print("Created tournament ID:", tournament.id)
```

---

## Object Storage

### Purpose

We use Garage (a lightweight S3-compatible object storage) to store user profile images separately from PostgreSQL. Keeping binary files out of the database keeps PostgreSQL small and fast, while `database/models.py` stores only the image url (`photo_url`).

The `ImageRepository` class (`database/repositories/image_repository.py`) provides an access to the storage so the app can upload and fetch images with simple method calls.

### Requirements

1. Python dependencies are installed (`minio`, `python-dotenv` - included in `requirements.txt`).
2. A `.env.garage` file exists in the repository root (copied automatically by Ansible, or created manually from `.env.garage.example`):

```env
GARAGE_DEFAULT_ACCESS_KEY="your_access_key"
GARAGE_DEFAULT_SECRET_KEY="your_secret_key"
GARAGE_DEFAULT_BUCKET=photo-bucket
```

### Usage

`ImageRepository` provides two methods:
- `putImageByURL(byte_image, content_type, object_key)` - uploads image bytes and returns `(object_name, error)`.
- `getImageByURL(object_key)` - downloads an image and returns `(byte_image, content_type)` on success, or `(None, error_message)` if not found.

#### Uploading an image

```python
from database.repositories.image_repository import ImageRepository

image_repo = ImageRepository()

with open("avatar.jpg", "rb") as f:
    image_bytes = f.read()

object_name, error = image_repo.putImageByURL(
    byte_image=image_bytes,
    content_type="image/jpeg",
    object_key="knights/jaime.jpg",
)

if error:
    print("Upload failed:", error)
else:
    print("Uploaded as:", object_name)
```

#### Retrieving an image

```python
from database.repositories.image_repository import ImageRepository

image_repo = ImageRepository()

image_bytes, content_type = image_repo.getImageByURL("knights/jaime.jpg")

if image_bytes is None:
    print("Error:", content_type)
else:
    print("Loaded bytes:", len(image_bytes), "Type:", content_type)
```

