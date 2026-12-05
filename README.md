# Oficina Pro

Projeto desenvolvido para micro-empresas de mecânica para melhorar o dia a dia do profissional. Aplicação full-stack para acompanhar ordens de serviço, despesas e resultados mensais de uma oficina. O projeto prioriza regras de negócio explícitas, validação de dados, SQL versionado e um fluxo local reproduzível.

**Stack:** React, TypeScript, FastAPI, SQLAlchemy 2, PostgreSQL, Alembic, Docker Compose.

## Funcionalidades

- Cadastro e consulta paginada de ordens de serviço.
- Cadastro da equipe de mecânicos e atribuição de um responsável por ordem.
- Fluxo de status `open`, `in_progress`, `completed` e `cancelled`.
- Registro de despesas por categoria.
- Painel mensal com receita concluída, despesas, custo de peças, lucro líquido e valores a receber.
- Cadastro e login com senha protegida por Argon2 e tokens JWT de curta duração.
- Botão para mostrar ou ocultar a senha durante a digitação.
- Recuperação de senha por código de 8 dígitos enviado por e-mail, válido por 10 minutos e limitado a cinco tentativas.
- Interface responsiva com páginas independentes para resumo, ordens, mecânicos e despesas, cada uma com um carro diferente no plano de fundo e animações compatíveis com movimento reduzido.
- Isolamento por conta: cada usuário só pode consultar ou alterar sua própria equipe, ordens, despesas e indicadores.
- Valores financeiros armazenados em centavos para evitar erros de ponto flutuante.
- API documentada automaticamente pelo OpenAPI do FastAPI.

## Arquitetura

```text
React + TypeScript (5173)
          |
          | /api/v1 + Bearer JWT
          v
FastAPI (8000) ---- SQLAlchemy ---- PostgreSQL (5432)
          |
          +---- Alembic migrations
```

O front-end fala com a API pelo proxy do Vite. O schema é versionado com Alembic; localmente a migração é executada de forma explícita, e o container a aplica antes de iniciar a API.

## Deploy no Render

O arquivo `render.yaml` configura temporariamente o serviço web e o PostgreSQL gratuitos na região da Virgínia; o serviço Docker compila a interface e a API serve os arquivos estáticos na mesma origem. O Render gera `JWT_SECRET` e injeta a conexão interna do banco automaticamente. No plano gratuito, o serviço web suspende após 15 minutos sem tráfego e pode levar cerca de um minuto para voltar; o banco de 1 GB expira após 30 dias, não inclui backups e pode ser atualizado para um plano pago durante o prazo de recuperação de 14 dias.

Para publicar, conecte o repositório `Of-cina-Mec-nica` ao Render usando **New > Blueprint**. O endpoint `/api/v1/health` é usado para verificar a disponibilidade.

Para habilitar a recuperação de senha, o proprietário da aplicação deve configurar uma conta no Brevo, verificar um remetente e adicionar `BREVO_API_KEY` e `EMAIL_REMETENTE` às variáveis de ambiente do serviço web. No Render, configure os dois valores em **Environment**; nunca publique a chave da API no GitHub. O usuário final só precisa informar seu e-mail e o código recebido, sem criar conta ou entrar no Brevo. Sem essa configuração, o cadastro e o login continuam disponíveis, mas a solicitação de redefinição informa que o envio não está configurado.

### Créditos das fotografias

As imagens são usadas como elementos visuais decorativos; os créditos e licenças também aparecem na interface.

- [BMW 730i (1990)](https://commons.wikimedia.org/wiki/File:BMW_730i_(E32)_registered_August_1990_2986cc.jpg) — Charles01, CC BY-SA 4.0.
- [BMW 535i F10 (2010)](https://commons.wikimedia.org/wiki/File:BMW_535i_F10_(5227267038).jpg) — Christian Flores, CC BY-SA 2.0.
- [Tesla Model 3 (2024)](https://commons.wikimedia.org/wiki/File:Tesla_Model_3,_EMS_2024,_Essen_(P1032260).jpg) — Matti Blume, CC BY-SA 4.0.
- [Porsche 911 GT3 (2021)](https://commons.wikimedia.org/wiki/File:2021_Porsche_911_GT3_(992).jpg) — MrWalkr, CC BY-SA 4.0.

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
Crie uma conta no primeiro acesso; senhas precisam ter pelo menos 12 caracteres. Configure `JWT_SECRET` no `.env` com um valor aleatório de pelo menos 32 caracteres. Nunca reutilize a chave de exemplo em produção.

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
| `POST` | `/api/v1/auth/register` | Cria uma conta e inicia a sessão |
| `POST` | `/api/v1/auth/login` | Inicia uma sessão |
| `GET` | `/api/v1/auth/me` | Retorna a conta autenticada |
| `POST` | `/api/v1/auth/solicitar-redefinicao-senha` | Envia por e-mail um código de redefinição |
| `POST` | `/api/v1/auth/redefinir-senha` | Redefine a senha com e-mail e código válidos |
| `GET` | `/api/v1/dashboard` | Indicadores do mês atual (requer autenticação) |
| `GET` | `/api/v1/work-orders?limit=20&offset=0` | Lista ordens da conta autenticada |
| `POST` | `/api/v1/work-orders` | Cria uma ordem para a conta autenticada |
| `PATCH` | `/api/v1/work-orders/{id}/status` | Atualiza o status de uma ordem própria |
| `GET` | `/api/v1/mechanics` | Lista os mecânicos da conta autenticada |
| `POST` | `/api/v1/mechanics` | Cadastra um mecânico para a conta autenticada |
| `GET` | `/api/v1/expenses?limit=20&offset=0` | Lista despesas da conta autenticada |
| `POST` | `/api/v1/expenses` | Registra uma despesa para a conta autenticada |

## Decisões e limites conhecidos

- Valores monetários são inteiros em centavos e datas são persistidas com fuso horário.
- O token de acesso expira após 30 minutos; a interface o mantém apenas em memória e solicita novo login após recarregar a página.
- O cadastro é público e não exige confirmação por e-mail; use senhas únicas e não cadastre dados pessoais reais na demonstração pública.
- Não use credenciais reais no `.env`; o arquivo não deve ser versionado.

## Próximos passos

- Clientes e veículos como entidades próprias.
- Exportação CSV e trilha de auditoria.
- Testes de integração com PostgreSQL em container.
