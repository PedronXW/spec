"""CLI: reset greenfield do schema (dev only)."""

from app.db.reset import reset_database

if __name__ == "__main__":
    reset_database()
    print("schema reset")
