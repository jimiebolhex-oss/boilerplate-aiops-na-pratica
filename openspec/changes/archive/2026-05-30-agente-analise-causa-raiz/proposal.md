## Why

Eventos Warning do cluster são coletados automaticamente (PRD 001), mas o diagnóstico de causa raiz ainda é manual — depende da experiência do operador e não produz documentação estruturada. O tempo de detecção é de 30min a 2h e problemas resolvidos são reinvestigados do zero quando reaparecem.

## What Changes

- Implementação do `EventHandler` (placeholder do PRD 001) como orquestrador do pipeline de análise
- Lógica de deduplicação por `event_uids` para evitar reprocessamento de eventos já em tratamento
- Modelo SQLAlchemy `Report` com status, conteúdo Markdown e referência aos UIDs dos eventos analisados
- Migration Alembic para criação da tabela `reports`
- Agente LangChain + Claude Sonnet com padrão ReAct para investigação de causa raiz
- Integração com MCP Server Kubernetes (Flux159) via `langchain-mcp-adapters`
- Prompt do agente em arquivo separado (`agents/prompts/root_cause_analysis.md`)
- Geração e persistência de relatório Markdown estruturado no PostgreSQL

## Capabilities

### New Capabilities

- `root-cause-analysis`: Agente ReAct que investiga eventos Warning via MCP Kubernetes e gera relatório estruturado
- `event-deduplication`: Filtragem de eventos já vinculados a relatórios ativos antes de disparar análise
- `report-persistence`: Modelo SQLAlchemy `Report`, enum de status e migration Alembic para persistência no PostgreSQL

### Modified Capabilities

- `event-collection`: O `EventHandler` deixa de ser placeholder e passa a orquestrar o pipeline de análise (deduplicação → criação de relatório → agente → atualização de relatório)

## Impact

- `src/my_agent_app/collector/event_handler.py` — reimplementado como orquestrador do pipeline
- `src/my_agent_app/models/report.py` — novo modelo SQLAlchemy + enum de status
- `src/my_agent_app/agents/root_cause_agent.py` — novo agente LangChain
- `src/my_agent_app/agents/mcp_kubernetes.py` — cliente MCP Kubernetes
- `src/my_agent_app/agents/prompts/root_cause_analysis.md` — prompt do agente
- `migrations/` — nova migration Alembic para tabela `reports`
- Dependências: `langchain`, `langchain-anthropic`, `langgraph`, `langchain-mcp-adapters` (já no pyproject.toml)
