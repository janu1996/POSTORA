from sqlalchemy import inspect, text
from app import app, db
from models import User, Brand, Post, Media, ContentCalendar, Approval

# Safe additive migration: does not drop tables or existing records.
USER_COLUMNS = {
    "is_verified": "BOOLEAN NOT NULL DEFAULT TRUE",
    "otp_hash": "VARCHAR(255) NULL",
    "otp_expires_at": "DATETIME NULL",
    "otp_attempts": "INTEGER NOT NULL DEFAULT 0",
    "otp_last_sent_at": "DATETIME NULL",
    "reset_token_hash": "VARCHAR(255) NULL",
    "reset_expires_at": "DATETIME NULL",
}

with app.app_context():
    db.create_all()
    inspector = inspect(db.engine)
    existing = {column["name"] for column in inspector.get_columns("users")}
    with db.engine.begin() as connection:
        for column_name, definition in USER_COLUMNS.items():
            if column_name not in existing:
                connection.execute(text(
                    f"ALTER TABLE users ADD COLUMN {column_name} {definition}"
                ))
                print(f"Added users.{column_name}")
    print("POSTORA database is ready. Existing data has been preserved.")
