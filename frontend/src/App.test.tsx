import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import App from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState({}, "", "/");
});

describe("authentication", () => {
  it("requires sign-in before requesting workshop data", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    expect(screen.getByRole("heading", { name: "Crie sua conta" })).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("navigates between workshop pages and preserves mechanic assignment", async () => {
    const responses: Record<string, unknown> = {
      "/api/v1/auth/register": { access_token: "test-token", token_type: "bearer" },
      "/api/v1/dashboard": {
        revenue_cents: 0,
        expenses_cents: 0,
        parts_cost_cents: 0,
        profit_cents: 0,
        receivables_cents: 0,
        completed_orders: 0,
      },
      "/api/v1/work-orders?limit=20": [{
        id: 1,
        mechanic_id: 7,
        mechanic_name: "João Silva",
        customer_name: "Ana Costa",
        vehicle: "Hatch 2020",
        description: "Revisão do sistema de freios",
        status: "open",
        amount_cents: 100_000,
        cost_cents: 25_000,
        opened_at: "2026-12-03T12:00:00Z",
      }],
      "/api/v1/mechanics": [{ id: 7, name: "João Silva" }],
      "/api/v1/expenses?limit=5": [],
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const body = responses[String(input)] ?? {};
      return new Response(JSON.stringify(body), {
        status: String(input).endsWith("/auth/register") ? 201 : 200,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: "workshop@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Senha"), {
      target: { value: "secure-password-123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Criar conta" }));

    expect(await screen.findByRole(
      "heading",
      { name: "Bom trabalho. Vamos acompanhar os resultados?" },
    )).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Mecânicos" }));
    expect(screen.getByRole("heading", { name: "Mecânicos" })).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Ordens" }));
    expect(screen.getByRole("heading", { name: "Ordens de serviço" })).toBeTruthy();
    expect(screen.getByRole("option", { name: "João Silva" })).toBeTruthy();
    expect(screen.getByText("Mecânico: João Silva")).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Despesas" }));
    expect(screen.getByRole("heading", { name: "Despesas recentes" })).toBeTruthy();
  });

  it("allows the user to show and hide the password while typing", () => {
    render(<App />);
    const senha = screen.getByLabelText("Senha");

    expect(senha.getAttribute("type")).toBe("password");
    fireEvent.click(screen.getByRole("button", { name: "Mostrar senha" }));
    expect(senha.getAttribute("type")).toBe("text");
    fireEvent.click(screen.getByRole("button", { name: "Ocultar senha" }));
    expect(senha.getAttribute("type")).toBe("password");
  });

  it("requests a recovery code and resets the password in the app", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const isReset = String(input).endsWith("/auth/redefinir-senha");
      return new Response(JSON.stringify({
        mensagem: isReset
          ? "Senha redefinida com sucesso. Faça login novamente."
          : "Se houver uma conta com esse e-mail, enviaremos um código de recuperação.",
      }), {
        status: isReset ? 200 : 202,
        headers: { "Content-Type": "application/json" },
      });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    fireEvent.click(await screen.findByRole("button", { name: "Esqueci a senha" }));
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: "oficina@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar código" }));

    expect(await screen.findByText(/Se houver uma conta com esse e-mail/)).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/auth/solicitar-redefinicao-senha",
      expect.objectContaining({ method: "POST" }),
    );

    fireEvent.change(screen.getByLabelText("Código de recuperação"), {
      target: { value: "12345678" },
    });
    fireEvent.change(screen.getByLabelText("Nova senha"), {
      target: { value: "senha-nova-segura-123" },
    });
    fireEvent.change(screen.getByLabelText("Confirme a nova senha"), {
      target: { value: "senha-nova-segura-123" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Salvar nova senha" }));

    expect(await screen.findByText("Senha alterada. Entre com sua nova senha.")).toBeTruthy();
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/v1/auth/redefinir-senha",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          email: "oficina@example.com",
          codigo: "12345678",
          nova_senha: "senha-nova-segura-123",
        }),
      }),
    );
  });

  it("returns from password recovery to sign-in", () => {
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    fireEvent.click(screen.getByRole("button", { name: "Esqueci a senha" }));
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));

    expect(screen.getByLabelText("Senha")).toBeTruthy();
  });

  it("shows a readable API error when password recovery is not configured", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({
      detail: "A recuperação de senha ainda não está configurada.",
    }), {
      status: 503,
      headers: { "Content-Type": "application/json" },
    }));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    fireEvent.click(screen.getByRole("button", { name: "Esqueci a senha" }));
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: "oficina@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar código" }));

    expect(await screen.findByText("A recuperação de senha ainda não está configurada.")).toBeTruthy();
  });

  it("explains when the API cannot be reached during password recovery", async () => {
    const fetchMock = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    fireEvent.click(screen.getByRole("button", { name: "Esqueci a senha" }));
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: "oficina@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar código" }));

    expect(await screen.findByText(
      "Não foi possível conectar ao servidor da Oficina Pro. Verifique se a API está online e tente novamente.",
    )).toBeTruthy();
  });

  it("allows requesting another code from the reset form", async () => {
    const fetchMock = vi.fn(async () => new Response(JSON.stringify({
      mensagem: "Se houver uma conta com esse e-mail, enviaremos um código.",
    }), {
      status: 202,
      headers: { "Content-Type": "application/json" },
    }));
    vi.stubGlobal("fetch", fetchMock);
    render(<App />);

    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    fireEvent.click(screen.getByRole("button", { name: "Esqueci a senha" }));
    fireEvent.change(screen.getByLabelText("E-mail"), {
      target: { value: "oficina@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Enviar código" }));
    fireEvent.click(await screen.findByRole("button", { name: "Enviar outro código" }));

    expect(screen.getByRole("button", { name: "Enviar código" })).toBeTruthy();
    expect(screen.getByLabelText("E-mail").getAttribute("readOnly")).toBe(null);
  });
});
