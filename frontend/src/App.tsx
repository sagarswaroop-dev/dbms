import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertTriangle,
  ArrowUpDown,
  Bell,
  Boxes,
  CheckCheck,
  CheckCircle2,
  Database,
  Package,
  Plus,
  Search,
  Trash2,
  Truck,
  X,
} from "lucide-react";
import { api } from "./api";
import { AddProductModal, AddSupplierModal, UpdateStockModal } from "./components/Modals";
import type { HealthPayload, NotificationsPayload, Product, Supplier } from "./types";

type ActiveTab = "inventory" | "suppliers" | "notifications";

interface ToastState {
  type: "success" | "warning" | "error";
  message: string;
}

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ActiveTab>("inventory");
  const [health, setHealth] = useState<HealthPayload | null>(null);
  const [products, setProducts] = useState<Product[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [notifications, setNotifications] = useState<NotificationsPayload>({
    pending: [],
    acknowledged: [],
    pending_count: 0,
  });
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<ToastState | null>(null);

  const [productSearch, setProductSearch] = useState("");
  const [lowStockOnly, setLowStockOnly] = useState(false);
  const [supplierSearch, setSupplierSearch] = useState("");

  const [showAddProduct, setShowAddProduct] = useState(false);
  const [showAddSupplier, setShowAddSupplier] = useState(false);
  const [stockTarget, setStockTarget] = useState<Product | null>(null);
  const [busyAction, setBusyAction] = useState(false);

  const loadAll = useCallback(async () => {
    try {
      const [h, p, s, n] = await Promise.all([
        api.getHealth(),
        api.getProducts(),
        api.getSuppliers(),
        api.getNotifications(),
      ]);
      setHealth(h);
      setProducts(p);
      setSuppliers(s);
      setNotifications(n);
    } catch (err) {
      setToast({
        type: "error",
        message: err instanceof Error ? err.message : "Failed to connect to Inventory API.",
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const filteredProducts = useMemo(() => {
    const q = productSearch.trim().toLowerCase();
    return products.filter((p) => {
      if (lowStockOnly && !p.is_low_stock) return false;
      if (!q) return true;
      return (
        p.product_name.toLowerCase().includes(q) ||
        p.supplier_name.toLowerCase().includes(q) ||
        String(p.product_id).includes(q)
      );
    });
  }, [products, productSearch, lowStockOnly]);

  const filteredSuppliers = useMemo(() => {
    const q = supplierSearch.trim().toLowerCase();
    return suppliers.filter((s) => {
      if (!q) return true;
      return (
        s.supplier_name.toLowerCase().includes(q) ||
        s.contact_email.toLowerCase().includes(q) ||
        (s.phone_number ?? "").toLowerCase().includes(q) ||
        String(s.supplier_id).includes(q)
      );
    });
  }, [suppliers, supplierSearch]);

  const handleAddProduct = async (payload: {
    product_name: string;
    quantity_in_stock: number;
    reorder_level: number;
    supplier_id: number;
  }) => {
    const created = await api.createProduct(payload);
    await loadAll();
    setToast({
      type: "success",
      message: `Product '${created.product_name}' added successfully.`,
    });
  };

  const handleAddSupplier = async (payload: {
    supplier_name: string;
    contact_email: string;
    phone_number: string | null;
  }) => {
    const created = await api.createSupplier(payload);
    await loadAll();
    setToast({
      type: "success",
      message: `Supplier '${created.supplier_name}' added successfully.`,
    });
  };

  const handleDeleteSupplier = async (supplier: Supplier) => {
    setBusyAction(true);
    try {
      await api.deleteSupplier(supplier.supplier_id);
      await loadAll();
      setToast({
        type: "success",
        message: `Supplier '${supplier.supplier_name}' removed.`,
      });
    } catch (err) {
      setToast({
        type: "error",
        message: err instanceof Error ? err.message : "Failed to delete supplier.",
      });
    } finally {
      setBusyAction(false);
    }
  };

  const handleUpdateStock = async (productId: number, quantityChange: number) => {
    const res = await api.updateProductStock(productId, quantityChange);
    await loadAll();

    const triggeredForThis = res.pending_notifications.some(
      (n) => n.product_id === productId && n.current_stock === res.product.quantity_in_stock
    );

    if (triggeredForThis || res.product.is_low_stock) {
      setToast({
        type: "warning",
        message: `${res.status_message} Reorder alert triggered for '${res.product.product_name}' (Stock: ${res.product.quantity_in_stock} <= Threshold: ${res.product.reorder_level}).`,
      });
    } else {
      setToast({
        type: "success",
        message: `${res.status_message} '${res.product.product_name}' stock is now ${res.product.quantity_in_stock}.`,
      });
    }
  };

  const handleAcknowledgeAll = async () => {
    setBusyAction(true);
    try {
      const res = await api.acknowledgeAllNotifications();
      await loadAll();
      setToast({
        type: "success",
        message: res.message,
      });
    } catch (err) {
      setToast({
        type: "error",
        message: err instanceof Error ? err.message : "Failed to acknowledge alerts.",
      });
    } finally {
      setBusyAction(false);
    }
  };

  const handleAcknowledgeOne = async (notificationId: number) => {
    setBusyAction(true);
    try {
      const res = await api.acknowledgeNotification(notificationId);
      await loadAll();
      setToast({
        type: "success",
        message: res.message,
      });
    } catch (err) {
      setToast({
        type: "error",
        message: err instanceof Error ? err.message : "Failed to acknowledge alert.",
      });
    } finally {
      setBusyAction(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-icon" aria-hidden="true">
              <Boxes size={22} />
            </div>
            <div>
              <h1 className="brand-title">Inventory Management System</h1>
              <p className="brand-subtitle">
                Atomic stock transactions &amp; trigger-driven reorder alerts
              </p>
            </div>
          </div>

          <div className="db-status-pill" title="Database Engine & Trigger Status">
            <span className={`status-dot ${health ? "" : "offline"}`} />
            <Database size={14} />
            <span>
              {health
                ? `${health.engine.toUpperCase()} Engine • trg_check_reorder Active`
                : "Connecting..."}
            </span>
          </div>
        </div>
      </header>

      <main className="main-container">
        {toast && (
          <div className={`toast-banner ${toast.type}`} role="status">
            <span>{toast.message}</span>
            <button
              type="button"
              className="icon-close"
              onClick={() => setToast(null)}
              aria-label="Dismiss notification"
            >
              <X size={16} />
            </button>
          </div>
        )}

        {/* KPI Summary Cards */}
        <section className="kpi-grid" aria-label="Inventory Summary">
          <div
            className="kpi-card clickable"
            onClick={() => {
              setLowStockOnly(false);
              setActiveTab("inventory");
            }}
          >
            <div>
              <div className="kpi-label">Total Products</div>
              <div className="kpi-value">{health?.products_count ?? products.length}</div>
              <div className="kpi-hint">Tracked SKUs in inventory</div>
            </div>
            <div className="kpi-icon blue">
              <Package size={18} />
            </div>
          </div>

          <div
            className="kpi-card clickable"
            onClick={() => {
              setLowStockOnly(true);
              setActiveTab("inventory");
            }}
          >
            <div>
              <div className="kpi-label">Low-Stock Items</div>
              <div className="kpi-value">{health?.low_stock_count ?? 0}</div>
              <div className="kpi-hint">At or below reorder threshold</div>
            </div>
            <div className="kpi-icon amber">
              <AlertTriangle size={18} />
            </div>
          </div>

          <div className="kpi-card clickable" onClick={() => setActiveTab("suppliers")}>
            <div>
              <div className="kpi-label">Suppliers</div>
              <div className="kpi-value">{health?.suppliers_count ?? suppliers.length}</div>
              <div className="kpi-hint">Verified vendor directory</div>
            </div>
            <div className="kpi-icon green">
              <Truck size={18} />
            </div>
          </div>

          <div className="kpi-card clickable" onClick={() => setActiveTab("notifications")}>
            <div>
              <div className="kpi-label">Pending Alerts</div>
              <div className="kpi-value">{notifications.pending_count}</div>
              <div className="kpi-hint">Auto-logged by DB trigger</div>
            </div>
            <div className="kpi-icon red">
              <Bell size={18} />
            </div>
          </div>
        </section>

        {/* Primary Navigation Tabs */}
        <nav className="nav-tabs" aria-label="Primary Sections">
          <button
            type="button"
            className={`nav-tab ${activeTab === "inventory" ? "active" : ""}`}
            onClick={() => setActiveTab("inventory")}
          >
            <Package size={16} />
            <span>Current Inventory</span>
          </button>

          <button
            type="button"
            className={`nav-tab ${activeTab === "suppliers" ? "active" : ""}`}
            onClick={() => setActiveTab("suppliers")}
          >
            <Truck size={16} />
            <span>Supplier Directory</span>
          </button>

          <button
            type="button"
            className={`nav-tab ${activeTab === "notifications" ? "active" : ""}`}
            onClick={() => setActiveTab("notifications")}
          >
            <Bell size={16} />
            <span>Reorder Notifications</span>
            {notifications.pending_count > 0 && (
              <span className="tab-badge">{notifications.pending_count}</span>
            )}
          </button>
        </nav>

        {/* Tab 1: Current Inventory */}
        {activeTab === "inventory" && (
          <section className="panel" aria-label="Current Inventory">
            <div className="panel-header">
              <div className="panel-title-group">
                <h2>Current Inventory</h2>
                <p>Monitor product stock levels, reorder thresholds, and run atomic updates</p>
              </div>

              <div className="toolbar-actions">
                <div className="search-box">
                  <Search size={15} />
                  <input
                    type="text"
                    className="search-input"
                    placeholder="Search products or suppliers..."
                    value={productSearch}
                    onChange={(e) => setProductSearch(e.target.value)}
                  />
                </div>

                <button
                  type="button"
                  className={`btn btn-secondary ${lowStockOnly ? "active-filter" : ""}`}
                  onClick={() => setLowStockOnly((v) => !v)}
                >
                  <AlertTriangle size={15} />
                  <span>{lowStockOnly ? "Showing Low Stock" : "Low Stock Only"}</span>
                </button>

                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setShowAddProduct(true)}
                >
                  <Plus size={16} />
                  <span>Add New Product</span>
                </button>
              </div>
            </div>

            {loading ? (
              <div className="empty-state">Loading inventory...</div>
            ) : filteredProducts.length === 0 ? (
              <div className="empty-state">
                <Package size={28} />
                <p>No products in inventory match the current filter.</p>
              </div>
            ) : (
              <>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Product Name</th>
                        <th>Stock</th>
                        <th>Reorder Lvl</th>
                        <th>Supplier</th>
                        <th>Status</th>
                        <th style={{ textAlign: "right" }}>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredProducts.map((p) => (
                        <tr key={p.product_id}>
                          <td className="mono-id">#{p.product_id}</td>
                          <td>
                            <strong>{p.product_name}</strong>
                          </td>
                          <td>
                            <span className={`stock-number ${p.is_low_stock ? "low" : ""}`}>
                              {p.quantity_in_stock}
                            </span>
                          </td>
                          <td>{p.reorder_level}</td>
                          <td>{p.supplier_name}</td>
                          <td>
                            {p.is_low_stock ? (
                              <span className="badge badge-danger">
                                <AlertTriangle size={12} /> Low Stock
                              </span>
                            ) : (
                              <span className="badge badge-success">
                                <CheckCircle2 size={12} /> Healthy
                              </span>
                            )}
                          </td>
                          <td style={{ textAlign: "right" }}>
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              onClick={() => setStockTarget(p)}
                            >
                              <ArrowUpDown size={14} />
                              <span>Update Stock</span>
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Responsive Mobile Cards */}
                <div className="mobile-cards">
                  {filteredProducts.map((p) => (
                    <div key={p.product_id} className="mobile-card">
                      <div className="mobile-card-top">
                        <div>
                          <div className="mono-id">#{p.product_id}</div>
                          <strong>{p.product_name}</strong>
                        </div>
                        {p.is_low_stock ? (
                          <span className="badge badge-danger">Low Stock</span>
                        ) : (
                          <span className="badge badge-success">Healthy</span>
                        )}
                      </div>

                      <div className="mobile-card-meta">
                        <div>
                          Stock:{" "}
                          <strong className={p.is_low_stock ? "stock-number low" : "stock-number"}>
                            {p.quantity_in_stock}
                          </strong>
                        </div>
                        <div>
                          Reorder Lvl: <strong>{p.reorder_level}</strong>
                        </div>
                        <div style={{ gridColumn: "1 / -1" }}>Supplier: {p.supplier_name}</div>
                      </div>

                      <div className="mobile-card-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => setStockTarget(p)}
                        >
                          <ArrowUpDown size={14} />
                          <span>Update Stock</span>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </section>
        )}

        {/* Tab 2: Supplier Directory */}
        {activeTab === "suppliers" && (
          <section className="panel" aria-label="Supplier Directory">
            <div className="panel-header">
              <div className="panel-title-group">
                <h2>Supplier Directory</h2>
                <p>Manage suppliers mapped to inventory products via foreign key integrity</p>
              </div>

              <div className="toolbar-actions">
                <div className="search-box">
                  <Search size={15} />
                  <input
                    type="text"
                    className="search-input"
                    placeholder="Search suppliers..."
                    value={supplierSearch}
                    onChange={(e) => setSupplierSearch(e.target.value)}
                  />
                </div>

                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={() => setShowAddSupplier(true)}
                >
                  <Plus size={16} />
                  <span>Add New Supplier</span>
                </button>
              </div>
            </div>

            {loading ? (
              <div className="empty-state">Loading suppliers...</div>
            ) : filteredSuppliers.length === 0 ? (
              <div className="empty-state">
                <Truck size={28} />
                <p>No suppliers found.</p>
              </div>
            ) : (
              <>
                <div className="table-wrap">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Phone</th>
                        <th>Linked Products</th>
                        <th style={{ textAlign: "right" }}>Action</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredSuppliers.map((s) => (
                        <tr key={s.supplier_id}>
                          <td className="mono-id">#{s.supplier_id}</td>
                          <td>
                            <strong>{s.supplier_name}</strong>
                          </td>
                          <td>{s.contact_email}</td>
                          <td>{s.phone_number || "—"}</td>
                          <td>
                            <span className="badge badge-neutral">{s.product_count} product(s)</span>
                          </td>
                          <td style={{ textAlign: "right" }}>
                            <button
                              type="button"
                              className="btn btn-danger-outline btn-sm"
                              disabled={busyAction}
                              onClick={() => void handleDeleteSupplier(s)}
                              title={
                                s.product_count > 0
                                  ? "Foreign key constraint: reassign or remove linked products first"
                                  : "Delete supplier"
                              }
                            >
                              <Trash2 size={14} />
                              <span>Delete</span>
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="mobile-cards">
                  {filteredSuppliers.map((s) => (
                    <div key={s.supplier_id} className="mobile-card">
                      <div className="mobile-card-top">
                        <div>
                          <div className="mono-id">#{s.supplier_id}</div>
                          <strong>{s.supplier_name}</strong>
                        </div>
                        <span className="badge badge-neutral">{s.product_count} product(s)</span>
                      </div>

                      <div className="mobile-card-meta">
                        <div style={{ gridColumn: "1 / -1" }}>Email: {s.contact_email}</div>
                        <div style={{ gridColumn: "1 / -1" }}>
                          Phone: {s.phone_number || "—"}
                        </div>
                      </div>

                      <div className="mobile-card-actions">
                        <button
                          type="button"
                          className="btn btn-danger-outline btn-sm"
                          disabled={busyAction}
                          onClick={() => void handleDeleteSupplier(s)}
                        >
                          <Trash2 size={14} />
                          <span>Delete</span>
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </section>
        )}

        {/* Tab 3: Reorder Notifications */}
        {activeTab === "notifications" && (
          <section className="panel" aria-label="Real-Time Reorder Notifications">
            <div className="panel-header">
              <div className="panel-title-group">
                <h2>Real-Time Reorder Notifications</h2>
                <p>
                  Automatically generated by database trigger <code>trg_check_reorder</code> when
                  stock reaches or falls below threshold
                </p>
              </div>

              <div className="toolbar-actions">
                <button
                  type="button"
                  className="btn btn-success"
                  disabled={busyAction || notifications.pending_count === 0}
                  onClick={() => void handleAcknowledgeAll()}
                >
                  <CheckCheck size={16} />
                  <span>Acknowledge All Pending ({notifications.pending_count})</span>
                </button>
              </div>
            </div>

            <div className="info-banner">
              <Database size={16} />
              <span>
                Alerts are logged autonomously inside the database on{" "}
                <code>AFTER UPDATE OF quantity_in_stock</code> whenever{" "}
                <code>stock &lt;= reorder_level</code>.
              </span>
            </div>

            <div className="section-subhead">
              <span>Pending Alerts ({notifications.pending.length})</span>
            </div>

            {notifications.pending.length === 0 ? (
              <div className="empty-state">
                <CheckCircle2 size={28} />
                <p>No new reorder notifications. All stock levels normal.</p>
              </div>
            ) : (
              <div className="alert-list">
                {notifications.pending.map((alert) => (
                  <div key={alert.notification_id} className="alert-item pending">
                    <div className="alert-main">
                      <div className="alert-title">
                        <span className="mono-id">Alert #{alert.notification_id}</span>
                        <span>{alert.product_name}</span>
                        <span className="badge badge-danger">PENDING</span>
                      </div>
                      <div className="alert-details">
                        Current Stock: <strong>{alert.current_stock}</strong> (Threshold:{" "}
                        <strong>{alert.reorder_level}</strong>) • Logged: {alert.created_at}
                      </div>
                    </div>

                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      disabled={busyAction}
                      onClick={() => void handleAcknowledgeOne(alert.notification_id)}
                    >
                      <CheckCheck size={14} />
                      <span>Acknowledge</span>
                    </button>
                  </div>
                ))}
              </div>
            )}

            <div className="section-subhead">
              <span>Acknowledged History ({notifications.acknowledged.length})</span>
            </div>

            {notifications.acknowledged.length === 0 ? (
              <div className="empty-state" style={{ paddingTop: "1rem", paddingBottom: "2rem" }}>
                <p>No acknowledged alerts recorded yet.</p>
              </div>
            ) : (
              <div className="alert-list">
                {notifications.acknowledged.map((alert) => (
                  <div key={alert.notification_id} className="alert-item acknowledged">
                    <div className="alert-main">
                      <div className="alert-title">
                        <span className="mono-id">Alert #{alert.notification_id}</span>
                        <span>{alert.product_name}</span>
                        <span className="badge badge-neutral">ACKNOWLEDGED</span>
                      </div>
                      <div className="alert-details">
                        Stock at Trigger: <strong>{alert.current_stock}</strong> (Threshold:{" "}
                        <strong>{alert.reorder_level}</strong>) • Logged: {alert.created_at}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </main>

      <AddProductModal
        open={showAddProduct}
        suppliers={suppliers}
        onClose={() => setShowAddProduct(false)}
        onSubmit={handleAddProduct}
      />

      <AddSupplierModal
        open={showAddSupplier}
        onClose={() => setShowAddSupplier(false)}
        onSubmit={handleAddSupplier}
      />

      <UpdateStockModal
        product={stockTarget}
        onClose={() => setStockTarget(null)}
        onSubmit={handleUpdateStock}
      />
    </div>
  );
};

export default App;
