import { useCallback, useEffect, useState, type FormEvent } from "react";

import {
  createWorkOrder,
  createMechanic,
  getDashboard,
  getExpenses,
  getMechanics,
  getWorkOrders,
  login,
  redefinirSenha,
  register,
  solicitarRedefinicaoSenha,
  setAccessToken,
  updateWorkOrderStatus,
} from "./api";
import { formatBRL, parseMoneyToCents } from "./lib/format";
import type { Dashboard, Expense, Mechanic, WorkOrder, WorkOrderStatus } from "./types";

type ModoAutenticacao = "cadastro" | "entrar" | "recuperacao" | "redefinicao";
type PaginaOficina = "resumo" | "ordens" | "mecanicos" | "despesas";

const paginasOficina: { id: PaginaOficina; label: string }[] = [
  { id: "resumo", label: "Resumo" },
  { id: "ordens", label: "Ordens" },
  { id: "mecanicos", label: "Mecânicos" },
  { id: "despesas", label: "Despesas" },
];

const detalhesPagina: Record<
  PaginaOficina,
  { eyebrow: string; title: string; description: string }
> = {
  resumo: {
    eyebrow: "VISÃO GERAL",
    title: "Bom trabalho. Vamos acompanhar os resultados?",
    description: "Ordens de serviço, despesas e saúde financeira em um só lugar.",
  },
  ordens: {
    eyebrow: "SERVIÇOS DA OFICINA",
    title: "Acompanhe cada ordem de serviço",
    description: "Registre novos atendimentos e acompanhe o andamento dos serviços.",
  },
  mecanicos: {
    eyebrow: "EQUIPE DA OFICINA",
    title: "Conheça os profissionais da equipe",
    description: "Cadastre os mecânicos e organize as responsabilidades da oficina.",
  },
  despesas: {
    eyebrow: "CONTROLE FINANCEIRO",
    title: "Acompanhe os custos da oficina",
    description: "Consulte as despesas registradas para manter as contas em dia.",
  },
};

const statusLabels: Record<WorkOrderStatus, string> = {
  open: "Aberta",
  in_progress: "Em andamento",
  completed: "Concluída",
  cancelled: "Cancelada",
};

interface WorkOrderForm {
  customer_name: string;
  vehicle: string;
  description: string;
  amount: string;
  cost: string;
  mechanic_id: string;
}

const emptyForm: WorkOrderForm = {
  customer_name: "",
  vehicle: "",
  description: "",
  amount: "",
  cost: "",
  mechanic_id: "",
};

function errorText(error: unknown): string {
  return error instanceof Error ? error.message : "Ocorreu um erro inesperado.";
}

export default function App() {
  const [accessTokenState, setAccessTokenState] = useState<string | null>(null);
  const [paginaAtiva, setPaginaAtiva] = useState<PaginaOficina>("resumo");
  const [modoAutenticacao, setModoAutenticacao] = useState<ModoAutenticacao>("cadastro");
  const [emailAutenticacao, setEmailAutenticacao] = useState("");
  const [carregandoAutenticacao, setCarregandoAutenticacao] = useState(false);
  const [erroAutenticacao, setErroAutenticacao] = useState("");
  const [mensagemAutenticacao, setMensagemAutenticacao] = useState("");
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [mechanics, setMechanics] = useState<Mechanic[]>([]);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [form, setForm] = useState(emptyForm);
  const [mechanicName, setMechanicName] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savingMechanic, setSavingMechanic] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setError("");
    try {
      const [nextDashboard, nextWorkOrders, nextMechanics, nextExpenses] = await Promise.all([
        getDashboard(),
        getWorkOrders(),
        getMechanics(),
        getExpenses(),
      ]);
      setDashboard(nextDashboard);
      setWorkOrders(nextWorkOrders);
      setMechanics(nextMechanics);
      setExpenses(nextExpenses);
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const handleAuthExpired = () => {
      setAccessToken(null);
      setAccessTokenState(null);
      setModoAutenticacao("entrar");
      setErroAutenticacao("Sua sessão expirou. Entre novamente para continuar.");
      setDashboard(null);
      setWorkOrders([]);
      setMechanics([]);
      setExpenses([]);
      setError("");
    };
    window.addEventListener("auth-expired", handleAuthExpired);
    return () => window.removeEventListener("auth-expired", handleAuthExpired);
  }, []);

  useEffect(() => {
    if (!accessTokenState) {
      setLoading(false);
      return;
    }
    setLoading(true);
    void refresh();
  }, [accessTokenState, refresh]);

  async function enviarFormularioAutenticacao(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErroAutenticacao("");
    setMensagemAutenticacao("");
    const formData = new FormData(event.currentTarget);
    const email = String(formData.get("email") ?? "").trim();
    const password = String(formData.get("password") ?? "");
    const confirmacaoSenha = String(formData.get("confirmPassword") ?? "");
    const codigo = String(formData.get("codigo") ?? "").trim();

    if (modoAutenticacao === "redefinicao" && password !== confirmacaoSenha) {
      setErroAutenticacao("As senhas informadas não coincidem.");
      return;
    }

    setCarregandoAutenticacao(true);
    try {
      if (modoAutenticacao === "recuperacao") {
        await solicitarRedefinicaoSenha(email);
        setEmailAutenticacao(email);
        setMensagemAutenticacao(
          "Se houver uma conta com esse e-mail, enviaremos um código. Confira também a caixa de spam.",
        );
        setModoAutenticacao("redefinicao");
      } else if (modoAutenticacao === "redefinicao") {
        await redefinirSenha(email, codigo, password);
        setModoAutenticacao("entrar");
        setMensagemAutenticacao("Senha alterada. Entre com sua nova senha.");
      } else {
        const response = modoAutenticacao === "cadastro"
          ? await register(email, password)
          : await login(email, password);
        setEmailAutenticacao(email);
        setAccessToken(response.access_token);
        setAccessTokenState(response.access_token);
      }
    } catch (requestError) {
      setErroAutenticacao(errorText(requestError));
    } finally {
      setCarregandoAutenticacao(false);
    }
  }

  function logout() {
    setAccessToken(null);
    setAccessTokenState(null);
    setDashboard(null);
    setWorkOrders([]);
    setMechanics([]);
    setExpenses([]);
    setModoAutenticacao("entrar");
    setErroAutenticacao("");
    setMensagemAutenticacao("");
    setError("");
  }

  async function submitWorkOrder(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      await createWorkOrder({
        customer_name: form.customer_name.trim(),
        vehicle: form.vehicle.trim(),
        description: form.description.trim(),
        amount_cents: parseMoneyToCents(form.amount),
        cost_cents: form.cost.trim() ? parseMoneyToCents(form.cost) : 0,
        mechanic_id: form.mechanic_id ? Number(form.mechanic_id) : null,
      });
      setForm(emptyForm);
      await refresh();
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSaving(false);
    }
  }

  async function submitMechanic(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSavingMechanic(true);
    try {
      await createMechanic(mechanicName.trim());
      setMechanicName("");
      await refresh();
    } catch (requestError) {
      setError(errorText(requestError));
    } finally {
      setSavingMechanic(false);
    }
  }

  async function advanceStatus(order: WorkOrder) {
    const nextStatus: Partial<Record<WorkOrderStatus, WorkOrderStatus>> = {
      open: "in_progress",
      in_progress: "completed",
    };
    const status = nextStatus[order.status];
    if (!status) {
      setError("Esta ordem não pode avançar para outro status.");
      return;
    }

    setError("");
    try {
      await updateWorkOrderStatus(order.id, status);
      await refresh();
    } catch (requestError) {
      setError(errorText(requestError));
    }
  }

  if (!accessTokenState) {
    return (
      <AuthPage
        mode={modoAutenticacao}
        loading={carregandoAutenticacao}
        error={erroAutenticacao}
        message={mensagemAutenticacao}
        email={emailAutenticacao}
        onEmailChange={setEmailAutenticacao}
        onSubmit={enviarFormularioAutenticacao}
        onModeChange={(modo) => {
          setModoAutenticacao(modo);
          setErroAutenticacao("");
          setMensagemAutenticacao("");
        }}
      />
    );
  }

  const conteudoPagina = detalhesPagina[paginaAtiva];

  return (
    <main className={`app-shell dashboard-app page-${paginaAtiva}`}>
      <header className="topbar">
        <a className="brand" href="/" aria-label="Oficina Pro início">
          <span className="brand-mark">OP</span>
          <span>Oficina<span className="brand-light">Pro</span></span>
        </a>
        <div className="topbar-right">
          <span className="live-dot" />
          <span>Gestão da oficina</span>
          <button
            type="button"
            className="button button-secondary logout-button"
            onClick={logout}
          >
            Sair
          </button>
        </div>
      </header>

      <nav className="app-navigation" aria-label="Páginas da oficina">
        {paginasOficina.map((pagina) => (
          <button
            key={pagina.id}
            type="button"
            aria-current={paginaAtiva === pagina.id ? "page" : undefined}
            onClick={() => setPaginaAtiva(pagina.id)}
          >
            {pagina.label}
          </button>
        ))}
      </nav>

      <div className="page-content">
        <section className="page-heading dashboard-hero">
          <div>
            <p className="eyebrow">
              {paginaAtiva === "resumo"
                ? `${conteudoPagina.eyebrow} · ${new Date().toLocaleDateString("pt-BR", { month: "long", year: "numeric" })}`
                : conteudoPagina.eyebrow}
            </p>
            <h1>{conteudoPagina.title}</h1>
            <p className="subheading">{conteudoPagina.description}</p>
            {paginaAtiva === "resumo" && (
              <div className="era-tags" aria-label="Veículos de diferentes gerações">
                <span>1990 · BMW 730i</span>
                <span>2010 · BMW 535i</span>
                <span>2021 · Porsche 911 GT3</span>
                <span>2024 · Tesla Model 3</span>
              </div>
            )}
          </div>
          <button className="button button-secondary" onClick={() => void refresh()} disabled={loading}>
            Atualizar dados
          </button>
        </section>

        {error && (
          <div className="notice notice-error" role="alert">
            <strong>Não foi possível concluir a operação.</strong>
            <span>{error}</span>
          </div>
        )}

        {loading ? (
          <div className="loading-panel" role="status">Carregando dados da oficina…</div>
        ) : (
          <>
            {paginaAtiva === "resumo" && (
              <section className="metrics-grid" aria-label="Indicadores do mês">
                <MetricCard
                  label="Receita concluída"
                  value={dashboard ? formatBRL(dashboard.revenue_cents) : "—"}
                  hint={`${dashboard?.completed_orders ?? 0} serviços concluídos`}
                  accent="green"
                />
                <MetricCard
                  label="Lucro líquido"
                  value={dashboard ? formatBRL(dashboard.profit_cents) : "—"}
                  hint="Receita menos peças e despesas operacionais"
                  accent="blue"
                />
                <MetricCard
                  label="A receber"
                  value={dashboard ? formatBRL(dashboard.receivables_cents) : "—"}
                  hint="Ordens abertas ou em andamento"
                  accent="amber"
                />
                <MetricCard
                  label="Despesas operacionais"
                  value={dashboard ? formatBRL(dashboard.expenses_cents) : "—"}
                  hint={`${expenses.length} recentes · peças ${formatBRL(dashboard?.parts_cost_cents ?? 0)}`}
                  accent="red"
                />
              </section>
            )}

            {paginaAtiva === "ordens" && (
              <section className="content-grid">
                <div className="panel orders-panel">
                  <div className="panel-heading">
                    <div>
                      <p className="eyebrow">ACOMPANHAMENTO</p>
                      <h2>Ordens de serviço</h2>
                    </div>
                    <span className="count-pill">{workOrders.length} recentes</span>
                  </div>
                  {workOrders.length === 0 ? (
                    <div className="empty-state">
                      <span className="empty-icon">+</span>
                      <strong>Nenhuma ordem cadastrada</strong>
                      <p>Cadastre a primeira ordem usando o formulário ao lado.</p>
                    </div>
                  ) : (
                    <div className="orders-list">
                      {workOrders.map((order) => (
                        <article className="order-row" key={order.id}>
                          <div className="order-icon">{order.vehicle.slice(0, 1).toUpperCase()}</div>
                          <div className="order-main">
                            <strong>{order.customer_name}</strong>
                            <span>{order.vehicle} · {order.description}</span>
                            <small className="order-mechanic">
                              Mecânico: {order.mechanic_name ?? "Não atribuído"}
                            </small>
                          </div>
                          <div className="order-side">
                            <strong>{formatBRL(order.amount_cents)}</strong>
                            <span className={`status status-${order.status}`}>
                              {statusLabels[order.status]}
                            </span>
                          </div>
                          {(order.status === "open" || order.status === "in_progress") && (
                            <button
                              className="icon-button"
                              aria-label={`Avançar status de ${order.customer_name}`}
                              onClick={() => void advanceStatus(order)}
                              title="Avançar status"
                            >
                              →
                            </button>
                          )}
                        </article>
                      ))}
                    </div>
                  )}
                </div>

                <aside className="panel form-panel">
                  <div className="panel-heading">
                    <div>
                      <p className="eyebrow">NOVO REGISTRO</p>
                      <h2>Adicionar serviço</h2>
                    </div>
                  </div>
                  <form className="service-form" onSubmit={(event) => void submitWorkOrder(event)}>
                    <label>
                      Cliente
                      <input
                        required
                        minLength={2}
                        maxLength={120}
                        value={form.customer_name}
                        onChange={(event) => setForm({ ...form, customer_name: event.target.value })}
                        placeholder="Nome do cliente"
                      />
                    </label>
                    <label>
                      Veículo
                      <input
                        required
                        minLength={2}
                        maxLength={120}
                        value={form.vehicle}
                        onChange={(event) => setForm({ ...form, vehicle: event.target.value })}
                        placeholder="Modelo e ano"
                      />
                    </label>
                    <label>
                      Serviço
                      <input
                        required
                        minLength={5}
                        maxLength={2000}
                        value={form.description}
                        onChange={(event) => setForm({ ...form, description: event.target.value })}
                        placeholder="Ex.: revisão do sistema de freios"
                      />
                    </label>
                    <label>
                      Mecânico responsável
                      <select
                        value={form.mechanic_id}
                        onChange={(event) => setForm({ ...form, mechanic_id: event.target.value })}
                      >
                        <option value="">Não atribuído</option>
                        {mechanics.map((mechanic) => (
                          <option key={mechanic.id} value={mechanic.id}>{mechanic.name}</option>
                        ))}
                      </select>
                      {mechanics.length === 0 && (
                        <small className="field-hint">Cadastre os mecânicos da equipe abaixo.</small>
                      )}
                    </label>
                    <div className="form-row">
                      <label>
                        Valor cobrado (R$)
                        <input
                          required
                          inputMode="decimal"
                          value={form.amount}
                          onChange={(event) => setForm({ ...form, amount: event.target.value })}
                          placeholder="0,00"
                        />
                      </label>
                      <label>
                        Custo de peças (R$)
                        <input
                          inputMode="decimal"
                          value={form.cost}
                          onChange={(event) => setForm({ ...form, cost: event.target.value })}
                          placeholder="0,00"
                        />
                      </label>
                    </div>
                    <button className="button button-primary" type="submit" disabled={saving}>
                      {saving ? "Salvando…" : "Cadastrar ordem"}
                    </button>
                  </form>
                </aside>
              </section>
            )}

            {paginaAtiva === "mecanicos" && (
              <section className="panel mechanics-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">EQUIPE DA OFICINA</p>
                    <h2>Mecânicos</h2>
                  </div>
                  <span className="count-pill">{mechanics.length} cadastrados</span>
                </div>
                <div className="mechanics-content">
                  <form className="mechanic-form" onSubmit={(event) => void submitMechanic(event)}>
                    <label>
                      Nome do profissional
                      <input
                        required
                        minLength={2}
                        maxLength={120}
                        value={mechanicName}
                        onChange={(event) => setMechanicName(event.target.value)}
                        placeholder="Nome do mecânico"
                      />
                    </label>
                    <button className="button button-primary" type="submit" disabled={savingMechanic}>
                      {savingMechanic ? "Salvando…" : "Adicionar mecânico"}
                    </button>
                  </form>
                  {mechanics.length === 0 ? (
                    <p className="muted mechanics-empty">Cadastre os profissionais para poder atribuí-los às ordens.</p>
                  ) : (
                    <ul className="mechanic-list">
                      {mechanics.map((mechanic) => (
                        <li key={mechanic.id}>
                          <span className="mechanic-avatar">{mechanic.name.slice(0, 1).toUpperCase()}</span>
                          <strong>{mechanic.name}</strong>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </section>
            )}

            {paginaAtiva === "despesas" && (
              <section className="panel expenses-panel">
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">CONTROLE DE CUSTOS</p>
                    <h2>Despesas recentes</h2>
                  </div>
                </div>
                {expenses.length === 0 ? (
                  <p className="muted">Nenhuma despesa registrada neste período.</p>
                ) : (
                  <div className="expenses-list">
                    {expenses.map((expense) => (
                      <div className="expense-row" key={expense.id}>
                        <span className="expense-mark">↘</span>
                        <span className="expense-title">{expense.title}<small>{expense.category}</small></span>
                        <time dateTime={expense.incurred_on}>
                          {new Date(`${expense.incurred_on}T12:00:00`).toLocaleDateString("pt-BR")}
                        </time>
                        <strong>{formatBRL(expense.amount_cents)}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}
          </>
        )}
        <footer className="footer">Oficina Pro <span>·</span> Dados armazenados no seu PostgreSQL</footer>
        <CreditosImagens />
      </div>
    </main>
  );
}

interface AuthPageProps {
  mode: ModoAutenticacao;
  loading: boolean;
  error: string;
  message: string;
  email: string;
  onEmailChange: (email: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onModeChange: (mode: ModoAutenticacao) => void;
}

function AuthPage({
  mode,
  loading,
  error,
  message,
  email,
  onEmailChange,
  onSubmit,
  onModeChange,
}: AuthPageProps) {
  const isRegistering = mode === "cadastro";
  const isLoggingIn = mode === "entrar";
  const isRecovering = mode === "recuperacao";
  const isResetting = mode === "redefinicao";

  return (
    <main className={`app-shell auth-shell auth-${mode}`}>
      <header className="topbar">
        <a className="brand" href="/" aria-label="Oficina Pro início">
          <span className="brand-mark">OP</span>
          <span>Oficina<span className="brand-light">Pro</span></span>
        </a>
        <span className="auth-topbar-label">Gestão segura para sua oficina</span>
      </header>
      <section className="auth-card">
        <p className="eyebrow">OFICINA PRO · ACESSO SEGURO</p>
        <h1>
          {isRegistering
            ? "Crie sua conta"
            : isLoggingIn
              ? "Acesse sua oficina"
              : isRecovering
                ? "Recuperar senha"
                : "Redefinir senha"}
        </h1>
        <p className="auth-description">
          {isRecovering
            ? "Informe o e-mail da conta. Vamos enviar um código para você trocar a senha aqui mesmo."
            : isResetting
              ? "Digite o código de 8 dígitos enviado ao seu e-mail e escolha uma nova senha."
              : "Seus registros ficam privados e separados dos dados de outras contas."}
        </p>
        {error && <div className="notice notice-error" role="alert">{error}</div>}
        {message && <div className="notice notice-success" role="status">{message}</div>}
        <form className="service-form" onSubmit={onSubmit}>
          <label>
            {isResetting ? "E-mail da conta" : "E-mail"}
            <input
              required
              type="email"
              name="email"
              autoComplete="email"
              maxLength={254}
              value={email}
              readOnly={isResetting}
              onChange={(event) => onEmailChange(event.target.value)}
              placeholder="voce@exemplo.com"
            />
          </label>
          {isResetting && (
            <label>
              Código de recuperação
              <input
                required
                type="text"
                name="codigo"
                autoComplete="one-time-code"
                inputMode="numeric"
                minLength={8}
                maxLength={8}
                pattern="[0-9]{8}"
                placeholder="8 dígitos"
              />
            </label>
          )}
          {(isRegistering || isLoggingIn) && (
            <>
              <CampoSenha
                label="Senha"
                name="password"
                autoComplete={isRegistering ? "new-password" : "current-password"}
                minLength={isRegistering ? 12 : 1}
                placeholder={isRegistering ? "Mínimo de 12 caracteres" : "Sua senha"}
              />
              {isLoggingIn && (
                <button
                  type="button"
                  className="auth-link"
                  onClick={() => onModeChange("recuperacao")}
                >
                  Esqueci a senha
                </button>
              )}
            </>
          )}
          {isResetting && (
            <>
              <button
                type="button"
                className="auth-link"
                onClick={() => onModeChange("recuperacao")}
              >
                Enviar outro código
              </button>
              <CampoSenha
                label="Nova senha"
                name="password"
                autoComplete="new-password"
                minLength={12}
                placeholder="Mínimo de 12 caracteres"
              />
              <CampoSenha
                label="Confirme a nova senha"
                name="confirmPassword"
                autoComplete="new-password"
                minLength={12}
                placeholder="Digite novamente a nova senha"
              />
            </>
          )}
          <button className="button button-primary" type="submit" disabled={loading}>
            {loading ? "Aguarde…" : (
              isRegistering
                ? "Criar conta"
                : isLoggingIn
                  ? "Entrar"
                  : isRecovering
                    ? "Enviar código"
                    : "Salvar nova senha"
            )}
          </button>
        </form>
        <p className="auth-switch">
          {isRegistering
            ? "Já tem uma conta?"
            : isLoggingIn
              ? "Ainda não tem uma conta?"
              : "Lembrou da senha?"}
          <button
            type="button"
            onClick={() => onModeChange(isRegistering ? "entrar" : isLoggingIn ? "cadastro" : "entrar")}
          >
            {isRegistering ? "Entrar" : isLoggingIn ? "Criar conta" : "Entrar"}
          </button>
        </p>
        <p className="auth-note">
          {isResetting
            ? "O código expira em 10 minutos e bloqueia após 5 tentativas."
            : "A sessão é encerrada automaticamente após 30 minutos."}
        </p>
      </section>
      <CreditosImagens />
    </main>
  );
}

interface CampoSenhaProps {
  label: string;
  name: string;
  autoComplete: string;
  minLength: number;
  placeholder: string;
}

function CampoSenha({
  label,
  name,
  autoComplete,
  minLength,
  placeholder,
}: CampoSenhaProps) {
  const [senhaVisivel, setSenhaVisivel] = useState(false);

  return (
    <label className="campo-senha">
      {label}
      <span className="campo-senha-controle">
        <input
          required
          type={senhaVisivel ? "text" : "password"}
          name={name}
          autoComplete={autoComplete}
          minLength={minLength}
          maxLength={128}
          placeholder={placeholder}
        />
        <button
          type="button"
          className="botao-visualizar-senha"
          aria-label={senhaVisivel ? "Ocultar senha" : "Mostrar senha"}
          aria-pressed={senhaVisivel}
          onClick={() => setSenhaVisivel((visivel) => !visivel)}
        >
          {senhaVisivel ? "Ocultar" : "Mostrar"}
        </button>
      </span>
    </label>
  );
}

interface MetricCardProps {
  label: string;
  value: string;
  hint: string;
  accent: "green" | "blue" | "amber" | "red";
}

function MetricCard({ label, value, hint, accent }: MetricCardProps) {
  return (
    <article className={`metric-card metric-${accent}`}>
      <div className="metric-top">
        <span>{label}</span>
        <span className="metric-indicator" />
      </div>
      <strong className="metric-value">{value}</strong>
      <span className="metric-hint">{hint}</span>
    </article>
  );
}

function CreditosImagens() {
  return (
    <p className="creditos-imagens">
      Fotos:
      {" "}
      <a
        href="https://commons.wikimedia.org/wiki/File:BMW_730i_(E32)_registered_August_1990_2986cc.jpg"
        target="_blank"
        rel="noreferrer"
      >
        BMW 730i · Charles01 · CC BY-SA 4.0
      </a>
      {" · "}
      <a
        href="https://commons.wikimedia.org/wiki/File:BMW_535i_F10_(5227267038).jpg"
        target="_blank"
        rel="noreferrer"
      >
        BMW 535i · Christian Flores · CC BY-SA 2.0
      </a>
      {" · "}
      <a
        href="https://commons.wikimedia.org/wiki/File:Tesla_Model_3,_EMS_2024,_Essen_(P1032260).jpg"
        target="_blank"
        rel="noreferrer"
      >
        Tesla Model 3 · Matti Blume · CC BY-SA 4.0
      </a>
      {" · "}
      <a
        href="https://commons.wikimedia.org/wiki/File:2021_Porsche_911_GT3_(992).jpg"
        target="_blank"
        rel="noreferrer"
      >
        Porsche 911 GT3 · MrWalkr · CC BY-SA 4.0
      </a>
    </p>
  );
}
