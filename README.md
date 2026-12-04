# Oficina Pro

Projeto desenvolvido para micro-empresas de mecânica para melhorar o dia a dia do profissional. Aplicação full-stack para acompanhar ordens de serviço, despesas e resultados mensais de uma oficina. O projeto prioriza regras de negócio explícitas, validação de dados, SQL versionado e um fluxo local reproduzível.

**Stack:** React, TypeScript, FastAPI, SQLAlchemy 2, PostgreSQL, Alembic, Docker Compose.

## Funcionalidades

- Cadastro e consulta paginada de ordens de serviço.
- Fluxo de status `open`, `in_progress`, `completed` e `cancelled`.
- Registro de despesas por categoria.
- Painel mensal com receita concluída, despesas, custo de peças, lucro líquido e valores a receber.
- Valores financeiros armazenados em centavos para evitar erros de ponto flutuante.
- API documentada automaticamente pelo OpenAPI do FastAPI.

## Arquitetura

```text
React + TypeScript (5173)
          |
          | /api/v1
          v
FastAPI (8000) ---- SQLAlchemy ---- PostgreSQL (5432)
          |
          +---- Alembic migrations
```

O front-end fala com a API pelo proxy do Vite. O banco é inicializado por uma migração explícita; a aplicação não cria tabelas implicitamente ao iniciar.

## Executar localmente

Requisitos: Docker Compose, Python 3.12+ e Node.js 22.12+.

1. Inicie o PostgreSQL:

   ```bash
   docker compose up -d db
   ```

2. Configure e execute a API:

   ```bash
   cd backend
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -e ".[dev]"
   copy .env.example .env
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

3. Em outro terminal, execute a interface:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

Abra `http://localhost:5173`. A documentação interativa da API fica em `http://localhost:8000/docs`.

## Testes e qualidade

```bash
cd backend
pytest
ruff check .
```

```bash
cd frontend
npm test
npm run typecheck
```

O workflow do GitHub Actions executa testes e verificações de tipos em cada push e pull request, e também pode ser iniciado manualmente.

## Endpoints principais

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/health` | Verificação de disponibilidade |
| `GET` | `/api/v1/dashboard` | Indicadores do mês atual |
| `GET` | `/api/v1/work-orders?limit=20&offset=0` | Lista ordens de serviço |
| `POST` | `/api/v1/work-orders` | Cria uma ordem de serviço |
| `PATCH` | `/api/v1/work-orders/{id}/status` | Atualiza o status |
| `GET` | `/api/v1/expenses?limit=20&offset=0` | Lista despesas |
| `POST` | `/api/v1/expenses` | Registra uma despesa |

## Decisões e limites conhecidos

- Valores monetários são inteiros em centavos e datas são persistidas com fuso horário.
- A aplicação é um protótipo single-tenant: autenticação, autorização por usuário e isolamento entre oficinas são etapas necessárias antes de uso com dados reais.
- Não use credenciais reais no `.env`; o arquivo não deve ser versionado.

## Próximos passos

- Autenticação e autorização com papéis.
- Clientes e veículos como entidades próprias.
- Exportação CSV e trilha de auditoria.
- Testes de integração com PostgreSQL em container.

---

**English summary:** A full-stack workshop management application for service orders, expenses, and monthly business metrics. It uses React and TypeScript, FastAPI, SQLAlchemy, PostgreSQL, Alembic, Docker Compose, and automated CI checks.
