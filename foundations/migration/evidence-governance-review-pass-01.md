# Pass 4.2 — Evidence, acceptance and resources

Status: preliminary semantic review, not normative approval.
Base: 8907d15be24296cb43d18e5a8d85389e883aa3673ff5fc8a77aa78ab59283083.
Sources: docs/decisions.md D-003–D-007; foundations/README.md F1–F7; foundations/normative-transition-draft.md.

| Decision | Foundations | Coverage | Retain explicitly |
|---|---|---|---|
| D-003 | F2.4 F5 | Partial | Adaptive rigor; independent evidence; strongest useful formalization preference and motivation; no prescribed sequence; policy limits; unresolved prover, budget, agent count and per-requirement rigor |
| D-004 | F2.4 F5 | Partial | Mechanism-based independence; candidate mechanisms not mandatory architecture; second reviewer insufficient; executor control of criteria/data defeats independence; unresolved trust model, shared errors, evidence types and isolation |
| D-005 | F2.4 F5 | Partial | Verifiable criterion for every accepted requirement; explicit gap rather than invented metric; machine proof priority candidate, policy-governed obligation and search depth; other independent evidence; no mislabeling; method limits and reasons for rejecting stronger methods; prover failure or budget not impossibility; open triggers and cost-benefit rules |
| D-006 | F2.3–5 F4 | Partial | Separate risk acceptance, criterion changes and proof; no unauthorized DONE; requirement-level VERIFIED/UNVERIFIED/BLOCKED/EXHAUSTED distinct from task status; traceable stopping grounds; executor not final judge; authorized suspension not closure; separate decisions on resources, abandonment and requirement changes; external operation-level authorization; no self-escalation; independent evidence for all mandatory criteria; retain unresolved risk, authority, effort and lifecycle details |
| D-007 | F1 F2.5 F7 | Partial | Fixed, staged and goal-priority resource modes, combinable; user/task/deadline/priority context; no override of limits; authorized mode changes only; staged progress and blocker review; no UNVERIFIED-to-DONE conversion; effort checks in every mode; settings hierarchy only candidate; retain unresolved defaults, inheritance, switching and progress metrics |

Foundations explicitly retains D-003–D-007, and transition draft proposes preservation. Partial standalone coverage is not a current repeal or regression. Do not replace these decisions with Foundations summaries.

Scope-extension risks (not established contradictions): human bottleneck reduction must not bypass acceptance; efficiency must not bypass required evidence; autonomy and inferred/anticipated intent must not expand authorization; adaptation must not silently change criteria; broader domains must not force mathematical proof on unsuitable properties.

Candidate disposition: retain D-003–D-007 in full for current transition; assess domain-specific applicability separately, without changing normative force. Preserve all open questions. D-007 reference clarification in package A remains a candidate.

Limitations: no exhaustive atomic mapping or independent review; no original intent reconciliation yet. No normative edits. Next: D-008–D-014, then D-016–D-017 and final-material requirements, followed by intent and reverse-obligation review.
