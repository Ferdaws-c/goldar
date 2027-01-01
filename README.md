# Goldar

**Gold-market news, with the evidence one click away.**

![Goldar replay grouping 12 synthetic reports into nine candidates across four relevance labels](docs/assets/g05-classification.png)

*G05 classification replay with synthetic data.* [Source Desk preview](docs/assets/source-desk.png) · [G05 evidence](docs/build/evidence/G05-event-classification.md)

## Run on Windows

Replay the labeled examples from the checkout root.

```powershell
py -3.13 -m goldar.events --demo
```

[Windows setup and saved Fed intake](goldar/README.md)

## Planned workflow

```mermaid
flowchart LR
    accTitle: Goldar's planned source-to-alert workflow
    A["Saved Fed metadata"] --> B["Group releases"]
    B --> C["Label gold relevance"]
    C --> D["Review and verify"]
```

[Roadmap](docs/build/ROADMAP.md) · [Architecture](docs/build/ARCHITECTURE.md) · [Fed example](docs/build/WORKFLOWS.md#worked-fed-example) · [Build guide](docs/build/README.md)

**Team** · Ferdaws Qaem and Mohamad Amer Altesheh
