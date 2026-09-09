# Offline executor regression tests

From the repository root, using Python 3.12:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

The tests exercise `TaskExecutor.execute` with the real planning, JSON parsing,
tool dispatch, state updates, and synthesis code. Scripted completion responses
and an in-memory MCP tool double replace the external services; no model API
credentials or running MCP servers are needed.

Round-count cases cover exhausting one- and two-round budgets, early stopping,
empty plans, multiple tool calls within one round, a tool error, and a zero-round
budget. These are software regression tests, not a reproduction of the paper's
model-quality, token, or latency results.
