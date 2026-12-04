import type {
  AuthResponse,
  Dashboard,
  Expense,
  Mechanic,
  WorkOrder,
  WorkOrderStatus,
} from "./types";

let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

async function request<T>(
  path: string,
  init?: RequestInit,
  requiresAuth = true,
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Content-Type", "application/json");
  if (requiresAuth && accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const response = await fetch(`/api/v1${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    const details = await response.text();
    if (response.status === 401 && requiresAuth && accessToken) {
      accessToken = null;
      window.dispatchEvent(new Event("auth-expired"));
    }
    throw new Error(`A API respondeu ${response.status}: ${details || response.statusText}`);
  }

  return response.json() as Promise<T>;
}

export function register(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>(
    "/auth/register",
    { method: "POST", body: JSON.stringify({ email, password }) },
    false,
  );
}

export function login(email: string, password: string): Promise<AuthResponse> {
  return request<AuthResponse>(
    "/auth/login",
    { method: "POST", body: JSON.stringify({ email, password }) },
    false,
  );
}

export function getDashboard(): Promise<Dashboard> {
  return request<Dashboard>("/dashboard");
}

export function getWorkOrders(): Promise<WorkOrder[]> {
  return request<WorkOrder[]>("/work-orders?limit=20");
}

export function getMechanics(): Promise<Mechanic[]> {
  return request<Mechanic[]>("/mechanics");
}

export function createMechanic(name: string): Promise<Mechanic> {
  return request<Mechanic>("/mechanics", {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function getExpenses(): Promise<Expense[]> {
  return request<Expense[]>("/expenses?limit=5");
}

export function createWorkOrder(
  input: Pick<
    WorkOrder,
    "customer_name" | "vehicle" | "description" | "amount_cents" | "cost_cents" | "mechanic_id"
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
