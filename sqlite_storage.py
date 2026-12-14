# sqlite_storage.py
# اصل SRP: این فایل فقط کارش ارتباط با دیتابیس SQLite است.
# هیچ محاسباتی اینجا نباید انجام بشه.

import sqlite3
from datetime import datetime
from pathlib import Path
from storage import BaseStorage


class SQLiteStorage(BaseStorage):
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(exist_ok=True)
        self._init_db()

    def _connect(self):
        c = sqlite3.connect(self.db_path, timeout=10)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    def _init_db(self):
        with self._connect() as c:
            c.executescript("""
                            CREATE TABLE IF NOT EXISTS settings
                            (
                                key
                                TEXT
                                PRIMARY
                                KEY,
                                value
                                TEXT
                                NOT
                                NULL
                            );
                            CREATE TABLE IF NOT EXISTS products
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY,
                                name
                                TEXT
                                NOT
                                NULL,
                                price
                                INTEGER
                                NOT
                                NULL
                                CHECK
                            (
                                price
                                >=
                                0
                            ),
                                active INTEGER NOT NULL DEFAULT 1);
                            
                            CREATE TABLE IF NOT EXISTS customers (
                                id INTEGER PRIMARY KEY,
                                name TEXT NOT NULL,
                                phone TEXT NOT NULL DEFAULT '',
                                email TEXT NOT NULL DEFAULT '',
                                address TEXT NOT NULL DEFAULT '',
                                notes TEXT NOT NULL DEFAULT '',
                                active INTEGER NOT NULL DEFAULT 1,
                                created_at TEXT NOT NULL,
                                updated_at TEXT NOT NULL
                            );

                            CREATE TABLE IF NOT EXISTS invoices
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY,
                                number
                                TEXT
                                UNIQUE
                                NOT
                                NULL,
                                issue_date
                                TEXT
                                NOT
                                NULL,
                                customer
                                TEXT
                                NOT
                                NULL,
                                customer_phone
                                TEXT
                                NOT
                                NULL
                                DEFAULT
                                '',
                                note
                                TEXT
                                NOT
                                NULL
                                DEFAULT
                                '',
                                seller
                                TEXT
                                NOT
                                NULL,
                                seller_phone
                                TEXT
                                NOT
                                NULL
                                DEFAULT
                                '',
                                vat_rate
                                TEXT
                                NOT
                                NULL,
                                subtotal
                                INTEGER
                                NOT
                                NULL,
                                vat_amount
                                INTEGER
                                NOT
                                NULL,
                                total
                                INTEGER
                                NOT
                                NULL,
                                created_at
                                TEXT
                                NOT
                                NULL
                            );
                            CREATE TABLE IF NOT EXISTS invoice_lines
                            (
                                id
                                INTEGER
                                PRIMARY
                                KEY,
                                invoice_id
                                INTEGER
                                NOT
                                NULL
                                REFERENCES
                                invoices
                            (
                                id
                            ),
                                product_id INTEGER REFERENCES products
                            (
                                id
                            ), product_name TEXT NOT NULL,
                                quantity INTEGER NOT NULL, unit_price INTEGER NOT NULL, line_total INTEGER NOT NULL);
                            """)
                        # Add customer_id to invoices if it does not exist
            columns = [row["name"] for row in c.execute(
                "PRAGMA table_info(invoices)"
            ).fetchall()]

            if "customer_id" not in columns:
                c.execute("""
                    ALTER TABLE invoices
                    ADD COLUMN customer_id INTEGER
                    REFERENCES customers(id)
                """)

                        # Migrate existing invoice customers
            c.execute("""
                INSERT INTO customers (
                    name, phone, created_at, updated_at
                )
                SELECT
                    i.customer,
                    COALESCE(i.customer_phone, ''),
                    CURRENT_TIMESTAMP,
                    CURRENT_TIMESTAMP
                FROM invoices i
                WHERE TRIM(i.customer) <> ''
                AND NOT EXISTS (
                    SELECT 1
                    FROM customers cu
                    WHERE cu.name = i.customer
                    AND cu.phone = COALESCE(i.customer_phone, '')
                )
            """)

            # Link old invoices to their customers
            c.execute("""
                UPDATE invoices
                SET customer_id = (
                    SELECT cu.id
                    FROM customers cu
                    WHERE cu.name = invoices.customer
                    AND cu.phone = COALESCE(invoices.customer_phone, '')
                    ORDER BY cu.id
                    LIMIT 1
                )
                WHERE customer_id IS NULL
                AND EXISTS (
                    SELECT 1
                    FROM customers cu
                    WHERE cu.name = invoices.customer
                    AND cu.phone = COALESCE(invoices.customer_phone, '')
                )
            """)
                        # Create indexes for faster customer lookup
            c.execute("""
                CREATE INDEX IF NOT EXISTS idx_customers_name
                ON customers(name)
            """)

            c.execute("""
                CREATE INDEX IF NOT EXISTS idx_customers_phone
                ON customers(phone)
            """)

            c.execute("""
                CREATE INDEX IF NOT EXISTS idx_invoices_customer_id
                ON invoices(customer_id)
            """)

            for k, v in {"vat_rate": "10.00", "seller": "نام فروشگاه", "seller_phone": ""}.items():
                c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))

    def get_settings(self):
        with self._connect() as c:
            return {r["key"]: r["value"] for r in c.execute("SELECT * FROM settings")}

    def update_settings(self, values):
        with self._connect() as c:
            for k, v in values.items():
                c.execute("UPDATE settings SET value=? WHERE key=?", (v, k))

    def list_active_products(self):
        with self._connect() as c:
            return [dict(x) for x in c.execute("SELECT id,name,price FROM products WHERE active=1 ORDER BY name")]

    def get_active_product(self, pid):
        with self._connect() as c:
            row = c.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
            return dict(row) if row else None

    def create_product(self, name, price):
        with self._connect() as c:
            cur = c.execute("INSERT INTO products(name,price) VALUES(?,?)", (name, price))
            return {"id": cur.lastrowid, "name": name, "price": price}

    def update_product(self, pid, name, price):
        with self._connect() as c:
            cur = c.execute("UPDATE products SET name=?,price=? WHERE id=? AND active=1", (name, price, pid))
            return cur.rowcount > 0

    def deactivate_product(self, pid):
        with self._connect() as c:
            cur = c.execute("UPDATE products SET active=0 WHERE id=? AND active=1", (pid,))
            return cur.rowcount > 0

    def list_recent_invoices(self, limit=100):
        with self._connect() as c:
            return [dict(x) for x in
                    c.execute("SELECT id,number,issue_date,customer,total FROM invoices ORDER BY id DESC LIMIT ?",
                              (limit,))]

    def get_invoice(self, iid):
        with self._connect() as c:
            row = c.execute("SELECT * FROM invoices WHERE id=?", (iid,)).fetchone()
            if not row: return None
            result = dict(row)
            result["lines"] = [dict(x) for x in c.execute(
                "SELECT product_id,product_name,quantity,unit_price,line_total FROM invoice_lines WHERE invoice_id=? ORDER BY id",
                (iid,))]
            return result

    def save_invoice(self, header, lines):
        with self._connect() as c:
            c.execute("BEGIN IMMEDIATE")  # قفل دیتابیس برای جلوگیری از شماره تکراری
            next_no = c.execute("SELECT COALESCE(MAX(id),0)+1 FROM invoices").fetchone()[0]
            number = f"INV-{next_no:06d}"
            now = datetime.now().isoformat(timespec="seconds")

            cur = c.execute("""INSERT INTO invoices
                               (number, issue_date, customer, customer_phone, note, seller, seller_phone, vat_rate,
                                subtotal, vat_amount, total, created_at, customer_id)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (number, header["issue_date"], header["customer"], header["customer_phone"],
                             header["note"], header["seller"], header["seller_phone"], header["vat_rate"],
                             header["subtotal"], header["vat_amount"], header["total"], now,
                             header.get("customer_id")))
            iid = cur.lastrowid

            for line in lines:
                c.execute("""INSERT INTO invoice_lines
                             (invoice_id, product_id, product_name, quantity, unit_price, line_total)
                             VALUES (?, ?, ?, ?, ?, ?)""",
                          (iid, line["product_id"], line["product_name"], line["quantity"], line["unit_price"],
                           line["line_total"]))
                c.execute("UPDATE products SET price=? WHERE id=?", (line["unit_price"], line["product_id"]))
            return iid

    
    def list_customers(self, query="", limit=500, offset=0):
        with self._connect() as c:
            q = f"%{query.strip()}%"
            return [dict(row) for row in c.execute("""
                SELECT c.*,
                       COUNT(i.id) AS invoice_count,
                       COALESCE(SUM(i.total), 0) AS total_purchases
                FROM customers c
                LEFT JOIN invoices i ON i.customer_id = c.id
                WHERE c.active = 1
                  AND (c.name LIKE ? OR c.phone LIKE ?)
                GROUP BY c.id
                ORDER BY c.id DESC
                LIMIT ? OFFSET ?
            """, (q, q, limit, offset)).fetchall()]

    def get_customer(self, customer_id):
        with self._connect() as c:
            row = c.execute("""
                SELECT * FROM customers WHERE id = ?
            """, (customer_id,)).fetchone()

            if not row:
                return None

            customer = dict(row)
            customer["invoices"] = [
                dict(invoice) for invoice in c.execute("""
                    SELECT id, number, issue_date, total
                    FROM invoices
                    WHERE customer_id = ?
                    ORDER BY id DESC
                    LIMIT 100
                """, (customer_id,)).fetchall()
            ]
            return customer

    def create_customer(self, data):
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as c:
            cur = c.execute("""
                INSERT INTO customers
                (name, phone, email, address, notes, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data["name"], data.get("phone", ""),
                data.get("email", ""), data.get("address", ""),
                data.get("notes", ""), now, now
            ))
            return cur.lastrowid

    def update_customer(self, customer_id, data):
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as c:
            cur = c.execute("""
                UPDATE customers SET
                    name = ?, phone = ?, email = ?,
                    address = ?, notes = ?, updated_at = ?
                WHERE id = ? AND active = 1
            """, (
                data["name"], data.get("phone", ""),
                data.get("email", ""), data.get("address", ""),
                data.get("notes", ""), now, customer_id
            ))
            return cur.rowcount > 0

    def deactivate_customer(self, customer_id):
        with self._connect() as c:
            cur = c.execute("""
                UPDATE customers SET active = 0,
                updated_at = ? WHERE id = ? AND active = 1
            """, (
                datetime.now().isoformat(timespec="seconds"),
                customer_id
            ))
            return cur.rowcount > 0
