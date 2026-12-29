import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("stockpilot.db")


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sku TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT,
                quantity INTEGER NOT NULL DEFAULT 0,
                reorder_level INTEGER NOT NULL DEFAULT 5,
                unit_cost REAL NOT NULL DEFAULT 0,
                supplier TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                revenue REAL NOT NULL,
                date TEXT NOT NULL,
                FOREIGN KEY(product_id) REFERENCES products(id)
            )
        """)


def add_product(sku, name, category, quantity, reorder_level, unit_cost, supplier):
    with connect() as conn:
        conn.execute(
            "INSERT INTO products (sku,name,category,quantity,reorder_level,unit_cost,supplier) VALUES (?,?,?,?,?,?,?)",
            (sku, name, category, quantity, reorder_level, unit_cost, supplier)
        )


def get_products():
    with connect() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [dict(row) for row in rows]


def get_product(product_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        return dict(row) if row else None


def record_sale(product_id, quantity, unit_price, sold_on):
    with connect() as conn:
        row = conn.execute("SELECT quantity FROM products WHERE id=?", (product_id,)).fetchone()
        if row is None:
            raise ValueError("Product not found.")
        if quantity > row["quantity"]:
            raise ValueError("Insufficient stock.")
        conn.execute("UPDATE products SET quantity = quantity - ? WHERE id=?", (quantity, product_id))
        conn.execute(
            "INSERT INTO sales (product_id,quantity,unit_price,revenue,date) VALUES (?,?,?,?,?)",
            (product_id, quantity, unit_price, quantity * unit_price, sold_on)
        )


def restock_product(product_id, quantity):
    with connect() as conn:
        conn.execute("UPDATE products SET quantity = quantity + ? WHERE id=?", (quantity, product_id))


def get_sales():
    with connect() as conn:
        rows = conn.execute("""
            SELECT s.id, p.sku, p.name AS product, s.quantity, s.unit_price,
                   s.revenue, s.date
            FROM sales s JOIN products p ON p.id = s.product_id
            ORDER BY s.date DESC, s.id DESC
        """).fetchall()
        return [dict(row) for row in rows]
