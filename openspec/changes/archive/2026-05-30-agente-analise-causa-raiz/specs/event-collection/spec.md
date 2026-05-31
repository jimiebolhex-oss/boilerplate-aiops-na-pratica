## MODIFIED Requirements

### Requirement: EventHandler async com sessionmaker
O sistema SHALL implementar a classe `EventHandler` com método **async** `handle(events: list[dict])` que orquestra o pipeline completo de análise: deduplicação de eventos por UID, criação de relatório com status EM_ANALISE, disparo do agente de análise via `asyncio.create_task`. O `async_sessionmaker` SHALL ser injetado no construtor para acesso ao banco de dados. O `EventCollector` SHALL chamar o handler com `await`.

#### Scenario: Handler é chamado de forma assíncrona
- **WHEN** o EventCollector possui eventos para entregar ao handler
- **THEN** o EventCollector SHALL chamar `await self._handler.handle(events)`

#### Scenario: Handler recebe sessionmaker no construtor
- **WHEN** o EventHandler é instanciado
- **THEN** o construtor SHALL receber `async_sessionmaker` como parâmetro para acesso ao banco de dados

#### Scenario: Handler orquestra pipeline de análise
- **WHEN** o handler recebe eventos novos (não deduplicados)
- **THEN** SHALL criar relatório com status EM_ANALISE, registrar os event_uids e disparar análise em background via asyncio.create_task

#### Scenario: Coleta não bloqueia durante análise
- **WHEN** o agente está executando análise de um batch de eventos
- **THEN** o próximo ciclo de coleta SHALL executar normalmente sem aguardar a conclusão da análise
