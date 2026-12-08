"""
Production WSGI Entrypoint for Gunicorn / Render / Railway
Initializes database schema and seeds demo accounts if empty.
"""

from app import create_app
from database.seed import seed_database

app = create_app()

with app.app_context():
    try:
        seed_database()
    except Exception as e:
        print(f"[!] Seed check skipped/warning: {e}")
