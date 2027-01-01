# Goldar

**Gold-market news, explained with evidence.**

Goldar is a Windows app in development. Its goal is to group official releases and other permitted news into events, explain why they might matter for gold, and send verified news alerts to opted-in Telegram chats.

> **Current status** · [G02 Fed intake is accepted](docs/build/evidence/G02-fed-rss.md). The G03 [storage command](goldar/README.md#store-fed-records) saves official Fed metadata locally and deduplicates repeated releases.

## Run the Windows app

Start the app from PowerShell at the root of your checkout.

```powershell
py -3.13 -m goldar
```

Open [the local dashboard](http://127.0.0.1:8765/). Press **Ctrl+C** in the terminal to stop. See the [Windows setup guide](goldar/README.md) for the health URL, tested Python build and verification command.

## Planned workflow

```mermaid
flowchart TD
    accTitle: How a source update becomes a Goldar news alert
    A["Read approved sources"] --> B["Group reports and classify gold relevance"]
    B --> C["Retrieve sources and analyze the event"]
    C --> D{"Verified and material?"}
    D -->|Yes| E["Show the event and send a Telegram news alert"]
    D -->|No| F["Record why the alert was held"]
```

**MultiAgentic RAG** gives the AI agents relevant source records to work from. One agent classifies the event, another checks corroboration, and another explains possible effects on gold. Goldar checks the evidence before an alert is sent. See the [full architecture](docs/build/ARCHITECTURE.md).

### Example · A Fed rate decision

Goldar sees the official statement, groups duplicate reports, and compares the announcement with an earlier recorded expectation. If the evidence and alert rules pass, Telegram could show this **simulated** message.

> **Fed lowers the target range by 25 basis points**
>
> New range is 4.25–4.50%. The recorded expectation was a hold at 4.50–4.75%.
>
> Source · FOMC statement

Read the [full Fed walkthrough](docs/build/WORKFLOWS.md#worked-fed-example) for the duplicate and correction cases. Core alerts are informational. [Paper simulation](docs/build/ROADMAP.md#conditional-extensions) is an optional phase with separate approvals and risk checks.

## What we’re building

Each phase ends with a working version the team can demonstrate.

| Phase | What you can see working |
|---|---|
| 1 · Source desk | Read an official feed, open the source link, and see when the feed is stale. |
| 2 · Event explorer | Inspect an event, its evidence, and grouped reports. |
| 3 · Research assistant | Ask why an event matters and open the sources behind the answer. |
| 4 · Event watch | See monitoring increase around a scheduled release and receive a Telegram news alert. |
| 5 · Windows MVP | Run the app locally and see the measured pilot results. |

## Documentation

| Read | What you’ll find |
|---|---|
| [Build guide](docs/build/README.md) | Architecture, contracts, and the two-person AI-assisted workflow |
| [Roadmap and module cards](docs/build/ROADMAP.md) | Small goals, dependencies, and milestone demos |
| [Product requirements](docs/PRODUCT_REQUIREMENTS.md) | Scope, user journey, and requirement IDs |
| [Research and source permissions](docs/build/SOURCES.md) | Official references and access checks |
| [SRS and IEEE documentation plan](docs/build/STANDARDS_AND_HANDOFF.md) | Final deliverables and the evidence they need |

## Team

- **Ferdaws Qaem** · Product, requirements, architecture, and documentation.
- **Mohamad Amer Altesheh** · Engineering, integration, and testing.
