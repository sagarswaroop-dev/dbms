from fastapi import APIRouter, Response, status
from app.db.database import db
from app.schemas.inventory import SupplierCreate, SupplierOut

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])


@router.get("", response_model=list[SupplierOut])
def get_suppliers() -> list[dict]:
    """Option 4: View Supplier Directory."""
    return db.list_suppliers()


@router.post("", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(payload: SupplierCreate) -> dict:
    """Option 5: Add New Supplier."""
    return db.add_supplier(
        supplier_name=payload.supplier_name,
        contact_email=payload.contact_email,
        phone_number=payload.phone_number,
    )


@router.delete("/{supplier_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplier(supplier_id: int) -> Response:
    """Delete a supplier (enforces foreign key constraint if child products exist)."""
    db.delete_supplier(supplier_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
