## 1. Reset da Codebase

- [x] 1.1 Criar branch `exercicio/do-zero` a partir da `main`
- [x] 1.2 Esvaziar `src/my_agent_app/collector/event_collector.py` (manter arquivo, apagar conteúdo)
- [x] 1.3 Esvaziar `src/my_agent_app/collector/event_handler.py`
- [x] 1.4 Esvaziar `src/my_agent_app/agents/root_cause_agent.py`, `mcp_kubernetes.py` e `fix_agent.py`
- [x] 1.5 Esvaziar `src/my_agent_app/models/report.py`
- [x] 1.6 Esvaziar `src/my_agent_app/notifications/discord.py`
- [x] 1.7 Simplificar `main.py` para esqueleto mínimo (sem imports dos módulos apagados, lifespan vazio)

## 2. EventCollector

- [x] 2.1 Implementar `_load_kube_config()` com `load_incluster_config()` e fallback para `load_kube_config()`
- [x] 2.2 Implementar `_collect_events()` usando `CoreV1Api.list_event_for_all_namespaces` com `field_selector="type=Warning"` e `_preload_content=False` (raw JSON)
- [x] 2.3 Implementar `_parse_timestamp()` para converter string ISO 8601 em `datetime` com timezone UTC
- [x] 2.4 Implementar `_get_event_timestamp()` com cadeia de fallback: `eventTime` → `deprecatedLastTimestamp` → `lastTimestamp` → `firstTimestamp`
- [x] 2.5 Implementar `_filter_by_time()` com cutoff baseado no intervalo + margem de 10s para clock drift; descartar eventos sem timestamp com warning no log
- [x] 2.6 Implementar `_transform_event()` para converter evento raw no contrato de saída (`uid`, `type`, `reason`, `message`, `namespace`, `involved_object`, `timestamp`)
- [x] 2.7 Implementar `_collect_and_handle()` orquestrando coleta → filtro → transformação → entrega ao handler via `asyncio.to_thread` para a chamada sync do SDK
- [x] 2.8 Implementar `run()` com loop `while True` e `await asyncio.sleep(interval * 60)`, capturando `ApiException`, `ConnectionError` e `Exception` genérica sem interromper o loop

## 3. EventHandler (Placeholder)

- [x] 3.1 Implementar classe `EventHandler` com `async_sessionmaker` injetado no construtor
- [x] 3.2 Implementar método `async handle(events: list[dict])` que imprime os eventos no stdout com `logging.info` (placeholder para PRD 002)

## 4. Integração no main.py

- [x] 4.1 Implementar `_get_collection_interval()` lendo `EVENT_COLLECTION_INTERVAL_MINUTES` do environment, com fallback para 3 e warning no log para valores inválidos
- [x] 4.2 No `lifespan`, inicializar `engine`, `sessionmaker`, `EventHandler` e `EventCollector`
- [x] 4.3 Iniciar o collector com `asyncio.create_task(collector.run())`
- [x] 4.4 No shutdown do lifespan, cancelar a task e aguardar com `asyncio.CancelledError`

## 5. Validação

- [x] 5.1 Subir infraestrutura com `docker compose up -d`
- [x] 5.2 Iniciar aplicação com `uv run uvicorn my_agent_app.main:app --host 0.0.0.0 --port 8000`
- [x] 5.3 Verificar nos logs: autenticação com cluster + loop iniciado com intervalo correto
- [x] 5.4 Verificar coleta de eventos Warning reais do cluster (ou simular com `kubectl run bad --image=naoexiste`)
- [x] 5.5 Verificar que eventos sem timestamp são descartados com warning no log
- [x] 5.6 Verificar que nenhum evento Warning do intervalo anterior é recoletado no próximo ciclo
