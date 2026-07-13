# Responses to ACL paper  
Thank you sincerely for dedicating time to offer your insightful feedback.

---

## Responses to Reviewer 177o:

---

> **Reviewer Comment 1**  
> Please provide more reproducing details. Because token and latency results are highly sensitive to prompt construction, decoding parameters, network conditions, caching, and concurrency settings. The paper would benefit from a more complete reproduction “evaluation card,” including LLM inference parameters (e.g., temperature, top-p, max tokens), retry and timeout policies, and whether streaming is enabled. This is particularly important for interpreting the reported C-OTS “output bottleneck,” where streaming and buffering can substantially affect end-to-end latency.

### Table 1: Parameters or settings used in the ProMCP profiling framework.

| Parameter | L-Cust | C-Cust | C-OTS |
|------------|--------|--------|--------|
| **LLM Inference** | | | |
| Temperature (T) | 0.8 | 1.0 | Provider Defined |
| Stream Mode | Disabled | Disabled | Enabled |
| Planning max tokens | 12,000 | 12,000 | Unconstrained |
| Final Answer Synthesis max tokens | 10,000 | 10,000 | Unconstrained |
| **Task Execution** | | | |
| Max Rounds | 10 | 10 | 10 |
| Max Retry Limit | 3 | 3 | N/A |
| Backoff Policy | 1s, 2s | 1s, 2s | N/A |
| Task Timeout | 1,500s | 1,500s | Session Dependent |
| **MCP Transport & State** | | | |
| Discovery Limit | 10s | 10s | - |
| Startup Timeout | 30s | 30s | - |

**Answer:**  
We thank the reviewer for emphasizing the sensitivity of token usage and latency measurements to inference configuration, runtime policies, and environmental factors. We agree that reproducibility requires explicit disclosure of these parameters.

We will include a dedicated Evaluation Card Appendix section in the revised version detailing all inference, runtime, transport, and execution policies used in ProMCP. Table 1 summarizes the configuration used for L-Cust, C-Cust, and C-OTS settings. All configurable parameters of the custom client deployments (L-Cust and C-Cust) are centrally managed through a Config.yaml file.

This includes decoding parameters, retry policies, timeout thresholds, streaming configuration, and concurrency controls.

In our experiments to reflect real-world agentic behavior while isolating protocol overhead, we used provider-defined defaults for temperature (T). We disabled streaming in L-Cust and C-Cust to ensure millisecond-level precision in stage-wise latency attribution by preventing chunked response buffering effects. This allows us to isolate protocol hop latency from token streaming jitter.

All L-Cust and C-Cust experiments were performed sequentially (no parallel task scheduling). Caching was disabled for tool execution to avoid artificially reduced latency.

The observed C-OTS output bottleneck arises from provider-managed streaming and buffering behavior. Because C-OTS operates as a black-box GUI system with streaming enabled, token delivery is fragmented and often delayed by UI buffering policies. We will clarify this distinction in the revision to avoid conflation of transport overhead with UI streaming effects.

---

> **Reviewer Comment 2**  
> Comparing token counts across Mistral, LLaMA, and Claude is inherently inexact due to different tokenizers. As a result, conclusions that directly contrast token statistics across these models within the same tables may blur interpretation. The paper should either restrict token-based comparisons to a single tokenizer or more explicitly qualify cross-model token conclusions.

### Table 2: Comparison of tokenizer behavior across models on MCP-Bench tasks.

| Model | Mean Tokens (µ ± σ) | Tokens/Char | Tokens/Byte | r (vs. LLaMA 3.2) |
|--------|----------------------|-------------|--------------|-------------------|
| Mistral 3.2 | 303.22 ± 114.58 | 0.258 | 0.252 | 0.9948 |
| LLaMA 3.2 | 270.56 ± 97.27 | 0.231 | 0.226 | 1 |
| Claude Sonnet 3.5 | 280.73 ± 95.69 | 0.240 | 0.235 | 0.9972 |

**Answer:**  
We thank the reviewer for highlighting the tokenizer heterogeneity across Mistral, LLaMA, and Claude. We agree that absolute token counts are not directly comparable across models due to differences in subword segmentation schemes and vocabulary construction. To ensure our comparative analysis between LLaMA 3.2, Mistral 3.2, and Claude Sonnet 3.5 is robust, we performed an empirical comparison on the input task prompts of the MCP Bench dataset. Our results in Table 2 reveal a near-perfect linear correlation between the tokenizers, with Pearson coefficients of r ≥ 0.99 calculated by measuring the covariance of per-task token counts across all tasks and normalizing by the product of their standard deviations. This high degree of linearity confirms that the ‘inexactness’ identified is a constant factor rather than a source of interpretation blur. Consequently, the relative performance rankings and latency trends reported in our study remain invariant regardless of the underlying tokenizer.

---

> **Reviewer Comment 3**  
> If it’s possible, realistic scenarios should be considered. Real MCP agents often involve iterative planning loops, retries, and multiple (possibly sequential or parallel) tool calls. A single-pass six-stage decomposition may undercount or misattribute costs in such settings.

**Answer:**  
We appreciate the reviewer’s suggestion to consider more complex, iterative MCP agent behaviors. The tasks in MCP-Bench and MCP-Universe are designed to reflect realistic scenarios involving external tool interactions such as weather APIs, map queries, and other live services. However, in this study we restrict execution to sequential tool calls within a single planning pass. Our primary objective is to isolate protocol-level overhead from the model’s internal reasoning and external tool execution, allowing us to attribute specific token and latency costs to each of the six clearly defined stages of the communication pipeline. Enabling iterative planning loops, dynamic retries, or multi-round replanning would introduce additional sources of variability, including adaptive reasoning depth, context change, and LLM driven control flow changes. Such variability would make stage-wise attribution less stable and confound cross-configuration comparisons.

We will clarify this rationale in the paper and explicitly note that our decomposition framework can be extended to iterative settings, but that the current evaluation focuses on controlled single-pass execution to ensure reproducibility and consistent attribution.

---

## Responses to Reviewer 3yHm:

---

> **Reviewer Comment 1**  
> The paper positions itself as profiling MCP overhead, but much of what is measured appears to reflect client/agent implementation choices rather than protocol-intrinsic costs...

**Answer:**  
We thank the reviewer for raising this important distinction between protocol-intrinsic costs and client/agent implementation behavior.

However, MCP cannot be evaluated in isolation from its deployment. The protocol itself mandates specific communication flows, such as JSON-RPC schema exchanges. By evaluating three distinct topologies, ProMCP isolates ‘implementation noise’ from ‘protocol signals’. This comparison is the only way to establish a quantitative baseline for what the protocol costs. We agree that the large token expansion observed in C-OTS deployments does not arise from the MCP protocol specification itself. It reflects the interaction between MCP tool schemas and the prompt/context management policies of a black-box, provider-managed client which all together constitute the MCP architecture.

---

> **Reviewer Comment 2**  
> The key claim that “Tool execution latency is negligible; planning and schema orchestration dominate” is derived from single-machine evaluation...

**Answer:**  
We thank the reviewer for raising the significance of generalizability. We agree with the reviewer that in production deployments, MCP tools may involve database queries or remote API calls, where external I/O latency can dominate end-to-end execution time. Our experiments intentionally use controlled, single-machine settings with lightweight tasks on real world tools to isolate MCP-intrinsic overhead from such external factors.

The primary contribution of our work is to systematically profile and decompose the internal costs of MCP orchestration. Specifically, we (i) break down latency across planning, schema handling, and tool invocation stages, (ii) quantify token and serialization overhead introduced by tool schemas, and (iii) provide a reproducible methodology for measuring orchestration-level costs across client settings.

---

> **Reviewer Comment 3**  
> All experiments run on a single Windows 11 workstation. Network variability, cold-start behavior, and concurrency contention are not systematically evaluated...

**Answer:**  
We thank the reviewer for their comment and acknowledge the limitation that our experiments do not evaluate network variability or concurrency stress testing. Our current study is scoped to isolate and attribute token and latency overhead within the MCP Host–Client–Server pipeline. As described in Section 4.3, the single-machine setup ensures reproducible, fine-grained instrumentation across the six execution stages. Importantly, we explicitly log and separate session initialization (initialize handshake and tools/list discovery) from steady-state query execution, allowing us to distinguish cold-start costs from warm execution behavior. While cloud-based configurations inherently include real network latency, we did not introduce artificial jitter or multi-user concurrency loads, as throughput degradation under contention is orthogonal to our primary goal of protocol-level cost attribution. We acknowledge these limitations and view controlled network perturbation, and concurrency stress testing as important directions for future work.

---

## Responses to Reviewer VVPm:

---

> **Reviewer Comment 1**  
> No quality/accuracy outcomes are reported...

### Table 3: Tool call, execution accuracy and quality scores on 100 tasks

| Setting | Model | Tool Call Accuracy | Execution Success | Score (1–5) |
|----------|--------|--------------------|-------------------|-------------|
| L-Cust | Mistral 3.2 | 85 | 81 | 4.06 ± 0.22 |
| L-Cust | LLaMA 3.2 | 91 | 87 | 4.52 ± 0.15 |
| C-Cust | Claude Sonnet 3.5 | 92 | 89 | 4.64 ± 0.08 |
| C-OTS | Claude Sonnet 3.5 | 100 | 100 | 4.91 ± 0.10 |

**Answer:**  
We appreciate the reviewer’s focus on the critical link between system efficiency and task accuracy. To connect our efficiency profiling to quality outcomes, we performed an accuracy audit of 100 tasks...

(remaining text unchanged)

---

> **Reviewer Comment 2**  
> The experiment is difficult to reproduce due to the lack of numerous implementation details...

### Table 4: Sample of MCP servers and tools used in MCP-Bench and MCP-Universe experiments.

| MCP Server | Tools |
|-------------|--------|
| Wikipedia | search wikipedia, get article, get summary, summarize article for query |
| Paper Search | search arxiv, search pubmed, search google scholar |
| FruityVice | get fruit nutrition |
| NASA Data | get astronomy picture of day, get asteroids feed |
| Scientific Computing | add matrices, subtract matrices, delete matrices, multiply matrices |
| Medical Calculator | bmi bsa calculator, map calculator |
| Reddit Fetcher | fetch reddit hot threads, fetch reddit post content |
| Call for Papers | get events |
| Movie Recommender | get movies |
| Car Price Evaluator | get car brands, search car price, get vehicles by type |
| Date | fetch date |
| Hugging Face | search models, search datasets, get model info |
| Game Trends | get epic free games, get epic trending games, get steam top sellers |

**Answer:**  
We agree that detailed implementation notes regarding the tools and software environment are essential for full reproducibility...
