import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent / "flipkart.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_table() -> None:
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                product_name TEXT    NOT NULL,
                price        TEXT    NOT NULL,
                product_link TEXT    NOT NULL UNIQUE,
                created_at   TEXT    NOT NULL,
                updated_at   TEXT
            )
        """)
        # Add updated_at to existing databases that predate this column
        existing = {row[1] for row in conn.execute("PRAGMA table_info(products)")}
        if "updated_at" not in existing:
            conn.execute("ALTER TABLE products ADD COLUMN updated_at TEXT")
        conn.commit()


def save_products(products: list[dict]) -> tuple[int, int]:
    inserted = updated = 0
    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        for product in products:
            existing = conn.execute(
                "SELECT id FROM products WHERE product_link = ?",
                (product["link"],),
            ).fetchone()

            if existing:
                conn.execute(
                    """
                    UPDATE products
                    SET product_name = ?, price = ?, updated_at = ?
                    WHERE product_link = ?
                    """,
                    (product["name"], product["price"], now, product["link"]),
                )
                updated += 1
            else:
                conn.execute(
                    """
                    INSERT INTO products (product_name, price, product_link, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (product["name"], product["price"], product["link"], now),
                )
                inserted += 1

        conn.commit()

    return inserted, updated


def get_all_products() -> list[sqlite3.Row]:
    with get_connection() as conn:
        return conn.execute("SELECT * FROM products ORDER BY created_at DESC").fetchall()
