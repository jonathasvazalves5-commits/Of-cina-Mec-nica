import type { Dashboard, Expense, WorkOrder, WorkOrderStatus } from "./types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const details = await response.text();
    throw new Error(`A API respondeu ${response.status}: ${details || response.statusText}`);
  }

  return response.json() as Promise<T>;
}

export function getDashboard(): Promise<Dashboard> {
  return request<Dashboard>("/dashboard");
}

export function getWorkOrders(): Promise<WorkOrder[]> {
  return request<WorkOrder[]>("/work-orders?limit=20");
}

export function getExpenses(): Promise<Expense[]> {
  return request<Expense[]>("/expenses?limit=5");
}

export function createWorkOrder(
  input: Pick<
    WorkOrder,
    "customer_name" | "vehicle" | "description" | "amount_cents" | "cost_cents"
  >,
): Promise<WorkOrder> {
  return request<WorkOrder>("/work-orders", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function updateWorkOrderStatus(
  id: number,
  status: WorkOrderStatus,
): Promise<WorkOrder> {
  return request<WorkOrder>(`/work-orders/${id}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}
