export interface Supplier {
  supplier_id: number;
  supplier_name: string;
  contact_email: string;
  phone_number: string | null;
  product_count: number;
}

export interface Product {
  product_id: number;
  product_name: string;
  quantity_in_stock: number;
  reorder_level: number;
  supplier_id: number | null;
  supplier_name: string;
  is_low_stock: boolean;
}

export interface ReorderNotification {
  notification_id: number;
  product_id: number | null;
  product_name: string | null;
  current_stock: number | null;
  reorder_level: number | null;
  created_at: string;
  status: "PENDING" | "ACKNOWLEDGED";
}

export interface NotificationsPayload {
  pending: ReorderNotification[];
  acknowledged: ReorderNotification[];
  pending_count: number;
}

export interface StockUpdateResponse {
  status_message: string;
  product: Product;
  pending_notifications: ReorderNotification[];
}

export interface HealthPayload {
  status: string;
  engine: string;
  trigger_active: boolean;
  suppliers_count: number;
  products_count: number;
  low_stock_count: number;
  pending_notifications_count: number;
}
