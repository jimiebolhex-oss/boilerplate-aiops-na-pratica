## Context

A aplicação FastAPI não tem coleta automática de eventos Kubernetes. Operadores precisam executar `kubectl get events` manualmente para descobrir problemas. O objetivo deste PRD é implementar um loop assíncrono dentro da própria aplicação que colete eventos Warning periodicamente e os entregue a um handler para processamento.

O spec `event-collection` já documenta todos os requisitos de comportamento. Este design foca nas decisões de implementação.

## Goals / Non-Goals

**Goals:**
- Coletar eventos Warning de todos os namespaces via Python SDK Kubernetes
- Filtrar por tipo (Warning) e por timestamp (apenas eventos dentro do intervalo do loop)
- Transformar para o contrato de saída definido no spec
- Entregar em batch ao `EventHandler` (placeholder neste PRD)
- Tratar falhas de conectividade sem interromper o loop

**Non-Goals:**
- Persistência de eventos brutos no banco (PRD 002)
- Deduplicação de eventos (PRD 002)
- Análise de causa raiz (PRD 002)
- Notificações (PRD 003)

## Decisions

### 1. Python SDK Kubernetes para coleta (não MCP Server)

O MCP Server Kubernetes é reservado para os agentes de IA (PRD 002+). A coleta de eventos é uma operação de leitura simples e periódica que não precisa das abstrações de um agente. A biblioteca `kubernetes` oferece acesso direto à API com overhead mínimo.

### 2. Loop interno no FastAPI via `asyncio.create_task`

A coleta roda como task assíncrona iniciada no `lifespan` do FastAPI, sem necessidade de processo externo (cron, worker separado). O `lifespan` garante que a task seja cancelada limpa quando a aplicação encerra.

```
FastAPI lifespan
  └── asyncio.create_task(collector.run())
        └── while True:
              ├── collect → filter → transform → handle
              └── await asyncio.sleep(interval * 60)
```

### 3. Raw JSON via `_preload_content=False` em vez de deserialização do SDK

O SDK `kubernetes` v31+ rejeita eventos com `eventTime` nulo na validação client-side. Clusters reais têm controllers legados que não populam `eventTime`. A solução é usar `_preload_content=False` para obter a resposta raw e parsear o JSON manualmente, contornando a validação do SDK.

**Alternativa descartada**: usar `EventsV1Api` — retorna eventos sem `lastTimestamp`/`firstTimestamp`, causando descarte de eventos legítimos.

### 4. Cadeia de fallback para timestamp: `eventTime` → `deprecatedLastTimestamp` → `lastTimestamp` → `firstTimestamp`

Eventos de diferentes controllers populam campos diferentes. A cadeia de fallback garante máxima cobertura sem descartar eventos com timestamps válidos em campos alternativos.

### 5. `EventHandler` com `async_sessionmaker` no construtor desde o início

Mesmo sendo placeholder no PRD 001, o `EventHandler` já recebe `async_sessionmaker` no construtor. Isso evita refatoração de interface quando o PRD 002 implementar a lógica real de persistência.

## Risks / Trade-offs

- **Volume alto de eventos sem paginação** → Todos os eventos Warning do intervalo são coletados de uma vez. Risco aceito na v1; monitorar em produção.
- **Clock drift entre nós do cluster** → Margem de 10 segundos adicionada ao cutoff temporal para evitar perda de eventos em bordas de intervalo.
- **EventAggregator cria novos UIDs para o mesmo problema lógico** → Deduplicação por UID não colapsa eventos agregados. Risco aceito; mitigação futura no PRD 002.

## Migration Plan

1. Criar branch `exercicio/do-zero`
2. Esvaziar arquivos de implementação existentes, simplificar `main.py`
3. Implementar `EventCollector` e `EventHandler` placeholder
4. Subir aplicação com `docker compose up -d` (PostgreSQL) + `uv run uvicorn ...`
5. Verificar logs: eventos Warning coletados a cada intervalo configurado

Rollback: `git checkout main` restaura implementação anterior.

## Open Questions

_(nenhuma — requisitos e decisões técnicas estão completamente definidos)_
