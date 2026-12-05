import type {
  AuthResponse,
  Dashboard,
  Expense,
  MensagemResposta,
  Mechanic,
  WorkOrder,
  WorkOrderStatus,
} from "./types";

let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

function mensagemDetalheErroApi(corpo: string, tipoConteudo: string | null): string | null {
  if (!corpo || !tipoConteudo?.includes("application/json")) {
    return null;
  }

  try {
    const resposta: unknown = JSON.parse(corpo);
    if (
      typeof resposta === "object"
      && resposta !== null
      && "detail" in resposta
      && typeof resposta.detail === "string"
    ) {
      return resposta.detail;
    }
  } catch (erro) {
    if (!(erro instanceof SyntaxError)) {
      throw erro;
    }
  }
  return null;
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

  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      ...init,
      headers,
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Não foi possível conectar ao servidor da Oficina Pro. Verifique se a API está online e tente novamente.",
      );
    }
    throw error;
  }

  if (!response.ok) {
    const corpo = await response.text();
    const detalhe = mensagemDetalheErroApi(corpo, response.headers.get("content-type"));
    if (response.status === 401 && requiresAuth && accessToken) {
      accessToken = null;
      window.dispatchEvent(new Event("auth-expired"));
    }
    throw new Error(detalhe ?? `A API respondeu ${response.status}: ${corpo || response.statusText}`);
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

export function solicitarRedefinicaoSenha(email: string): Promise<MensagemResposta> {
  return request<MensagemResposta>(
    "/auth/solicitar-redefinicao-senha",
    { method: "POST", body: JSON.stringify({ email }) },
    false,
  );
}

export function redefinirSenha(
  email: string,
  codigo: string,
  novaSenha: string,
): Promise<MensagemResposta> {
  return request<MensagemResposta>(
    "/auth/redefinir-senha",
    { method: "POST", body: JSON.stringify({ email, codigo, nova_senha: novaSenha }) },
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
