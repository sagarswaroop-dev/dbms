from __future__ import annotations

from contextlib import contextmanager
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterator

from app.config import settings

try:
    import oracledb  # type: ignore
except ImportError:  # pragma: no cover - optional Oracle driver
    oracledb = None


class DatabaseError(Exception):
    """Base domain exception for database operations."""


class NotFoundError(DatabaseError):
    """Raised when a target record does not exist."""


class ConflictError(DatabaseError):
    """Raised on constraint violations such as foreign key restrictions."""


class InsufficientStockError(DatabaseError):
    """Raised when a stock deduction would result in negative stock."""


SCHEMA_PATH = Path(__file__).resolve().parent / "sqlite_schema.sql"


class InventoryDatabase:
    """Unified database repository supporting SQLite (default) and Oracle DB (Thin mode)."""

    def __init__(
        self,
        engine: str | None = None,
        sqlite_path: Path | None = None,
        seed_demo_data: bool | None = None,
    ) -> None:
        self.engine = (engine or settings.db_engine).lower().strip()
        if self.engine not in {"sqlite", "oracle"}:
            raise ValueError(f"Unsupported DB_ENGINE: {self.engine}. Expected 'sqlite' or 'oracle'.")

        self.sqlite_path = sqlite_path or settings.resolved_sqlite_path
        self.seed_demo = settings.seed_demo_data if seed_demo_data is None else seed_demo_data
        self._lock = threading.RLock()

    def initialize(self) -> None:
        """Create schema/triggers (for SQLite) and optionally seed initial records."""
        if self.engine == "sqlite":
            self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
            schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
            with self._sqlite_connection() as conn:
                conn.executescript(schema_sql)
            if self.seed_demo:
                self._seed_sqlite_if_empty()
        else:
            self._verify_oracle_driver()
            if self.seed_demo:
                self._seed_oracle_if_empty()

    def _verify_oracle_driver(self) -> None:
        if oracledb is None:
            raise DatabaseError(
                "DB_ENGINE=oracle is configured, but the 'oracledb' Python package is not installed."
            )

    @contextmanager
    def _sqlite_connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(
            str(self.sqlite_path),
            timeout=30.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        try:
            yield conn
        finally:
            conn.close()

    def _oracle_connection(self) -> Any:
        self._verify_oracle_driver()
        try:
            return oracledb.connect(
                user=settings.oracle_user,
                password=settings.oracle_password,
                dsn=settings.oracle_dsn,
            )
        except Exception as exc:
            raise DatabaseError(f"Database Connection Failed: {exc}") from exc

    # ------------------------------------------------------------------
    # Health & Summary
    # ------------------------------------------------------------------
    def get_health(self) -> dict[str, Any]:
        if self.engine == "sqlite":
            with self._sqlite_connection() as conn:
                sup_count = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
                prod_count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
                low_count = conn.execute(
                    "SELECT COUNT(*) FROM products WHERE quantity_in_stock <= reorder_level"
                ).fetchone()[0]
                pending_count = conn.execute(
                    "SELECT COUNT(*) FROM reorder_notifications WHERE status = 'PENDING'"
                ).fetchone()[0]
            return {
                "status": "ok",
                "engine": "sqlite",
                "trigger_active": True,
                "suppliers_count": sup_count,
                "products_count": prod_count,
                "low_stock_count": low_count,
                "pending_notifications_count": pending_count,
            }

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                sup_count = cursor.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
                prod_count = cursor.execute("SELECT COUNT(*) FROM products").fetchone()[0]
                low_count = cursor.execute(
                    "SELECT COUNT(*) FROM products WHERE quantity_in_stock <= reorder_level"
                ).fetchone()[0]
                pending_count = cursor.execute(
                    "SELECT COUNT(*) FROM reorder_notifications WHERE status = 'PENDING'"
                ).fetchone()[0]
            return {
                "status": "ok",
                "engine": "oracle",
                "trigger_active": True,
                "suppliers_count": sup_count,
                "products_count": prod_count,
                "low_stock_count": low_count,
                "pending_notifications_count": pending_count,
            }
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Supplier Management (PDF Options 4 & 5 + Q1 FK Handling)
    # ------------------------------------------------------------------
    def list_suppliers(self) -> list[dict[str, Any]]:
        query = """
            SELECT
                s.supplier_id,
                s.supplier_name,
                s.contact_email,
                s.phone_number,
                COUNT(p.product_id) AS product_count
            FROM suppliers s
            LEFT JOIN products p ON s.supplier_id = p.supplier_id
            GROUP BY s.supplier_id, s.supplier_name, s.contact_email, s.phone_number
            ORDER BY s.supplier_id
        """
        if self.engine == "sqlite":
            with self._sqlite_connection() as conn:
                rows = conn.execute(query).fetchall()
            return [dict(r) for r in rows]

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                rows = cursor.execute(query).fetchall()
                return [
                    {
                        "supplier_id": r[0],
                        "supplier_name": r[1],
                        "contact_email": r[2],
                        "phone_number": r[3],
                        "product_count": r[4],
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def add_supplier(
        self, supplier_name: str, contact_email: str, phone_number: str | None
    ) -> dict[str, Any]:
        clean_phone = phone_number.strip() if phone_number and phone_number.strip() else None
        if self.engine == "sqlite":
            with self._lock, self._sqlite_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    cur = conn.execute(
                        """
                        INSERT INTO suppliers (supplier_name, contact_email, phone_number)
                        VALUES (?, ?, ?)
                        """,
                        (supplier_name, contact_email, clean_phone),
                    )
                    supplier_id = cur.lastrowid
                    conn.execute("COMMIT")
                except sqlite3.Error as exc:
                    conn.execute("ROLLBACK")
                    raise DatabaseError(f"Failed to add supplier: {exc}") from exc

                row = conn.execute(
                    """
                    SELECT supplier_id, supplier_name, contact_email, phone_number, 0 AS product_count
                    FROM suppliers WHERE supplier_id = ?
                    """,
                    (supplier_id,),
                ).fetchone()
                return dict(row)

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                out_id = cursor.var(int)
                cursor.execute(
                    """
                    INSERT INTO suppliers (supplier_name, contact_email, phone_number)
                    VALUES (:1, :2, :3)
                    RETURNING supplier_id INTO :4
                    """,
                    [supplier_name, contact_email, clean_phone, out_id],
                )
                conn.commit()
                new_id = out_id.getvalue()[0]
                return {
                    "supplier_id": new_id,
                    "supplier_name": supplier_name,
                    "contact_email": contact_email,
                    "phone_number": clean_phone,
                    "product_count": 0,
                }
        except Exception as exc:
            conn.rollback()
            raise DatabaseError(f"Failed to add supplier: {exc}") from exc
        finally:
            conn.close()

    def delete_supplier(self, supplier_id: int) -> None:
        """Delete a supplier only if no child products reference it (enforces FK integrity)."""
        if self.engine == "sqlite":
            with self._lock, self._sqlite_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    existing = conn.execute(
                        "SELECT supplier_id FROM suppliers WHERE supplier_id = ?",
                        (supplier_id,),
                    ).fetchone()
                    if existing is None:
                        conn.execute("ROLLBACK")
                        raise NotFoundError(f"Supplier ID {supplier_id} not found.")

                    conn.execute("DELETE FROM suppliers WHERE supplier_id = ?", (supplier_id,))
                    conn.execute("COMMIT")
                except sqlite3.IntegrityError as exc:
                    conn.execute("ROLLBACK")
                    raise ConflictError(
                        "Cannot delete supplier: associated products exist in inventory "
                        "(foreign key constraint enforced)."
                    ) from exc
                except NotFoundError:
                    raise
                except sqlite3.Error as exc:
                    conn.execute("ROLLBACK")
                    raise DatabaseError(f"Failed to delete supplier: {exc}") from exc
            return

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM suppliers WHERE supplier_id = :1", [supplier_id])
                if cursor.rowcount == 0:
                    conn.rollback()
                    raise NotFoundError(f"Supplier ID {supplier_id} not found.")
                conn.commit()
        except NotFoundError:
            raise
        except Exception as exc:
            conn.rollback()
            if "ORA-02292" in str(exc):
                raise ConflictError(
                    "ORA-02292: Cannot delete supplier because associated products exist in inventory."
                ) from exc
            raise DatabaseError(f"Failed to delete supplier: {exc}") from exc
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Product Management (PDF Options 1 & 2)
    # ------------------------------------------------------------------
    def list_products(self) -> list[dict[str, Any]]:
        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.quantity_in_stock,
                p.reorder_level,
                p.supplier_id,
                s.supplier_name
            FROM products p
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            ORDER BY p.product_id
        """
        if self.engine == "sqlite":
            with self._sqlite_connection() as conn:
                rows = conn.execute(query).fetchall()
            return [
                {
                    "product_id": r["product_id"],
                    "product_name": r["product_name"],
                    "quantity_in_stock": r["quantity_in_stock"],
                    "reorder_level": r["reorder_level"],
                    "supplier_id": r["supplier_id"],
                    "supplier_name": r["supplier_name"] or "None",
                    "is_low_stock": r["quantity_in_stock"] <= r["reorder_level"],
                }
                for r in rows
            ]

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                rows = cursor.execute(query).fetchall()
                return [
                    {
                        "product_id": r[0],
                        "product_name": r[1],
                        "quantity_in_stock": r[2],
                        "reorder_level": r[3],
                        "supplier_id": r[4],
                        "supplier_name": r[5] or "None",
                        "is_low_stock": r[2] <= r[3],
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def get_product(self, product_id: int) -> dict[str, Any]:
        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.quantity_in_stock,
                p.reorder_level,
                p.supplier_id,
                s.supplier_name
            FROM products p
            LEFT JOIN suppliers s ON p.supplier_id = s.supplier_id
            WHERE p.product_id = ?
        """
        if self.engine == "sqlite":
            with self._sqlite_connection() as conn:
                r = conn.execute(query, (product_id,)).fetchone()
            if r is None:
                raise NotFoundError(f"Product ID {product_id} not found.")
            return {
                "product_id": r["product_id"],
                "product_name": r["product_name"],
                "quantity_in_stock": r["quantity_in_stock"],
                "reorder_level": r["reorder_level"],
                "supplier_id": r["supplier_id"],
                "supplier_name": r["supplier_name"] or "None",
                "is_low_stock": r["quantity_in_stock"] <= r["reorder_level"],
            }

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                r = cursor.execute(query.replace("?", ":1"), [product_id]).fetchone()
                if r is None:
                    raise NotFoundError(f"Product ID {product_id} not found.")
                return {
                    "product_id": r[0],
                    "product_name": r[1],
                    "quantity_in_stock": r[2],
                    "reorder_level": r[3],
                    "supplier_id": r[4],
                    "supplier_name": r[5] or "None",
                    "is_low_stock": r[2] <= r[3],
                }
        finally:
            conn.close()

    def add_product(
        self,
        product_name: str,
        quantity_in_stock: int,
        reorder_level: int,
        supplier_id: int,
    ) -> dict[str, Any]:
        if self.engine == "sqlite":
            with self._lock, self._sqlite_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    supplier = conn.execute(
                        "SELECT supplier_id FROM suppliers WHERE supplier_id = ?",
                        (supplier_id,),
                    ).fetchone()
                    if supplier is None:
                        conn.execute("ROLLBACK")
                        raise ConflictError(
                            f"Parent key not found: Supplier ID {supplier_id} does not exist."
                        )

                    cur = conn.execute(
                        """
                        INSERT INTO products (product_name, quantity_in_stock, reorder_level, supplier_id)
                        VALUES (?, ?, ?, ?)
                        """,
                        (product_name, quantity_in_stock, reorder_level, supplier_id),
                    )
                    product_id = cur.lastrowid
                    conn.execute("COMMIT")
                except ConflictError:
                    raise
                except sqlite3.IntegrityError as exc:
                    conn.execute("ROLLBACK")
                    raise ConflictError(
                        f"Parent key not found: Supplier ID {supplier_id} does not exist."
                    ) from exc
                except sqlite3.Error as exc:
                    conn.execute("ROLLBACK")
                    raise DatabaseError(f"Failed to add product: {exc}") from exc

            return self.get_product(product_id)

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                out_id = cursor.var(int)
                cursor.execute(
                    """
                    INSERT INTO products (product_name, quantity_in_stock, reorder_level, supplier_id)
                    VALUES (:1, :2, :3, :4)
                    RETURNING product_id INTO :5
                    """,
                    [product_name, quantity_in_stock, reorder_level, supplier_id, out_id],
                )
                conn.commit()
                new_id = out_id.getvalue()[0]
        except Exception as exc:
            conn.rollback()
            if "ORA-02291" in str(exc):
                raise ConflictError(
                    f"ORA-02291: integrity constraint violated - Supplier ID {supplier_id} not found."
                ) from exc
            raise DatabaseError(f"Failed to add product: {exc}") from exc
        finally:
            conn.close()
        return self.get_product(new_id)

    # ------------------------------------------------------------------
    # Stock Update (PDF Option 3: update_stock_proc + trg_check_reorder)
    # ------------------------------------------------------------------
    def update_stock(self, product_id: int, quantity_change: int) -> dict[str, Any]:
        """
        Execute atomic stock update with exclusive locking (FOR UPDATE / BEGIN IMMEDIATE).
        Fires trg_check_reorder automatically at DB level when new_stock <= reorder_level.
        Returns status message, updated product, and current PENDING notifications.
        """
        if self.engine == "sqlite":
            with self._lock, self._sqlite_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    row = conn.execute(
                        """
                        SELECT quantity_in_stock
                        FROM products
                        WHERE product_id = ?
                        """,
                        (product_id,),
                    ).fetchone()
                    if row is None:
                        conn.execute("ROLLBACK")
                        raise NotFoundError("ERROR: Product ID not found.")

                    current_stock = row["quantity_in_stock"]
                    if (current_stock + quantity_change) < 0:
                        conn.execute("ROLLBACK")
                        raise InsufficientStockError("ERROR: Insufficient stock available.")

                    conn.execute(
                        """
                        UPDATE products
                        SET quantity_in_stock = quantity_in_stock + ?
                        WHERE product_id = ?
                        """,
                        (quantity_change, product_id),
                    )
                    conn.execute("COMMIT")
                except (NotFoundError, InsufficientStockError):
                    raise
                except sqlite3.Error as exc:
                    conn.execute("ROLLBACK")
                    raise DatabaseError(f"ERROR: Database transaction failed. ({exc})") from exc

            updated_product = self.get_product(product_id)
            pending_alerts = self.list_notifications(status="PENDING")
            return {
                "status_message": "SUCCESS: Stock updated successfully.",
                "product": updated_product,
                "pending_notifications": pending_alerts,
            }

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                status_msg = cursor.var(str)
                cursor.callproc("update_stock_proc", [product_id, quantity_change, status_msg])
                result_text = status_msg.getvalue() or "ERROR: Database transaction failed."
                if result_text == "ERROR: Product ID not found.":
                    raise NotFoundError(result_text)
                if result_text == "ERROR: Insufficient stock available.":
                    raise InsufficientStockError(result_text)
                if result_text.startswith("ERROR:"):
                    raise DatabaseError(result_text)
        except (NotFoundError, InsufficientStockError, DatabaseError):
            raise
        except Exception as exc:
            raise DatabaseError(f"Stored Procedure Execution Failed: {exc}") from exc
        finally:
            conn.close()

        updated_product = self.get_product(product_id)
        pending_alerts = self.list_notifications(status="PENDING")
        return {
            "status_message": result_text,
            "product": updated_product,
            "pending_notifications": pending_alerts,
        }

    # ------------------------------------------------------------------
    # Reorder Notifications (PDF Option 6)
    # ------------------------------------------------------------------
    def list_notifications(self, status: str | None = None) -> list[dict[str, Any]]:
        if status and status not in {"PENDING", "ACKNOWLEDGED"}:
            raise ValueError("Status filter must be 'PENDING' or 'ACKNOWLEDGED'.")

        base_sql = """
            SELECT notification_id, product_id, product_name, current_stock, reorder_level, created_at, status
            FROM reorder_notifications
        """
        if status:
            base_sql += " WHERE status = ? "
        base_sql += " ORDER BY created_at DESC, notification_id DESC"

        if self.engine == "sqlite":
            with self._sqlite_connection() as conn:
                if status:
                    rows = conn.execute(base_sql, (status,)).fetchall()
                else:
                    rows = conn.execute(base_sql).fetchall()
            return [dict(r) for r in rows]

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                if status:
                    rows = cursor.execute(base_sql.replace("?", ":1"), [status]).fetchall()
                else:
                    rows = cursor.execute(base_sql).fetchall()
                return [
                    {
                        "notification_id": r[0],
                        "product_id": r[1],
                        "product_name": r[2],
                        "current_stock": r[3],
                        "reorder_level": r[4],
                        "created_at": str(r[5]),
                        "status": r[6],
                    }
                    for r in rows
                ]
        finally:
            conn.close()

    def acknowledge_pending_notifications(self, notification_id: int | None = None) -> dict[str, Any]:
        """Mark PENDING notifications (all, or a single notification_id) as ACKNOWLEDGED."""
        if self.engine == "sqlite":
            with self._lock, self._sqlite_connection() as conn:
                conn.execute("BEGIN IMMEDIATE")
                try:
                    if notification_id is not None:
                        existing = conn.execute(
                            "SELECT notification_id, status FROM reorder_notifications WHERE notification_id = ?",
                            (notification_id,),
                        ).fetchone()
                        if existing is None:
                            conn.execute("ROLLBACK")
                            raise NotFoundError(f"Notification ID {notification_id} not found.")
                        cur = conn.execute(
                            """
                            UPDATE reorder_notifications
                            SET status = 'ACKNOWLEDGED'
                            WHERE notification_id = ? AND status = 'PENDING'
                            """,
                            (notification_id,),
                        )
                    else:
                        cur = conn.execute(
                            """
                            UPDATE reorder_notifications
                            SET status = 'ACKNOWLEDGED'
                            WHERE status = 'PENDING'
                            """
                        )
                    acknowledged_count = cur.rowcount
                    conn.execute("COMMIT")
                except NotFoundError:
                    raise
                except sqlite3.Error as exc:
                    conn.execute("ROLLBACK")
                    raise DatabaseError(f"Failed to acknowledge notifications: {exc}") from exc

            return {"acknowledged_count": acknowledged_count}

        conn = self._oracle_connection()
        try:
            with conn.cursor() as cursor:
                if notification_id is not None:
                    row = cursor.execute(
                        "SELECT notification_id FROM reorder_notifications WHERE notification_id = :1",
                        [notification_id],
                    ).fetchone()
                    if row is None:
                        raise NotFoundError(f"Notification ID {notification_id} not found.")
                    cursor.execute(
                        "UPDATE reorder_notifications SET status = 'ACKNOWLEDGED' "
                        "WHERE notification_id = :1 AND status = 'PENDING'",
                        [notification_id],
                    )
                else:
                    cursor.execute(
                        "UPDATE reorder_notifications SET status = 'ACKNOWLEDGED' WHERE status = 'PENDING'"
                    )
                acknowledged_count = cursor.rowcount
                conn.commit()
                return {"acknowledged_count": acknowledged_count}
        except NotFoundError:
            conn.rollback()
            raise
        except Exception as exc:
            conn.rollback()
            raise DatabaseError(f"Failed to acknowledge notifications: {exc}") from exc
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Initial Seed Data (when database is completely empty)
    # ------------------------------------------------------------------
    def _seed_sqlite_if_empty(self) -> None:
        with self._lock, self._sqlite_connection() as conn:
            count = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
            if count > 0:
                return

        s1 = self.add_supplier("Global Logistics Inc.", "orders@globallogistics.com", "+1-555-0142")
        s2 = self.add_supplier("Apex Retail Supply", "supply@apexretail.com", "+1-555-0188")
        s3 = self.add_supplier("MedCore Distributors", "dispatch@medcoredist.com", "+1-555-0215")

        p1 = self.add_product("Wireless Mouse", 8, 5, s1["supplier_id"])
        self.add_product("Mechanical Keyboard", 15, 5, s1["supplier_id"])
        self.add_product("SALSA", 10, 5, s1["supplier_id"])
        p4 = self.add_product("Barcode Scanner", 12, 10, s2["supplier_id"])
        self.add_product("Thermal Label Rolls", 28, 10, s2["supplier_id"])
        self.add_product("Digital Thermometer", 22, 8, s3["supplier_id"])

        # Trigger real database AFTER UPDATE trigger on initial low-stock items
        self.update_stock(p1["product_id"], -4)  # 8 -> 4 <= reorder_level 5
        self.update_stock(p4["product_id"], -3)  # 12 -> 9 <= reorder_level 10

    def _seed_oracle_if_empty(self) -> None:
        if len(self.list_suppliers()) > 0:
            return
        s1 = self.add_supplier("Global Logistics Inc.", "orders@globallogistics.com", "+1-555-0142")
        p1 = self.add_product("Wireless Mouse", 8, 5, s1["supplier_id"])
        self.add_product("SALSA", 10, 5, s1["supplier_id"])
        self.update_stock(p1["product_id"], -4)


db = InventoryDatabase()
