## Why

Sem coleta automática de eventos do cluster Kubernetes, problemas como CrashLoopBackOff e ImagePullBackOff passam despercebidos até que um operador execute `kubectl get events` manualmente. Isso aumenta o tempo de detecção de incidentes de 30min–2h para algo próximo ao intervalo de coleta configurado (padrão: 3 minutos).

## What Changes

- Novo módulo `collector/event_collector.py` com a classe `EventCollector` — loop assíncrono que coleta eventos Warning de todos os namespaces via Python SDK Kubernetes
- Novo módulo `collector/event_handler.py` com a classe `EventHandler` — placeholder que recebe os eventos e imprime no stdout (será substituído pelo pipeline de análise do PRD 002)
- `main.py` atualizado para iniciar o `EventCollector` como task assíncrona no lifespan do FastAPI
- Configuração de intervalo via variável de ambiente `EVENT_COLLECTION_INTERVAL_MINUTES` (padrão: 3 minutos)

## Capabilities

### New Capabilities

_(nenhuma — o spec `event-collection` já existe e cobre todos os requisitos desta implementação)_

### Modified Capabilities

_(nenhuma — os requisitos do spec `event-collection` não estão sendo alterados, apenas implementados)_

## Impact

- **Novo código**: `src/my_agent_app/collector/event_collector.py`, `src/my_agent_app/collector/event_handler.py`
- **Modificado**: `src/my_agent_app/main.py` — adiciona inicialização do collector no lifespan
- **Dependência nova**: biblioteca `kubernetes` (Python SDK) — já listada no `pyproject.toml`
- **Infra**: requer acesso ao cluster Kubernetes (kubeconfig local ou in-cluster ServiceAccount)
- **Sem mudanças de banco de dados** neste PRD — o `EventHandler` é placeholder; persistência fica no PRD 002
