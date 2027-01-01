# G05 event grouping and gold relevance verification

**Status:** READY_FOR_REVIEW. Ferdaws accepted G04 and authorized G05 on 2027-01-01 UTC. The base revision is `e8eb422`. Codex authored the baseline and regression fixtures. Independent label review and owner acceptance of G05 are pending.

## Reproduce

```powershell
py -3.13 -m goldar.events --demo
py -3.13 -m goldar.events
py -3.13 -B -m unittest discover -s tests -v
```

The [labeled fixture](../../../goldar/g05-demo.json) is synthetic, with English and Turkish examples. The [README visual](../../assets/g05-classification.png) shows the replay output. It is a visualization of the CLI results.

The rules identify a small set of gold market, gold reserve, monetary policy and inflation headlines. Awards and medals are hard negatives. Rumors, mixed topics and unsupported context enter review. A classification is an assessment of topic relevance. Direction, surprise, and materiality still require separate evidence.

Live Fed releases group by canonical approved URL. For the replay, a reviewed reference groups reports describing the same underlying event. Unanchored, positively classified headlines group only with a matching normalized title, category, entity, and publication day in UTC. This can miss paraphrases. Missing publication or lineage limits grouping and corroboration. Two copies of one originating report count as one known origin. Opposing rate claims remain visible together on a disputed candidate.

## Verification

| Check | Observed |
|---|---|
| Offline Windows suite | PASS · 52 tests on Python 3.13.7. The G05 suite covers labels, origin counts, distinct official release IDs, conflict, cutoff eligibility, revision replay, restart, older snapshots and retention. |
| Labeled replay | PASS · 12 synthetic reports produced nine candidates. Three direct, one indirect, two unrelated and three need review. The Fed pair retained two evidence references with one known origin. Opposing ECB claims stayed linked as disputed. These cases establish regression behavior only. |
| Actual Fed path · 19:17:40 UTC | PASS · One approved RSS intake stored three in-window releases and filtered 12 expired entries. G05 produced separate rate-policy, minutes and projections candidates. All three were indirect with pending verification. A second local run added zero revisions and a separate history call recovered the first persisted revision and its evidence ID. |
| Clean GitHub checkout | PASS · A clean Windows clone at `56fcc89` reproduced all 52 tests and the README visual. |
| Hosted Windows CI | PASS · The pinned Python 3.13.7 Windows workflow passed the offline suite at `56fcc89`. [GitHub Actions run 53186879524](https://github.com/Ferdaws-c/goldar/actions/runs/53186879524). |

This evidence covers the G05 portions of FR-03 / T-03, FR-04 / T-04 and FR-05 / T-05. It does not establish classification performance on a production corpus. See the [handoff](../STATE.md).
