# Rural Grievance Management System

Role-based Django app for rural grievance tracking with AI-inspired routing.

## Quick start

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Roles

- citizen: Register via the UI.
- officer: Create in Django admin and add to the `officer` group.
- worker: Create in Django admin and add to the `worker` group.

The app auto-creates the groups on migration.

Worker categories are stored in `WorkerProfile`. Set a category in admin to
route complaints to the right worker; leaving it blank makes the worker a
general fallback.
