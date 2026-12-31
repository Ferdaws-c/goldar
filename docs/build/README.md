# Goldar build documentation

This is a proposed implementation guide for the Goldar repository at base commit `81995e3`. At that revision the repository contains the README and four design documents. Application implementation, product tests and a live pilot are pending. This guide gives the two-person team a sequence for building and demonstrating Goldar.

## Start here

| Document | What it answers |
|---|---|
| [Roadmap](ROADMAP.md) | What can we show after each phase and what small task comes next? |
| [Architecture](ARCHITECTURE.md) and [event workflow](WORKFLOWS.md) | How do sources, agents, policy, dashboard and Telegram connect? |
| [Interfaces and data](CONTRACTS.md) | What are the record shapes, time rules and failure responses? |
| [Module cards](modules/README.md) | What does each module own, depend on and have to prove? |
| [Research and sources](SOURCES.md) | Which references support the design and which feeds still need rights or access checks? |
| [Verification and traceability](VERIFICATION.md) | What tests, pilot evidence and reviewer checks count? |
| [Team and AI workflow](TEAM_AND_AI.md) | How do Ferdaws and Amer split work and hand it off to each other or an AI session? |
| [Decisions and risks](DECISIONS_AND_RISKS.md) | Which choices are proposed, and what could block the project? |
| [Current handoff](STATE.md) | What was actually observed and what remains open? |
| [Final SRS and IEEE documentation](STANDARDS_AND_HANDOFF.md) | How will the team assemble the final standards-aligned document set? |

## Scope and relationship to the baseline

Goldar’s [current product scope](../PRODUCT_REQUIREMENTS.md) is informational decision support. Its MVP ingests permitted sources, groups reports into events, retrieves evidence, explains relevance, increases monitoring around key developments and sends alerts the user can verify. The [existing roadmap](../DEVELOPMENT_ROADMAP.md), [system architecture](../ARCHITECTURE.md) and [technical design](../TECHNICAL_DESIGN.md) provide the starting point. This build guide refines those documents for review. Existing FR-01 through FR-12 IDs carry forward.

Earlier Aurum planning described forecasting and a paper ledger. Goldar keeps those capabilities in [conditional extension phases](ROADMAP.md#conditional-extensions). In the core MVP, “signal” in the older design means an informational alert candidate. The working contract uses **EventAlert** for that object and reserves **PaperSignal** for a separately approved, evaluated extension. Telegram is the proposed outbound channel. Telegram channel sourcing is subject to its own access and AI-use clearance.

The [Fed example](WORKFLOWS.md#worked-fed-example) is the common demonstration thread. Each product phase adds a visible step. Use the same disclosed fixture across demos and keep actual provider checks and pilot results separately labeled.
