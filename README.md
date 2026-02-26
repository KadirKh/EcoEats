# EcoEats

EcoEats is a Django web platform for redistributing surplus food from donors (enterprises) to receivers (communities/nonprofits), with an admin panel and chat.

GitHub repo: https://github.com/KadirKh/EcoEats

## Tech stack

- Python + Django
- SQLite (default, `db.sqlite3`)
- Bootstrap 5 (CDN)

## Prerequisites

- Python 3.11+ (this workspace was tested with Python 3.13)
- `pip`

## Project layout (important)

This repo contains multiple nested copies of the project folder. Use the **top-level** project root (the folder that contains this `README.md` and the top-level `manage.py`).

## Setup

From the project root:

```powershell
# (Optional but recommended) create + activate a virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
```

## Database & migrations

```powershell
# create/update the SQLite schema
python manage.py migrate

# (optional) create an admin login
python manage.py createsuperuser
```

## Run the server

```powershell
python manage.py runserver
```

Open:

- http://127.0.0.1:8000/ (site)
- http://127.0.0.1:8000/admin/ (Django admin)

## Static & media

- Static files live in `static/` and are served automatically in development.
- Uploaded files are stored under `media/` (served in development when `DEBUG=True`).

## Theme toggle

A dark/contrast theme toggle is available in the navbar and persists your choice in `localStorage`.

## Common commands

```powershell
# run a quick config sanity check
python manage.py check

# create migrations (when you change models)
python manage.py makemigrations

# apply migrations
python manage.py migrate
```

## Notes

- Default database is SQLite (`db.sqlite3`) for local development.
- If you plan to deploy, run `python manage.py check --deploy` and address the security warnings (SECRET_KEY, DEBUG, HTTPS cookie flags, etc.).
