from fastapi import APIRouter, status
from app.db.database import db
from app.schemas.inventory import (
    ProductCreate,
    ProductOut,
    StockUpdateRequest,
    StockUpdateResponse,
)

router = APIRouter(prefix="/api/products", tags=["Products"])


@router.get("", response_model=list[ProductOut])
def get_products() -> list[dict]:
    """Option 1: View all products with supplier names and low-stock status."""
    return db.list_products()


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: int) -> dict:
    """Get a single product by ID."""
    return db.get_product(product_id)


@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate) -> dict:
    """Option 2: Add a new product with foreign-key validation against suppliers."""
    return db.add_product(
        product_name=payload.product_name,
        quantity_in_stock=payload.quantity_in_stock,
        reorder_level=payload.reorder_level,
        supplier_id=payload.supplier_id,
    )


@router.post("/{product_id}/stock", response_model=StockUpdateResponse)
def update_product_stock(product_id: int, payload: StockUpdateRequest) -> dict:
    """
    Option 3: Update product stock atomically (equivalent to update_stock_proc).
    Automatically fires database trigger trg_check_reorder if new stock <= reorder_level,
    and returns current PENDING reorder notifications.
    """
    return db.update_stock(product_id=product_id, quantity_change=payload.quantity_change)
