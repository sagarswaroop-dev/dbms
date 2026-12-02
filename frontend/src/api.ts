import type {
  HealthPayload,
  NotificationsPayload,
  Product,
  StockUpdateResponse,
  Supplier,
} from "./types";

const API_BASE = "/api";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  let data: unknown = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (data && typeof data === "object" && "detail" in data) {
      const detail = (data as { detail: unknown }).detail;
      if (typeof detail === "string") {
        message = detail;
      } else if (Array.isArray(detail) && detail.length > 0) {
        const first = detail[0] as { msg?: string };
        message = first?.msg || message;
      }
    }
    throw new ApiError(message, response.status);
  }

  return data as T;
}

export const api = {
  getHealth: () => request<HealthPayload>("/health"),

  getProducts: () => request<Product[]>("/products"),
  createProduct: (payload: {
    product_name: string;
    quantity_in_stock: number;
    reorder_level: number;
    supplier_id: number;
  }) =>
    request<Product>("/products", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateProductStock: (productId: number, quantityChange: number) =>
    request<StockUpdateResponse>(`/products/${productId}/stock`, {
      method: "POST",
      body: JSON.stringify({ quantity_change: quantityChange }),
    }),

  getSuppliers: () => request<Supplier[]>("/suppliers"),
  createSupplier: (payload: {
    supplier_name: string;
    contact_email: string;
    phone_number: string | null;
  }) =>
    request<Supplier>("/suppliers", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteSupplier: (supplierId: number) =>
    request<void>(`/suppliers/${supplierId}`, {
      method: "DELETE",
    }),

  getNotifications: () => request<NotificationsPayload>("/notifications"),
  acknowledgeAllNotifications: () =>
    request<{ acknowledged_count: number; message: string }>("/notifications/acknowledge", {
      method: "POST",
    }),
  acknowledgeNotification: (notificationId: number) =>
    request<{ acknowledged_count: number; message: string }>(
      `/notifications/${notificationId}/acknowledge`,
      { method: "POST" }
    ),
};
