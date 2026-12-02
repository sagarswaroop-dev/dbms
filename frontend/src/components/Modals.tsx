import React, { useEffect, useState } from "react";
import { X } from "lucide-react";
import type { Product, Supplier } from "../types";

interface AddProductModalProps {
  open: boolean;
  suppliers: Supplier[];
  onClose: () => void;
  onSubmit: (payload: {
    product_name: string;
    quantity_in_stock: number;
    reorder_level: number;
    supplier_id: number;
  }) => Promise<void>;
}

export const AddProductModal: React.FC<AddProductModalProps> = ({
  open,
  suppliers,
  onClose,
  onSubmit,
}) => {
  const [name, setName] = useState("");
  const [stock, setStock] = useState("10");
  const [reorderLevel, setReorderLevel] = useState("10");
  const [supplierId, setSupplierId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (open) {
      setName("");
      setStock("10");
      setReorderLevel("10");
      setSupplierId(suppliers[0] ? String(suppliers[0].supplier_id) : "");
      setError(null);
    }
  }, [open, suppliers]);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmedName = name.trim();
    const parsedStock = Number(stock);
    const parsedReorder = Number(reorderLevel);
    const parsedSupplier = Number(supplierId);

    if (!trimmedName) {
      setError("Product name is required.");
      return;
    }
    if (!Number.isInteger(parsedStock) || parsedStock < 0) {
      setError("Initial stock quantity must be a non-negative integer.");
      return;
    }
    if (!Number.isInteger(parsedReorder) || parsedReorder < 0) {
      setError("Reorder threshold level must be a non-negative integer.");
      return;
    }
    if (!Number.isInteger(parsedSupplier) || parsedSupplier <= 0) {
      setError("Please select a valid supplier.");
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit({
        product_name: trimmedName,
        quantity_in_stock: parsedStock,
        reorder_level: parsedReorder,
        supplier_id: parsedSupplier,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add product.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="add-product-title">
      <div className="modal-card">
        <div className="modal-header">
          <h3 id="add-product-title">Add New Product</h3>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close modal">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            {error && <div className="form-error">{error}</div>}

            {suppliers.length === 0 && (
              <div className="form-error">
                No suppliers found. Add a supplier first so foreign-key integrity is satisfied.
              </div>
            )}

            <div className="form-field">
              <label htmlFor="product-name">Product Name</label>
              <input
                id="product-name"
                type="text"
                className="form-input"
                placeholder="e.g., Wireless Mouse"
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={100}
                required
              />
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="initial-stock">Initial Stock Quantity</label>
                <input
                  id="initial-stock"
                  type="number"
                  min={0}
                  step={1}
                  className="form-input"
                  value={stock}
                  onChange={(e) => setStock(e.target.value)}
                  required
                />
              </div>

              <div className="form-field">
                <label htmlFor="reorder-level">Reorder Threshold Level</label>
                <input
                  id="reorder-level"
                  type="number"
                  min={0}
                  step={1}
                  className="form-input"
                  value={reorderLevel}
                  onChange={(e) => setReorderLevel(e.target.value)}
                  required
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="product-supplier">Supplier</label>
              <select
                id="product-supplier"
                className="form-input"
                value={supplierId}
                onChange={(e) => setSupplierId(e.target.value)}
                disabled={suppliers.length === 0}
                required
              >
                {suppliers.length === 0 ? (
                  <option value="">No suppliers available</option>
                ) : (
                  suppliers.map((s) => (
                    <option key={s.supplier_id} value={s.supplier_id}>
                      #{s.supplier_id} — {s.supplier_name}
                    </option>
                  ))
                )}
              </select>
            </div>
          </div>

          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting || suppliers.length === 0}
            >
              {submitting ? "Adding..." : "Add Product"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface AddSupplierModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (payload: {
    supplier_name: string;
    contact_email: string;
    phone_number: string | null;
  }) => Promise<void>;
}

export const AddSupplierModal: React.FC<AddSupplierModalProps> = ({
  open,
  onClose,
  onSubmit,
}) => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (open) {
      setName("");
      setEmail("");
      setPhone("");
      setError(null);
    }
  }, [open]);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmedName = name.trim();
    const trimmedEmail = email.trim();
    const trimmedPhone = phone.trim();

    if (!trimmedName) {
      setError("Supplier name is required.");
      return;
    }
    if (!trimmedEmail || !trimmedEmail.includes("@")) {
      setError("Please enter a valid contact email.");
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit({
        supplier_name: trimmedName,
        contact_email: trimmedEmail,
        phone_number: trimmedPhone || null,
      });
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add supplier.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="add-supplier-title">
      <div className="modal-card">
        <div className="modal-header">
          <h3 id="add-supplier-title">Add New Supplier</h3>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close modal">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            {error && <div className="form-error">{error}</div>}

            <div className="form-field">
              <label htmlFor="supplier-name">Supplier Name</label>
              <input
                id="supplier-name"
                type="text"
                className="form-input"
                placeholder="e.g., Global Logistics Inc."
                value={name}
                onChange={(e) => setName(e.target.value)}
                maxLength={100}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="supplier-email">Contact Email</label>
              <input
                id="supplier-email"
                type="email"
                className="form-input"
                placeholder="orders@supplier.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                maxLength={100}
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="supplier-phone">Phone Number (Optional)</label>
              <input
                id="supplier-phone"
                type="text"
                className="form-input"
                placeholder="+1-555-0142"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                maxLength={20}
              />
            </div>
          </div>

          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Adding..." : "Add Supplier"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

interface UpdateStockModalProps {
  product: Product | null;
  onClose: () => void;
  onSubmit: (productId: number, quantityChange: number) => Promise<void>;
}

export const UpdateStockModal: React.FC<UpdateStockModalProps> = ({
  product,
  onClose,
  onSubmit,
}) => {
  const [mode, setMode] = useState<"deduct" | "add">("deduct");
  const [amount, setAmount] = useState("1");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (product) {
      setMode("deduct");
      setAmount("1");
      setError(null);
    }
  }, [product]);

  if (!product) return null;

  const parsedAmount = Number(amount);
  const validPositiveInt = Number.isInteger(parsedAmount) && parsedAmount > 0;
  const delta = validPositiveInt ? (mode === "deduct" ? -parsedAmount : parsedAmount) : 0;
  const projectedStock = product.quantity_in_stock + delta;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (!validPositiveInt) {
      setError("Please enter a positive integer quantity.");
      return;
    }

    setSubmitting(true);
    try {
      await onSubmit(product.product_id, delta);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stock update failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="update-stock-title">
      <div className="modal-card">
        <div className="modal-header">
          <h3 id="update-stock-title">Update Product Stock</h3>
          <button type="button" className="icon-close" onClick={onClose} aria-label="Close modal">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            {error && <div className="form-error">{error}</div>}

            <div className="stock-preview-box">
              <div>
                <strong>{product.product_name}</strong>{" "}
                <span className="mono-id">(#{product.product_id})</span>
              </div>
              <div>
                Current Stock: <strong>{product.quantity_in_stock}</strong> | Reorder Threshold:{" "}
                <strong>{product.reorder_level}</strong>
              </div>
              {validPositiveInt && (
                <div>
                  Projected Stock:{" "}
                  <strong
                    style={{
                      color:
                        projectedStock < 0
                          ? "var(--danger)"
                          : projectedStock <= product.reorder_level
                          ? "var(--warning)"
                          : "var(--success)",
                    }}
                  >
                    {projectedStock}
                  </strong>
                  {projectedStock < 0 && " — Will roll back (insufficient stock)"}
                  {projectedStock >= 0 &&
                    projectedStock <= product.reorder_level &&
                    " — Will trigger reorder alert (trg_check_reorder)"}
                </div>
              )}
            </div>

            <div className="form-field">
              <label>Operation Type</label>
              <div className="mode-toggle">
                <button
                  type="button"
                  className={`mode-btn ${mode === "deduct" ? "selected-deduct" : ""}`}
                  onClick={() => setMode("deduct")}
                >
                  Deduct / Sale (−)
                </button>
                <button
                  type="button"
                  className={`mode-btn ${mode === "add" ? "selected-add" : ""}`}
                  onClick={() => setMode("add")}
                >
                  Restock / Add (+)
                </button>
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="stock-amount">Quantity</label>
              <input
                id="stock-amount"
                type="number"
                min={1}
                step={1}
                className="form-input"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="modal-footer">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? "Updating..." : "Execute Stock Update"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
