-- ============================================================================
-- Inventory Management System - SQLite Relational Schema & Trigger
-- Mirrors the Oracle SQL & PL/SQL design with strict FK & trigger automation.
-- ============================================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_name TEXT NOT NULL CHECK(length(trim(supplier_name)) > 0 AND length(supplier_name) <= 100),
    contact_email TEXT NOT NULL CHECK(length(trim(contact_email)) > 0 AND length(contact_email) <= 100),
    phone_number TEXT CHECK(phone_number IS NULL OR length(phone_number) <= 20)
);

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT NOT NULL CHECK(length(trim(product_name)) > 0 AND length(product_name) <= 100),
    quantity_in_stock INTEGER NOT NULL DEFAULT 0 CHECK(quantity_in_stock >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 10 CHECK(reorder_level >= 0),
    supplier_id INTEGER REFERENCES suppliers(supplier_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS reorder_notifications (
    notification_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER REFERENCES products(product_id) ON DELETE RESTRICT,
    product_name TEXT,
    current_stock INTEGER,
    reorder_level INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'ACKNOWLEDGED'))
);

-- Real-Time Reorder Notification Trigger (equivalent to Oracle trg_check_reorder)
CREATE TRIGGER IF NOT EXISTS trg_check_reorder
AFTER UPDATE OF quantity_in_stock ON products
FOR EACH ROW
WHEN NEW.quantity_in_stock <= NEW.reorder_level
BEGIN
    INSERT INTO reorder_notifications (product_id, product_name, current_stock, reorder_level, status)
    VALUES (NEW.product_id, NEW.product_name, NEW.quantity_in_stock, NEW.reorder_level, 'PENDING');
END;
