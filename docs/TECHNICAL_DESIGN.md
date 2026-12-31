# Technical Design

Use this page to find the current technical specification. For schemas, field names, and API routes, use the [interfaces and data contracts](build/CONTRACTS.md). The contracts define source permissions, UTC timestamps, eligibility cutoffs, event revisions, findings, informational alerts, and the durable outbox.

| Design question | Current reference |
|---|---|
| Which modules own the code and what must they prove? | [Module cards](build/modules/README.md) |
| How are agent findings checked and routed? | [MultiAgentic RAG design](build/ARCHITECTURE.md#multiagentic-rag-design) and [alert policy module](build/modules/G10.md) |
| How do scheduling, retries, and Telegram delivery work? | [Event workflows](build/WORKFLOWS.md), [monitoring](build/modules/G11.md), and [delivery](build/modules/G12.md) |
| How do we verify performance, grounding, recovery, and security? | [Verification and acceptance](build/VERIFICATION.md) |
| What source restrictions or open choices apply? | [Source registry](build/SOURCES.md) and [decisions and risks](build/DECISIONS_AND_RISKS.md) |

Use `EventAlert` and `GET /alerts` when implementing the core alerting interface. The conditional `PaperSignal` belongs to the paper simulation extension. Confirm the active module and reviewed contract before writing code.
