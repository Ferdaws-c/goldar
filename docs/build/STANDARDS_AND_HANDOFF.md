# Final SRS and IEEE documentation

Maintain these working documents during implementation. Assemble the final Software Requirements Specification (SRS) and companion documentation at G15 using verified project evidence and the faculty’s required format. This is an alignment plan based on published standard scopes. The team must use authorized editions and verify any required conformance clauses before claiming them.

| Final deliverable | Reference and source material | Owner and check |
|---|---|---|
| Software Requirements Specification | [ISO/IEC/IEEE 29148:2018](https://www.iso.org/standard/72089.html). Use [PRD](../PRODUCT_REQUIREMENTS.md), [contracts](CONTRACTS.md), [traceability](traceability.csv) and the scope decisions. | Ferdaws drafts; Amer verifies that each requirement is singular, testable and linked to acceptance evidence. |
| Architecture description / technical design | [ISO/IEC/IEEE 42010:2022](https://www.iso.org/standard/74393.html). Use [architecture](ARCHITECTURE.md), [workflows](WORKFLOWS.md), module cards and decisions. | Amer maintains technical views; Ferdaws checks stakeholder concerns, boundaries, rationale and diagram consistency. |
| Verification plan, case specs and report | [ISO/IEC/IEEE 29119-3:2021](https://www.iso.org/standard/79429.html). Use [verification matrix](VERIFICATION.md), actual logs, case outcomes, anomalies and review. | Both review reproducibility and sign acceptance for verified outcomes. |
| Quality and operations record | [ISO/IEC 25010:2023](https://www.iso.org/standard/25010), [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) and release notes. | Map the selected quality concerns to measured outcomes, owners and limitations. |

## SRS outline

1. Document control, authors, revision, scope, definitions and references.
2. Stakeholders, product context, user goals, operating assumptions and exclusions.
3. Functional requirements with stable IDs and priority. Use one `shall` statement per requirement.
4. External interfaces, data contracts, constraints and quality requirements with measurable checks.
5. Requirements-to-test traceability and acceptance conditions.
6. Known limits, unresolved or deferred decisions, dependencies and approval sign-off.

## Final cross-check

- Fix the release revision and record the edition or course template used. If the institution mandates an IEEE 830 layout, follow that submission template and describe the separate reference used for requirements engineering.
- Reconcile the problem statement, built features, optional features and evidence. Keep personal identifiers, credentials and raw licensed data out of shared appendices.
- For every in-scope requirement, show a verification method and outcome. Record out-of-scope, blocked and open items explicitly.
- Validate diagram labels against source code and actual routes. Include nominal and failure paths. Add architecture decisions, source rights, performance measurements and limitations.
- Attach the final test records and reproduction commands. Record reviewer and owner acceptance. Keep the report dated and reproducible from the tagged revision.
