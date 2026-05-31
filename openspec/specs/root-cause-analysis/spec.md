## ADDED Requirements

### Requirement: Agente ReAct com LangChain e Claude Sonnet
O sistema SHALL construir um agente usando `create_agent` de `langchain.agents` com `ChatAnthropic` (Claude Sonnet) e padrão ReAct. O agente SHALL se conectar ao cluster via `MultiServerMCPClient` (langchain-mcp-adapters) com a URL configurável via `MCP_KUBERNETES_URL`. O `MultiServerMCPClient` SHALL ser instanciado e `await client.get_tools()` chamado diretamente, sem uso de context manager async.

#### Scenario: Agente investiga evento Warning
- **WHEN** o agente recebe eventos Warning
- **THEN** o agente SHALL usar as tools MCP (kubectl_get, kubectl_describe, kubectl_logs) para investigar os recursos afetados e identificar a causa raiz

#### Scenario: Agente executa ciclo ReAct
- **WHEN** o agente inicia uma investigação
- **THEN** o agente SHALL iterar no ciclo análise → ação → reflexão → próxima ação até identificar a causa raiz ou atingir o limite de iterações

### Requirement: Prompt estruturado em arquivo separado
O agente SHALL carregar o system_prompt do arquivo `agents/prompts/root_cause_analysis.md` em runtime. O prompt SHALL definir: papel de analista Kubernetes, regras (apenas diagnóstico, nunca patch/apply/delete), ferramentas disponíveis, classificação de severidade e formato de resposta Markdown.

#### Scenario: Carregamento do prompt
- **WHEN** o agente é inicializado
- **THEN** o system_prompt SHALL ser carregado do arquivo `agents/prompts/root_cause_analysis.md`

### Requirement: Limite de iterações configurável
O sistema SHALL limitar o número de chamadas de tools via `ToolCallLimitMiddleware` com `run_limit` configurável pela variável `AGENT_MAX_ITERATIONS` (padrão: 25). O `exit_behavior` SHALL ser `'continue'` para que o agente gere resposta final ao atingir o limite.

#### Scenario: Agente atinge limite de iterações
- **WHEN** o agente atinge o run_limit sem identificar causa raiz
- **THEN** o agente SHALL parar de chamar tools, gerar resposta indicando investigação inconclusiva, e o relatório SHALL ser salvo com status INCOMPLETO

#### Scenario: AGENT_MAX_ITERATIONS inválido
- **WHEN** `AGENT_MAX_ITERATIONS` contém valor não-numérico, negativo ou zero
- **THEN** o sistema SHALL usar o padrão 25 e registrar warning no log

### Requirement: Resiliência a falhas do MCP e API
O sistema SHALL tratar indisponibilidade do MCP Server abortando a análise e atualizando o relatório para INCOMPLETO. A falha SHALL ser registrada no log sem interromper o loop de coleta.

#### Scenario: MCP Server indisponível
- **WHEN** o MCP Server Kubernetes não está acessível durante a análise
- **THEN** a análise SHALL ser abortada, o relatório SHALL ser atualizado para INCOMPLETO e o erro SHALL ser registrado no log
