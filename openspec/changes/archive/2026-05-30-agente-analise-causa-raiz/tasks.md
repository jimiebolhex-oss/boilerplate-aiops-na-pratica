## 1. Modelo de dados e migration Alembic

- [x] 1.1 Criar enum `ReportStatus` e modelo SQLAlchemy `Report` em `models/report.py` (campos: id UUID, markdown TEXT, status, event_uids TEXT[], created_at, updated_at)
- [x] 1.2 Configurar Alembic: `alembic init migrations`, ajustar `alembic.ini` com `DATABASE_URL` e `env.py` com engine async (asyncpg + run_sync)
- [x] 1.3 Gerar e aplicar migration: `alembic revision --autogenerate` + `alembic upgrade head` (verificar tabela `reports` com GIN index em `event_uids`)

## 2. Deduplicação de eventos

- [x] 2.1 Implementar função de consulta no banco que retorna UIDs já vinculados a relatórios ativos (status != CORRIGIDO), usando operador `&&` com array de UIDs
- [x] 2.2 Implementar função de filtragem que separa eventos novos dos já em tratamento, respeitando a regra de reanálise para status CORRIGIDO

## 3. Prompt e cliente MCP Kubernetes

- [x] 3.1 Criar `agents/prompts/root_cause_analysis.md` com o prompt completo do agente (papel, regras, ferramentas, severidade, formato Markdown)
- [x] 3.2 Implementar `agents/mcp_kubernetes.py` com função que instancia `MultiServerMCPClient` e retorna tools via `await client.get_tools()` (sem context manager async)

## 4. Agente de análise de causa raiz

- [x] 4.1 Implementar `agents/root_cause_agent.py`: carregar prompt do arquivo, configurar `ChatAnthropic` (Claude Sonnet), `ToolCallLimitMiddleware` com `AGENT_MAX_ITERATIONS`, e `create_agent` com padrão ReAct
- [x] 4.2 Implementar método `analyze(events, report_id, sessionmaker)` que executa o agente e atualiza o relatório no banco com COMPLETO ou INCOMPLETO
- [x] 4.3 Tratar falha do MCP Server: capturar exceção, atualizar relatório para INCOMPLETO e registrar erro no log

## 5. EventHandler como orquestrador do pipeline

- [x] 5.1 Reimplementar `EventHandler.handle()`: consultar deduplicação, filtrar eventos novos, criar relatório com status EM_ANALISE e event_uids, disparar `asyncio.create_task` com a análise em background
- [x] 5.2 Tratar indisponibilidade do banco na deduplicação: capturar exceção, registrar erro no log e não disparar análise

## 6. Validação end-to-end

- [x] 6.1 Subir infraestrutura (`docker compose up -d`), aplicar migration e iniciar aplicação com `EVENT_COLLECTION_INTERVAL_MINUTES=1`
- [x] 6.2 Verificar nos logs que eventos Warning dos deployments problemáticos são coletados, deduplicados e disparam análise
- [x] 6.3 Verificar no pgAdmin que relatórios são criados com status COMPLETO e markdown estruturado gerado pelo agente
