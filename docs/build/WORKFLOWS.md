# Event workflows

## Scheduled event and notification

```mermaid
sequenceDiagram
    participant Cal as Calendar
    participant W as Worker
    participant R as RAG and validator
    participant P as Alert policy
    participant T as Telegram outbox
    participant U as Dashboard
    Cal->>W: Scheduled release and event key
    W->>W: Save eligible pre-release context and increase monitoring within quota
    W->>R: Normalize and cluster source reports
    R->>R: Retrieve official evidence available at the cutoff
    R->>P: Evidence bundle and validated findings
    alt Material verified event
        P->>U: Store event revision and approved alert
        P->>T: Queue alert with destination and expiry
        T->>T: Check opt-in and expiry, send and record result
    else Conflicting or insufficient evidence
        P->>U: Store review state, reasons and missing evidence
    end
    W->>W: Reconcile revisions and return to routine monitoring
```

Monitor scheduled and unscheduled events through the same evidence pipeline. Scheduling states are independent from verification states. Scheduled events may be tracked, elevated or resolved. Claims may be pending, verified, disputed or rejected. A burst of duplicate articles can increase investigation priority while the same underlying claim stays pending. Cancellation updates the schedule. A source correction creates a new revision with its own availability time and can issue a clearly identified correction alert.

## News classification and routing

| Case | Classifier and RAG work | Policy outcome |
|---|---|---|
| Central bank reports new gold purchases | Resolve the institution, compare to the previous reporting period, and cite the original release. Separate a new purchase from a restatement of reserves. | Display a verified brief. Send an alert if material. |
| Unexpected Fed change | Classify as indirect monetary-policy relevance. Compare against an eligible timestamped expectation and retrieve contemporaneous context. | Publish what is verified. Mark surprise unknown when entitled consensus is unavailable. |
| “Gold award” | Resolve the term in context and mark unrelated. | Retain a reason or aggregate metric within the approved retention policy. Suppress alerts. |
| Unverified peace talks | Cluster repeats, inspect source independence and retrieve corroboration. | Show pending or disputed evidence. Withhold a verified alert until the gate passes. |

## Worked Fed example

All values and timings below are [synthetic fixture data](examples/fed-replay.json). They illustrate acceptance behavior without implying a live feed, a measured delivery delay or an approved forecast.

| Time (UTC) | Data or action | Output |
|---|---|---|
| 17:00 | Calendar identifies 18:00 release. A fixture records an expected hold at 4.50–4.75%. | Dashboard shows scheduled event and stored expectation. |
| 18:00 | Official-source fixture reports a cut to 4.25–4.50%. It becomes available at 18:00:04. | Event changes to verified only when evidence checks pass. |
| 18:00:06 | RAG cites the release, compares it with the pre-release expectation, and groups mirror articles. | Policy queues one news alert. Example: “Fed cuts 25 bp to 4.25–4.50%. Market expectation was a hold. Source: FOMC statement.” |
| 18:10 | A duplicate headline or conflicting secondary report arrives. | Duplicate creates no new alert. A conflicting claim appears with its status. |
| 18:20 | **Extension replay only.** Approved forecast fixture is +0.45% gross over one trading day, round-trip cost 0.12%, net expected +0.33%. Quote at 18:19:54 is six seconds old. | If illustrative policy requires a quote within 30 seconds, at least +0.20% net benefit, and the exposure checks pass, emit a paper BUY with a separate expiry at 18:35. A quote from 18:19:10 instead yields NO_SIGNAL. |

For the demo market context, omit feeds whose use remains unapproved or show fixture values with a visible label. Gold can react differently under similar announcements. The news alert reports the verified event. Paper decisions follow their own approved model and risk checks. The paper-order service handles any simulated fill.

At 18:25 the fixture adds a correction. A replay at the earlier decision time still sees the earlier evidence snapshot. A new decision can reference the correction only from its eligible availability time.

## Recovery and correction

- **Connector outage:** Preserve its last successful timestamp, show stale or offline status, resume the durable cursor, and keep missing intervals identifiable.
- **Invalid agent result:** Validate the schema, allow only configured retries, and return a safe failure state. Keep verified source facts visible when they remain eligible.
- **Delayed Telegram send:** Recheck opt-in, revision and expiry before each attempt. Honor provider retry limits. Record an unknown state when transport fails after Telegram may have accepted a message.
- **Corrections:** Write an immutable new revision, link the prior record, reevaluate materiality, and send a correction only when the policy permits it.

See [module cards](modules/README.md), [contract records](CONTRACTS.md), and [replay/evaluation](VERIFICATION.md).
