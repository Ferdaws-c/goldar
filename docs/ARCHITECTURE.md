# Goldar System Architecture

Goldar is designed as a Windows-local event intelligence system. Approved sources feed a versioned event store. Bounded MultiAgentic RAG tasks retrieve and analyze evidence. Host validation controls what appears on the dashboard and what can be sent to Telegram. See the [current project status](build/STATE.md) for verified evidence.

| View | Current design |
|---|---|
| System context, deployment, trust boundaries and agent roles | [System architecture](build/ARCHITECTURE.md) |
| Scheduled events, classification, corrections, and the Fed-to-Telegram example | [Event workflows](build/WORKFLOWS.md) |
| Data ownership, versioning, and service boundaries | [Interfaces and data contracts](build/CONTRACTS.md) |
| Open decisions, risks, and release checks | [Decision register](build/DECISIONS_AND_RISKS.md) and [verification plan](build/VERIFICATION.md) |

The core MVP publishes evidence-backed informational alerts. The architecture also shows the separately approved research and paper simulation path. Start with the [build guide](build/README.md) to see how the components map to work for the two-person team.
