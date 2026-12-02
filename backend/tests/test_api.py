from __future__ import annotations

import concurrent.futures
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db.database import InventoryDatabase, db as global_db
from app.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    test_db_path = tmp_path / "test_inventory.db"
    test_db = InventoryDatabase(engine="sqlite", sqlite_path=test_db_path, seed_demo_data=False)
    test_db.initialize()

    monkeypatch.setattr("app.db.database.db", test_db)
    monkeypatch.setattr("app.main.db", test_db)
    monkeypatch.setattr("app.routers.system.db", test_db)
    monkeypatch.setattr("app.routers.products.db", test_db)
    monkeypatch.setattr("app.routers.suppliers.db", test_db)
    monkeypatch.setattr("app.routers.notifications.db", test_db)

    with TestClient(app) as test_client:
        yield test_client


def test_health_starts_clean(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["engine"] == "sqlite"
    assert body["trigger_active"] is True
    assert body["suppliers_count"] == 0
    assert body["products_count"] == 0


def test_supplier_crud_and_validation(client: TestClient) -> None:
    # Validation failure: bad email & blank name
    bad = client.post(
        "/api/suppliers",
        json={"supplier_name": "   ", "contact_email": "not-an-email", "phone_number": "12"},
    )
    assert bad.status_code == 422

    # Valid creation
    created = client.post(
        "/api/suppliers",
        json={
            "supplier_name": "Global Logistics Inc.",
            "contact_email": "orders@globallogistics.com",
            "phone_number": "+1-555-0142",
        },
    )
    assert created.status_code == 201
    supplier = created.json()
    assert supplier["supplier_name"] == "Global Logistics Inc."
    assert supplier["product_count"] == 0

    # Directory listing
    listing = client.get("/api/suppliers")
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_product_creation_fk_and_listing(client: TestClient) -> None:
    # FK violation (ORA-02291 equivalent)
    missing_sup = client.post(
        "/api/products",
        json={
            "product_name": "Wireless Mouse",
            "quantity_in_stock": 20,
            "reorder_level": 5,
            "supplier_id": 999,
        },
    )
    assert missing_sup.status_code == 409
    assert "Supplier ID 999" in missing_sup.json()["detail"]

    # Create valid supplier then product
    sup = client.post(
        "/api/suppliers",
        json={"supplier_name": "Global Logistics Inc.", "contact_email": "orders@global.com"},
    ).json()

    prod = client.post(
        "/api/products",
        json={
            "product_name": "Wireless Mouse",
            "quantity_in_stock": 10,
            "reorder_level": 5,
            "supplier_id": sup["supplier_id"],
        },
    )
    assert prod.status_code == 201
    p = prod.json()
    assert p["supplier_name"] == "Global Logistics Inc."
    assert p["is_low_stock"] is False

    # Cannot delete supplier while child product exists (ORA-02292 equivalent)
    del_conflict = client.delete(f"/api/suppliers/{sup['supplier_id']}")
    assert del_conflict.status_code == 409


def test_update_stock_trigger_and_negative_rollback(client: TestClient) -> None:
    sup = client.post(
        "/api/suppliers",
        json={"supplier_name": "Apex Supply", "contact_email": "apex@supply.com"},
    ).json()
    prod = client.post(
        "/api/products",
        json={
            "product_name": "SALSA",
            "quantity_in_stock": 10,
            "reorder_level": 5,
            "supplier_id": sup["supplier_id"],
        },
    ).json()
    pid = prod["product_id"]

    # Deduct 3 -> 7 (> 5, so no trigger alert)
    res1 = client.post(f"/api/products/{pid}/stock", json={"quantity_change": -3})
    assert res1.status_code == 200
    assert res1.json()["status_message"] == "SUCCESS: Stock updated successfully."
    assert res1.json()["product"]["quantity_in_stock"] == 7
    assert res1.json()["pending_notifications"] == []

    # Attempt to deduct 10 -> would be -3 (< 0), must rollback
    res_fail = client.post(f"/api/products/{pid}/stock", json={"quantity_change": -10})
    assert res_fail.status_code == 400
    assert res_fail.json()["detail"] == "ERROR: Insufficient stock available."
    assert client.get(f"/api/products/{pid}").json()["quantity_in_stock"] == 7

    # Deduct 3 -> 4 (<= reorder_level 5), DB trigger trg_check_reorder must fire!
    res2 = client.post(f"/api/products/{pid}/stock", json={"quantity_change": -3})
    assert res2.status_code == 200
    body2 = res2.json()
    assert body2["product"]["quantity_in_stock"] == 4
    assert body2["product"]["is_low_stock"] is True
    assert len(body2["pending_notifications"]) == 1
    alert = body2["pending_notifications"][0]
    assert alert["product_name"] == "SALSA"
    assert alert["current_stock"] == 4
    assert alert["reorder_level"] == 5
    assert alert["status"] == "PENDING"

    # Unknown product ID -> 404
    res_missing = client.post("/api/products/9999/stock", json={"quantity_change": 5})
    assert res_missing.status_code == 404
    assert res_missing.json()["detail"] == "ERROR: Product ID not found."

    # Acknowledge notifications (Option 6)
    ack = client.post("/api/notifications/acknowledge")
    assert ack.status_code == 200
    assert ack.json()["acknowledged_count"] == 1

    notifs = client.get("/api/notifications").json()
    assert notifs["pending_count"] == 0
    assert len(notifs["acknowledged"]) == 1
    assert notifs["acknowledged"][0]["status"] == "ACKNOWLEDGED"


def test_concurrent_stock_deductions_never_go_negative(tmp_path: Path) -> None:
    conc_db = InventoryDatabase(
        engine="sqlite",
        sqlite_path=tmp_path / "concurrent.db",
        seed_demo_data=False,
    )
    conc_db.initialize()
    sup = conc_db.add_supplier("Concurrent Supply", "c@supply.com", None)
    prod = conc_db.add_product("Scanner", 10, 2, sup["supplier_id"])

    def try_deduct() -> bool:
        try:
            conc_db.update_stock(prod["product_id"], -2)
            return True
        except Exception:
            return False

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(lambda _: try_deduct(), range(10)))

    assert sum(1 for r in results if r) == 5
    assert conc_db.get_product(prod["product_id"])["quantity_in_stock"] == 0


def test_delete_unused_supplier_succeeds(client: TestClient) -> None:
    sup = client.post(
        "/api/suppliers",
        json={"supplier_name": "Temp Supplier", "contact_email": "temp@supplier.com"},
    ).json()
    res = client.delete(f"/api/suppliers/{sup['supplier_id']}")
    assert res.status_code == 204
    assert client.get("/api/suppliers").json() == []
