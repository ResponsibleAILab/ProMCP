# LLM Evaluation Card (Reproducibility-Focused)

## 1) Scope and Intended Use
This card documents the inference/runtime configuration used by this repository for token/latency evaluation, with emphasis on variables that materially affect measured latency and token counts.

Primary code paths covered:
- `llm/provider.py`
- `llm/factory.py`
- `agent/executor.py`
- `config/benchmark_config.yaml`
- `config/config_loader.py`
- `mcp_modules/server_manager.py`
- `mcp_modules/server_manager_persistent.py`
- `mcp_modules/tool_cache.py`

## 2) Model and Provider Inventory
### 2.1 In-code providers (C-CUST / L-CUST)
Configured dynamically via environment variables in `llm/factory.py`.

- Azure OpenAI: `o4-mini`, `gpt-4o`, `gpt-4o-mini`, `o3`, `gpt-5`
- OpenRouter: `mistralai/mistral-small-3.2-24b-instruct`
- OpenAI-compatible endpoints (env-driven):
  - `llama-4-maverick`
  - `llama-3-2-90b`
  - `llama-3-3-70b`
  - `llama-3-1-70b-instruct`
  - `llama-3-1-70b-dev`
  - `llama-3-1-8b`
- Ollama local models: `OLLAMA_MODELS` (fallback default: `llama3:latest`)

### 2.2 Anthropic / Claude coverage
- Topology-level support is documented in `README.md` under C-OTS: Claude Desktop host with MCP connectors.
- In this code path (`llm/factory.py`), there is currently **no direct Anthropic SDK provider implementation**.
- Therefore:
  - Anthropic/Claude can be part of evaluation in C-OTS (external client path).
  - Anthropic parameters are not controlled by this repository unless a direct Anthropic provider is added.

## 3) Inference Parameters (LLM Decoding)
### 3.1 Explicitly set
- `max_tokens`/`max_completion_tokens`: set per call.
  - Planning: `llm.planning_tokens = 12000`
  - Format correction: `llm.format_conversion_tokens = 8000`
  - Summarization: `llm.summarization_max_tokens = 10000`
  - Final synthesis: `llm.synthesis_tokens` if defined; else fallback to `llm.summarization_max_tokens` (default 10000)
  - Fallback summarizer in `agent/executor.py`: `3000`

### 3.2 Not explicitly set in current code
- `temperature`: not passed to `chat.completions.create(...)`
- `top_p`: not passed
- `presence_penalty`: not passed
- `frequency_penalty`: not passed
- `seed`: not passed

Interpretation: provider/model defaults apply for these unset parameters.

### 3.3 Token parameter mapping
From `llm/provider.py`:
- Uses `max_completion_tokens` for selected Azure models:
  - `o1-preview`, `o1-mini`, `o4-mini`, `o3-mini`, `o3`, `gpt-4o`, `gpt-4o-mini`, `gpt-5`
- Uses `max_tokens` otherwise.

## 4) Streaming, Buffering, and Output Path
### 4.1 LLM streaming
- LLM calls in `llm/provider.py` do not set `stream=True`.
- Effective behavior is non-streaming completion retrieval for in-code LLM calls.

### 4.2 MCP transport streaming
- MCP HTTP requests advertise and parse `text/event-stream` in:
  - `mcp_modules/connector.py`
  - `mcp_modules/server_manager.py`
  - `mcp_modules/server_manager_persistent.py`
- This concerns MCP server-client transport; it is distinct from LLM token streaming.

### 4.3 C-OTS bottleneck interpretation note
For C-OTS (Claude Desktop), buffering and UI/client-side stream handling are external to this repo and can materially shift end-to-end latency. Those client settings should be logged separately when claiming output bottlenecks.

## 5) Timeout and Retry Policies
### 5.1 LLM call-level (`llm/provider.py`)
- Retries: max 3 attempts
- Backoff: exponential (`1s`, `2s` waits)
- Content-filter errors: fail-fast (no retry)
- Per-request timeout: not explicitly set in `chat.completions.create(...)`

### 5.2 Execution-level (`config/benchmark_config.yaml`)
- `execution.task_timeout = 5000` seconds
- `execution.task_retry_max = 3`
- `execution.retry_delay = 5` seconds
- `execution.max_execution_rounds = 2`
- `execution.server_semaphore_limit = 20`

### 5.3 MCP connection-level
- `mcp.connection.http_timeout = 60` seconds
- `mcp.connection.tool_discovery_timeout = 10` seconds
- `mcp.connection.server_startup_timeout = 30` seconds
- `mcp.connection.health_check_timeout = 2` seconds
- `mcp.connection.process_wait_timeout = 5` seconds
- `mcp.connection.batch_timeout = 60` seconds

## 6) Concurrency and Scheduling
- Tool execution is split into sequential-only vs concurrent groups in `agent/executor.py`.
- Concurrent calls are gated with per-server semaphores (`server_semaphore_limit`).
- Optional concurrent summarization controlled by `benchmark.concurrent_summarization` (default `true`).

These settings directly affect queueing delay and measured end-to-end latency.

## 7) Caching Policy
From `config/benchmark_config.yaml` + `mcp_modules/tool_cache.py`:
- Cache enabled: `cache.enabled = true`
- Backend: SQLite cache
- Cache dir: `./cache`
- TTL: `cache.ttl_hours = 0` (permanent unless cleared)
- Max size: `cache.max_size_mb = 1000`
- Key strategy: `hash`
- Persistent cache: `true`
- Whitelist: empty means all servers eligible

Important for reproduction: cached runs are not latency-equivalent to cold runs.

## 8) Network and Environment Conditions (What must be reported)
This repo does not automatically capture all network conditions. For reproducible latency claims, report:
- Cloud region of LLM endpoint and MCP servers
- Client machine region and network type
- Median/percentile RTT to model endpoints during runs
- Whether runs were warm-cache or cold-cache
- Background load and concurrency level
- Time window/date of experiments

## 9) Run-Level Metadata Checklist (Recommended to log per run)
- Resolved model/deployment name
- Provider type and base URL/endpoint
- All explicit inference params (`max_tokens` family, and any future `temperature/top_p`)
- Streaming flags (LLM streaming on/off; MCP SSE on/off)
- Retry and timeout settings
- Cache state (`enabled`, `ttl`, warm/cold)
- Concurrency settings (`server_semaphore_limit`, concurrent summarization)
- Task file(s), benchmark mode, and commit hash

## 10) Environment Overrides
Config can be overridden using `BENCHMARK_*` variables in `config/config_loader.py`.
Examples:
- `BENCHMARK_EXECUTION_TASK_TIMEOUT`
- `BENCHMARK_MCP_CONNECTION_HTTP_TIMEOUT`

## 11) Limitations and Action Items
Current limitations for strict reproducibility:
- No explicit `temperature`/`top_p` in LLM calls
- No explicit per-request LLM timeout parameter
- No built-in run manifest that records effective resolved inference/network/cache settings
- Anthropic is not a first-class in-code provider in `llm/factory.py` (C-OTS only via external client)

Recommended improvements:
1. Add explicit `temperature`, `top_p`, and `seed` fields to config and pass them in `llm/provider.py`.
2. Add explicit per-request LLM timeout config.
3. Persist a run manifest JSON next to protocol logs with all effective settings.
4. If Anthropic must be controlled in C-CUST, add a direct Anthropic provider path in `llm/factory.py`.
