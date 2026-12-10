# Glow Ledger

A Django app for tracking creator campaign payments, due dates, advances, and collected payment history.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000 and sign in with the superuser credentials. Tailwind CSS, Font Awesome, and the page fonts are loaded from their CDNs.

## Main pages

- Overview: active schedule totals, overdue count, collected totals, and upcoming payments.
- Schedules: create and filter outstanding payments; overdue, due-soon, and on-track payments are color-coded.
- History: filter completed payments by company, dates, amount, and sort order.

For production, set a private `SECRET_KEY`, configure `DEBUG=False` and `ALLOWED_HOSTS`, and serve the frontend assets according to your deployment policy.

## Deploying on Railway

The included `Procfile` runs database migrations before starting Gunicorn. If a custom start command is set in Railway, use:

```sh
python manage.py migrate --noinput && gunicorn amount_tracker.wsgi:application --bind 0.0.0.0:$PORT
```

SQLite needs persistent storage on Railway. Mount a volume at `/app/data` and set `DATABASE_PATH` to `/app/data/db.sqlite3`; otherwise the database (including users and payment records) can be lost when the service is redeployed. After the first deployment, create a hosted login with `python manage.py createsuperuser` using the Railway service shell.

## Add to a phone's home screen

Deploy the site over HTTPS so mobile browsers can use the install metadata and icons. On Android, open the site in Chrome and choose **Install app** or **Add to Home screen**. On iPhone, open it in Safari, tap **Share**, then **Add to Home Screen**. The Glow Ledger icon is provided for both platforms.
