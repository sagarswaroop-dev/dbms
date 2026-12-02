"""Interactive Python CLI for Inventory Management System (mirrors PDF Options 1-7)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.db.database import (
    ConflictError,
    DatabaseError,
    InsufficientStockError,
    NotFoundError,
    db,
)


def view_products() -> None:
    rows = db.list_products()
    print("\n" + "=" * 75)
    print("                           CURRENT INVENTORY                           ")
    print("=" * 75)
    if rows:
        print(f"{'ID':<6} | {'Product Name':<25} | {'Stock':<8} | {'Reorder Lvl':<12} | {'Supplier':<15}")
        print("-" * 75)
        for r in rows:
            print(
                f"{r['product_id']:<6} | {r['product_name']:<25} | {r['quantity_in_stock']:<8} "
                f"| {r['reorder_level']:<12} | {r['supplier_name']:<15}"
            )
    else:
        print("No products in inventory.")
    print("=" * 75)


def add_product() -> None:
    print("\n--- Add New Product ---")
    name = input("Enter Product Name: ").strip()
    if not name:
        print("\n[ERROR] Product Name cannot be empty.")
        return
    try:
        stock = int(input("Enter Initial Stock Quantity: "))
        reorder_lvl = int(input("Enter Reorder Threshold Level: "))
        supplier_id = int(input("Enter Supplier ID: "))
    except ValueError:
        print("\n[ERROR] Invalid numerical input.")
        return

    if stock < 0 or reorder_lvl < 0:
        print("\n[ERROR] Stock quantity and reorder level must be non-negative.")
        return

    try:
        db.add_product(name, stock, reorder_lvl, supplier_id)
        print(f"\n[SUCCESS] Product '{name}' added successfully.")
    except (ConflictError, DatabaseError) as exc:
        print(f"\n[ERROR] Failed to add product: {exc}")


def update_stock() -> None:
    print("\n--- Update Product Stock ---")
    try:
        product_id = int(input("Enter Product ID: "))
        qty_change = int(input("Enter Quantity Change (e.g., -5 for sale/deduction, +10 for addition): "))
    except ValueError:
        print("\n[ERROR] Invalid numerical input.")
        return

    if qty_change == 0:
        print("\n[ERROR] Quantity change must be non-zero.")
        return

    try:
        result = db.update_stock(product_id, qty_change)
        print(f"\nResult: {result['status_message']}")
    except (NotFoundError, InsufficientStockError, DatabaseError) as exc:
        print(f"\nResult: {exc}")


def view_suppliers() -> None:
    rows = db.list_suppliers()
    print("\n" + "=" * 75)
    print("                          SUPPLIER DIRECTORY                           ")
    print("=" * 75)
    if rows:
        print(f"{'ID':<6} | {'Name':<25} | {'Email':<25} | {'Phone':<15}")
        print("-" * 75)
        for r in rows:
            print(
                f"{r['supplier_id']:<6} | {r['supplier_name']:<25} | "
                f"{r['contact_email']:<25} | {(r['phone_number'] or 'N/A'):<15}"
            )
    else:
        print("No suppliers found.")
    print("=" * 75)


def add_supplier() -> None:
    print("\n--- Add New Supplier ---")
    name = input("Enter Supplier Name: ").strip()
    email = input("Enter Contact Email: ").strip()
    phone = input("Enter Phone Number: ").strip()
    if not name or not email:
        print("\n[ERROR] Supplier Name and Contact Email are required.")
        return
    try:
        db.add_supplier(name, email, phone or None)
        print(f"\n[SUCCESS] Supplier '{name}' added successfully.")
    except DatabaseError as exc:
        print(f"\n[ERROR] Failed to add supplier: {exc}")


def check_notifications() -> None:
    rows = db.list_notifications(status="PENDING")
    print("\n" + "=" * 75)
    print("                     REAL-TIME REORDER NOTIFICATIONS                     ")
    print("=" * 75)
    if rows:
        for row in rows:
            print(
                f"Alert ID: {row['notification_id']} | Product: {row['product_name']} | "
                f"Current Stock: {row['current_stock']} (Threshold: {row['reorder_level']}) | "
                f"Time: {row['created_at']}"
            )
        db.acknowledge_pending_notifications()
    else:
        print("No new reorder notifications. All stock levels normal.")
    print("=" * 75)


def main_menu() -> None:
    db.initialize()
    while True:
        print("\n==========================================")
        print("     INVENTORY MANAGEMENT SYSTEM MENU     ")
        print("==========================================")
        print("1. View Products")
        print("2. Add New Product")
        print("3. Update Product Stock (Deduct / Add)")
        print("4. View Suppliers")
        print("5. Add New Supplier")
        print("6. Check Reorder Notifications")
        print("7. Exit")
        print("==========================================")

        choice = input("Select an option (1-7): ").strip()
        if choice == "1":
            view_products()
        elif choice == "2":
            add_product()
        elif choice == "3":
            update_stock()
            check_notifications()
        elif choice == "4":
            view_suppliers()
        elif choice == "5":
            add_supplier()
        elif choice == "6":
            check_notifications()
        elif choice == "7":
            print("\nExiting system... Goodbye!")
            break
        else:
            print("\n[ERROR] Invalid option. Please select 1 through 7.")


if __name__ == "__main__":
    main_menu()
