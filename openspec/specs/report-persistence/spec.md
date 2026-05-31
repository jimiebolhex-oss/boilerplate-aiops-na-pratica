## ADDED Requirements

### Requirement: Modelo SQLAlchemy Report
O sistema SHALL criar um modelo SQLAlchemy `Report` mapeado para a tabela `reports` com os campos: `id` (UUID, PK, default uuid4), `markdown` (TEXT, nullable), `status` (VARCHAR com enum ReportStatus), `event_uids` (ARRAY(TEXT) com GIN index), `fix_result` (TEXT, nullable), `created_at` e `updated_at` (TIMESTAMP WITH TIME ZONE, default utcnow).

#### Scenario: Criação de relatório EM_ANALISE
- **WHEN** novos eventos são identificados para análise
- **THEN** um relatório SHALL ser criado com status EM_ANALISE, os event_uids dos eventos e markdown None

#### Scenario: Atualização de relatório para COMPLETO
- **WHEN** o agente conclui a investigação e gera relatório Markdown
- **THEN** o relatório SHALL ser atualizado com o markdown gerado e status COMPLETO

#### Scenario: Atualização de relatório com resultado de correção
- **WHEN** o agente de correção conclui a execução
- **THEN** o relatório SHALL ser atualizado com o `fix_result` gerado e status CORRIGIDO ou FALHA_CORRECAO

### Requirement: Enum ReportStatus
O sistema SHALL definir um enum Python `ReportStatus` com os valores: EM_ANALISE, COMPLETO, INCOMPLETO, CORRIGINDO, CORRIGIDO, FALHA_CORRECAO. O campo `status` da tabela SHALL usar este enum.

#### Scenario: Transição de status válida
- **WHEN** a análise é concluída com sucesso
- **THEN** o status SHALL transitar de EM_ANALISE para COMPLETO

#### Scenario: Transição para INCOMPLETO
- **WHEN** o agente atinge limite de iterações ou ocorre falha
- **THEN** o status SHALL transitar de EM_ANALISE para INCOMPLETO

### Requirement: Migration Alembic para tabela reports
O sistema SHALL configurar Alembic com suporte a engine async (asyncpg). O `env.py` SHALL usar `run_sync` dentro de conexão async para rodar migrations. A migration SHALL criar a tabela `reports` com todos os campos incluindo `fix_result` e o GIN index em `event_uids`.

#### Scenario: Executar migration em banco async
- **WHEN** `alembic upgrade head` é executado
- **THEN** a tabela `reports` SHALL ser criada com todos os campos incluindo `fix_result` e o GIN index em `event_uids`

#### Scenario: Migration de adição do campo fix_result
- **WHEN** `alembic upgrade head` é executado em banco existente sem o campo `fix_result`
- **THEN** o campo `fix_result` (TEXT, nullable) SHALL ser adicionado à tabela `reports`
