"""Create `.env` from `.env.example` with a new secret key. An existing `.env` is kept."""

from pathlib import Path

from django.core.management.utils import get_random_secret_key

folder = Path(__file__).resolve().parent
env_file = folder / ".env"

if env_file.exists():
    print("backend/.env already exists, so it was not changed.")
else:
    example = (folder / ".env.example").read_text(encoding="utf-8")
    filled = example.replace(
        "DJANGO_SECRET_KEY=''", f"DJANGO_SECRET_KEY='{get_random_secret_key()}'"
    )
    env_file.write_text(filled, encoding="utf-8")
    print("Created backend/.env with a new secret key.")
