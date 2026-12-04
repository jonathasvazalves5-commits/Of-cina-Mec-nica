export type WorkOrderStatus = "open" | "in_progress" | "completed" | "cancelled";

export interface Mechanic {
  id: number;
  name: string;
}

export interface WorkOrder {
  id: number;
  mechanic_id: number | null;
  mechanic_name: string | null;
  customer_name: string;
  vehicle: string;
  description: string;
  status: WorkOrderStatus;
  amount_cents: number;
  cost_cents: number;
  opened_at: string;
}

export interface Expense {
  id: number;
  title: string;
  category: string;
  amount_cents: number;
  incurred_on: string;
}

export interface Dashboard {
  revenue_cents: number;
  expenses_cents: number;
  parts_cost_cents: number;
  profit_cents: number;
  receivables_cents: number;
  completed_orders: number;
}

export interface AuthResponse {
  access_token: string;
  token_type: "bearer";
}

export interface MensagemResposta {
  mensagem: string;
}
