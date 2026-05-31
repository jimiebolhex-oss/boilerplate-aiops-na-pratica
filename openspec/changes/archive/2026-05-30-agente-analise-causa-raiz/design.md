## Context

O PRD 001 entrega eventos Warning do cluster via `EventHandler` (placeholder). O PRD 002 implementa o `EventHandler` real como orquestrador de um pipeline de análise que deduplica eventos, persiste relatórios no PostgreSQL e aciona um agente LangChain para investigação de causa raiz via MCP Server Kubernetes.

Stack existente: FastAPI + asyncio, SQLAlchemy async (asyncpg), docker-compose com PostgreSQL e MCP Server Kubernetes (Flux159 na porta 3001).

## Goals / Non-Goals

**Goals:**
- Implementar `EventHandler` como orquestrador do pipeline de análise
- Deduplificar eventos por `metadata.uid` contra relatórios existentes
- Modelar e migrar tabela `reports` via Alembic
- Construir agente ReAct com LangChain + Claude Sonnet + MCP Kubernetes
- Gerar e persistir relatório Markdown estruturado no PostgreSQL

**Non-Goals:**
- Interface web para visualização de relatórios (PRD 003)
- Notificação Discord (PRD 003)
- Execução automática de correções (PRD 004)
- Retry com backoff para erros da API Claude (pendente, fora do escopo desta iteração)

## Decisions

### 1. EventHandler como orquestrador síncrono do pipeline
O `EventHandler.handle()` orquestra deduplicação, criação do relatório e disparo do agente em background via `asyncio.create_task`. Isso mantém o handler rápido (não bloqueia o loop de coleta) e preserva o contrato de interface do PRD 001.

### 2. Alembic com engine async
O projeto usa `asyncpg`. O `env.py` do Alembic precisa usar `run_sync` dentro de uma conexão async. A `DATABASE_URL` será lida da variável de ambiente no `alembic.ini`. Migration cria a tabela `reports` com GIN index em `event_uids`.

**Alternativa descartada:** Criar a tabela via `Base.metadata.create_all()` no lifespan — não gerenciável em produção.

### 3. Status EM_ANALISE como anti-race-condition
O relatório é criado com status `EM_ANALISE` e os `event_uids` ANTES de disparar a task em background. Ciclos subsequentes de coleta encontrarão esses UIDs vinculados ao relatório e não dispararão análise duplicada.

### 4. MCP client via MultiServerMCPClient sem context manager
A versão 0.1.0+ do `langchain-mcp-adapters` não suporta `async with MultiServerMCPClient`. O cliente deve ser instanciado e `await client.get_tools()` chamado diretamente, sem context manager.

**Alternativa descartada:** `async with` — causa erro na versão atual do pacote.

### 5. Prompt em arquivo separado
O prompt do agente fica em `agents/prompts/root_cause_analysis.md`, lido em runtime. Facilita iteração no prompt sem alterar código Python e reutilização por outros agentes (PRD 004).

### 6. Deduplicação por metadata.uid com ANY()
Consulta PostgreSQL: `SELECT event_uids FROM reports WHERE status != 'CORRIGIDO' AND event_uids && ARRAY[...uids...]`. A operação `&&` (overlap) com GIN index é eficiente para arrays de UIDs.

**Limitação conhecida:** EventAggregator do K8s pode gerar UIDs diferentes para o mesmo problema lógico em alta frequência. Aceito na v1.

## Risks / Trade-offs

- **Qualidade da análise do LLM** → pode variar; relatório disponível para revisão humana. Iterar no prompt.
- **Custo de tokens** → limitado por `AGENT_MAX_ITERATIONS` (padrão 25). Monitorar em produção.
- **MCP Server Kubernetes indisponível** → análise abortada, relatório atualizado para INCOMPLETO; coleta continua normalmente.
- **EventAggregator duplica UIDs** → deduplicação falha para eventos lógicos iguais; aceito na v1.
