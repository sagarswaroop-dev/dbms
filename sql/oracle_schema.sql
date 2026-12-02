-- ============================================================================
-- Inventory Management System - Oracle SQL & PL/SQL Schema
-- Reference: NIST University CSE-202 (Database Management Systems)
-- ============================================================================

-- 1. Create Tables
CREATE TABLE suppliers (
    supplier_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    supplier_name VARCHAR2(100) NOT NULL,
    contact_email VARCHAR2(100) NOT NULL,
    phone_number VARCHAR2(20)
);

CREATE TABLE products (
    product_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_name VARCHAR2(100) NOT NULL,
    quantity_in_stock NUMBER DEFAULT 0 NOT NULL,
    reorder_level NUMBER DEFAULT 10 NOT NULL,
    supplier_id NUMBER REFERENCES suppliers(supplier_id)
);

CREATE TABLE reorder_notifications (
    notification_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id NUMBER REFERENCES products(product_id),
    product_name VARCHAR2(100),
    current_stock NUMBER,
    reorder_level NUMBER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR2(20) DEFAULT 'PENDING'
);

-- 2. Trigger for Real-Time Reorder Notifications
CREATE OR REPLACE TRIGGER trg_check_reorder
AFTER UPDATE OF quantity_in_stock ON products
FOR EACH ROW
BEGIN
    -- Check if stock has dropped to or below reorder level
    IF :NEW.quantity_in_stock <= :NEW.reorder_level THEN
        INSERT INTO reorder_notifications (product_id, product_name, current_stock, reorder_level)
        VALUES (:NEW.product_id, :NEW.product_name, :NEW.quantity_in_stock, :NEW.reorder_level);
    END IF;
END;
/

-- 3. Stored Procedure for Stock Updates (Atomic Transaction with Row Locking)
CREATE OR REPLACE PROCEDURE update_stock_proc (
    p_product_id IN NUMBER,
    p_quantity_change IN NUMBER,
    p_status_msg OUT VARCHAR2
) AS
    v_current_stock NUMBER;
BEGIN
    -- Fetch current stock level with row locking
    SELECT quantity_in_stock INTO v_current_stock
    FROM products
    WHERE product_id = p_product_id
    FOR UPDATE;

    -- Prevent negative stock
    IF (v_current_stock + p_quantity_change) < 0 THEN
        p_status_msg := 'ERROR: Insufficient stock available.';
        ROLLBACK;
    ELSE
        UPDATE products
        SET quantity_in_stock = quantity_in_stock + p_quantity_change
        WHERE product_id = p_product_id;

        p_status_msg := 'SUCCESS: Stock updated successfully.';
        COMMIT;
    END IF;
EXCEPTION
    WHEN NO_DATA_FOUND THEN
        p_status_msg := 'ERROR: Product ID not found.';
        ROLLBACK;
    WHEN OTHERS THEN
        p_status_msg := 'ERROR: Database transaction failed.';
        ROLLBACK;
END;
/
