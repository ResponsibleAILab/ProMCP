## ProMCP: Profiling Token and Latency Costs in MCP-Based LLM Agents

ProMCP extends MCP with **end-to-end pipeline tracing**, **token-level accounting**, and **latency analysis**, enabling reproducible measurement of these hidden costs.

## Overview

The Model Context Protocol (MCP) standardizes communication between **LLMs** and **external tool servers**, allowing LLMs to act as tool-using agents. Existing evaluations primarily emphasize task success offering limited insight into where bottleneck is actually incurred.

ProMCP makes MCP execution observable by instrumenting the full communication pipeline. It evaluates MCP under three deployment topologies—**L-CUST**, **C-CUST**, and **C-OTS** to isolate how orchestration and deployment choices affect token usage and latency across local, cloud, and GUI-based environments.

## MCP Architecture

The system builds on the standard Model Context Protocol (MCP) architecture with lightweight instrumentation for observability:

- **MCP Host**: Performs reasoning, generates tool-use plans, and synthesizes final responses.
- **MCP Client**: Orchestrates execution by validating plans, serializing JSON-RPC messages, and managing server connections.
- **MCP Server**: Exposes tools and resources, executes tool logic, and returns structured results.

To enable analysis beyond task success, the architecture is augmented with two monitoring components:

- **Token Tracking Module (TTM)**: Records token usage across all the six stages.
- **Latency Monitoring Module (LMM)**: Captures timestamps, supporting reproducible analysis for latency.

Together, these components preserve MCP’s original design while making protocol-level cost and behavior explicitly observable.

![alt text](images/mcp_architecutre.jpg)

##  Token-Level Tracing

We introduce a **Token Tracking Module (TTM)** that logs token usage across six critical communication stages:

1. **User → LLM**  
2. **LLM → MCP Client**  
3. **Client → MCP Server**  
4. **Server → Tools**  
5. **Tools → LLM**  
6. **LLM → Final Answer**

##  Protocol Payload Capture

This project logs every message exchanged via MCP:

- Handshake and capability listing  
- Tool schemas  
- Tool calls  
- Tool results  
- LLM prompts and completions  
- Client-side and server-side timestamps  
- JSON-RPC messages  
- Reconstructed GUI logs (for Claude Desktop)

This provides full transparency and enables reproducible experiments.

## Experimental Setup

### Benchmarks and Workloads
We evaluate ProMCP on two MCP benchmark suites:

- **MCP-Bench**: Tasks constructed against **real MCP servers and production-grade tools**, designed to stress tool discovery, schema parsing, and orchestration under heterogeneous tool metadata and mixed I/O signatures.
- **MCP-Universe**: Longer, open-ended queries that emphasize **multi-step planning**, **large tool responses**, and **end-to-end context management** across realistic agent workflows.

In total, our experiments integrate **20 MCP servers** exposing **169 tools** spanning domains such as research, finance, geospatial analysis, and scientific computing.

### LLM Deployment Topologies
We profile MCP behavior across three distinct deployment topologies:

1. **L-CUST (Local + Custom Client)**  
   - Locally hosted LLMs served via **Ollama**  
   - A **custom MCP client** implemented using **FastMCP**
     
2. **C-CUST (Cloud + Custom Client)**  
   - Cloud-hosted LLM accessed via the **API**
   - A **custom MCP client** implemented using **FastMCP**  
   - Each query triggers **two LLM invocations**:  
     (i) tool planning and orchestration, and  
     (ii) final answer synthesis conditioned on tool outputs  
   - API credentials (e.g., `ANTHROPIC_API_KEY`) are supplied through environment variables

3. **C-OTS (Cloud + Off-the-Shelf Client)**  
   - Cloud LLM instantiated through hosts supporting MCP connectors (**Claude Desktop**)  
   - Token usage and message traces are **reconstructed from export artifacts** (e.g., `conversations.json`)

## Extending the Framework

### Add a New Tool
1. Add tool configuration to `server_config.json`  
2. Start the MCP server  
3. The client auto-discovers the server  
4. Planner incorporates it into its tool-selection space  

### Add a New LLM Backend
Implement a new class in:

`llm_backends/provider.py`

and register it in the `factory.py`

