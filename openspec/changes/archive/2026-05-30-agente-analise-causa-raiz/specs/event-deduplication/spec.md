## ADDED Requirements

### Requirement: Deduplicação de eventos por metadata.uid
O sistema SHALL consultar a tabela `reports` antes de disparar análise para verificar se os `metadata.uid` dos eventos já estão vinculados a relatórios existentes. A consulta SHALL usar o operador de overlap de arrays (`&&`) com GIN index. Eventos com UIDs vinculados a relatórios com status EM_ANALISE, COMPLETO, INCOMPLETO, CORRIGINDO ou FALHA_CORRECAO SHALL ser ignorados. Eventos com UIDs vinculados a relatórios com status CORRIGIDO SHALL ser reanalisados.

#### Scenario: Todos os eventos são novos
- **WHEN** o handler recebe eventos cujos UIDs não existem em nenhum relatório
- **THEN** todos os eventos SHALL ser encaminhados para análise

#### Scenario: Todos os eventos já estão em tratamento
- **WHEN** o handler recebe eventos cujos UIDs já estão vinculados a relatórios com status EM_ANALISE
- **THEN** nenhum evento SHALL ser encaminhado para análise

#### Scenario: Parte dos eventos já está em tratamento
- **WHEN** o handler recebe 5 eventos, sendo 2 vinculados a relatórios ativos e 3 novos
- **THEN** apenas os 3 eventos novos SHALL ser encaminhados para análise

#### Scenario: Evento reaparece após relatório CORRIGIDO
- **WHEN** um evento com UID já vinculado a relatório CORRIGIDO é recebido
- **THEN** o evento SHALL ser reanalisado e um novo relatório SHALL ser criado

### Requirement: Resiliência na deduplicação
O sistema SHALL tratar indisponibilidade do banco de dados durante a consulta de deduplicação sem disparar análise. O erro SHALL ser registrado no log e os eventos serão reprocessados no próximo ciclo.

#### Scenario: Banco indisponível para deduplicação
- **WHEN** o PostgreSQL está indisponível no momento da consulta
- **THEN** o handler SHALL registrar erro no log, SHALL NOT disparar análise e os eventos serão reprocessados no próximo ciclo
