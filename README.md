# Goldar

**Gold-market news, with the evidence one click away.**

![Goldar Source Desk showing saved releases, feed freshness, and next intake time](docs/assets/source-desk.png)

*Windows Source Desk with demo data.* [G04 is ready for review](docs/build/evidence/G04-source-desk.md).

## Run on Windows

From the checkout root, save a Fed feed batch and start the dashboard.

```powershell
py -3.13 -m goldar.ingest_fed
py -3.13 -m goldar
```

Open the [Source Desk](http://127.0.0.1:8765/). [Windows setup guide](goldar/README.md)

## Planned workflow

```mermaid
flowchart LR
    accTitle: Goldar's planned source-to-alert workflow
    A["Official sources"] --> B["Group events"]
    B --> C["Check evidence"]
    C --> D["Dashboard and Telegram"]
```

[Roadmap](docs/build/ROADMAP.md) · [Architecture](docs/build/ARCHITECTURE.md) · [Fed example](docs/build/WORKFLOWS.md#worked-fed-example) · [Build guide](docs/build/README.md)

**Team** · Ferdaws Qaem and Mohamad Amer Altesheh
