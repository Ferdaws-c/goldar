# Current handoff

| Item | Evidence |
|---|---|
| Repository | `https://github.com/Ferdaws-c/goldar`. G01 branch base is `603425d` on `main`. |
| Current stage | [G00](evidence/G00-discovery.md) is ACCEPTED by the owner. [G01](modules/G01.md) is READY_FOR_REVIEW. The app passed local clean-checkout verification and Windows CI. See the [G01 evidence](evidence/G01-windows-setup.md). |
| Documentation change | The [build guide](README.md) owns the current architecture, contracts and roadmap. The original pages now link to those references. Product requirement IDs and priorities carry forward. [G00 discovery evidence](evidence/G00-discovery.md) remains available for review. |
| Existing RAG | The separate Multi-Agentic RAG project is a reuse candidate. Ownership, licence, corpus rights, runtime compatibility and reusable interfaces are unverified for Goldar. |
| Live access | G00 verified unauthenticated Fed calendar and monetary-policy RSS reads from the Windows host. Provider admission, continued access, live quotes and Telegram remain separate gates. |
| Open gates | Review the Windows app and its reproducible checks. Confirm the feed admission record before enabling the G02 collector. See [risk register](DECISIONS_AND_RISKS.md#risk-register). |
| Next decision | Ferdaws or Amer reproduces the G01 setup and reviews its evidence. Ferdaws records G01 acceptance and separately authorizes G02. |

## Evidence record for future sessions

Record module and requirement IDs, Git revision, environment and UTC time, exact command or observation, expected and actual result, outcome, redacted log or fixture reference, limitations, author and independent reviewer.

Status vocabulary: PROPOSED, IN_PROGRESS, BLOCKED, READY_FOR_REVIEW, ACCEPTED. Record why evidence is missing and what will resolve it. Track scope approvals, reviewer findings and release acceptance as separate entries.
