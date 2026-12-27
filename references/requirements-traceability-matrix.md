# Bharat LegalOS — Requirements Traceability Matrix & Gap Analysis

**Generated:** `2026-12-26`  
**Skill Version:** `bharat-legalos-autonomous-builder` V2.0  
**Purpose:** Gives any agent harness an exact, verified view of what is **built & tested** vs **partial** vs **not started** across all **20 Functional Requirements (`REQ-*`)** and **9 Non-Functional Requirements (`NFR-*`)**.

> **Status Definitions:**
> - `IMPLEMENTED_VERIFIED` — Working code + automated test + (where UI exists) live browser validation passed.
> - `PARTIAL` — Core guard/schema/slice exists and passes tests, but full domain breadth or UI/API workflow is pending.
> - `NOT_STARTED` — Specified in research/PRD; implementation not yet begun.

---

## 1. Functional Requirements Coverage (`20 REQ-*`)

| REQ ID | Priority | Domain | Status | Built Surface / Evidence | Automated Test | Remaining Work for Full Production |
|---|---|---|---|---|---|---|
| `REQ-AUTH-001` | P0 | D19 | `PARTIAL` | `rbac_gates.py`, header mock auth in `server.py` | `test_core_guards.py`, browser `403` check | Real SSO/JWT + MFA + DB-backed session revocation + ethical-wall join table |
| `REQ-CORE-001` | P0 | D05 | `IMPLEMENTED_VERIFIED` | `db.py` (`clients`/`entities`), `services.py` (`incorporate_entity_with_triggers`), Client 360 tab | `test_platform_integration.py`, browser Client 360 | Full KYC vault, director/beneficial-owner graph, edit/search UI |
| `REQ-AUD-001` | P0 | D19 | `IMPLEMENTED_VERIFIED` | `audit_logs` + DB triggers (`trg_audit_no_update`, `trg_audit_no_delete`), Audit tab | `test_platform_integration.py` | Cryptographic hash chaining + AI prompt/token trace capture |
| `REQ-RAG-001` | P0 | D01 | `PARTIAL` | `legal_provisions` + bi-temporal `search_legal_provisions` (`PROPOSED` hidden by default) | `test_platform_integration.py`, browser search check | PostgreSQL `pgvector` + BM25 RRF + full verified statute corpus (`GAP-001`–`GAP-003`) |
| `REQ-AGT-001` | P0 | D19 | `PARTIAL` | Non-bypassable Steps `5/7/8` gate checks + Approval Queue UI | `test_core_guards.py`, `test_platform_integration.py`, browser `403` | LangGraph durable checkpointer + 4 Specialist Pods + `interrupt_before` wiring |
| `REQ-ADV-001` | P0 | D02 | `PARTIAL` | `matters` + `resolve_criminal_regime` (`IPC`/`BNS`), Matters tab | `test_platform_integration.py`, browser Matters tab | Conflict-check gate, cause-list sync, limitation countdowns, BSA evidence checklist |
| `REQ-GST-001` | P0 | D06 | `PARTIAL` | Seeded `GSTAT` obligation + `legal_provisions` Order `156/2026` | `validate_phase3.py` | GSTR-1/2B/3B reco engine, mismatch queue, notice/ARN tracker, GSTAT appeal timer |
| `REQ-TAX-001` | P0 | D07 | `PARTIAL` | `resolve_income_tax_period_schema` (`LEGACY_AY_PY_1961` vs `UNIFIED_TAX_YEAR_2025`) | `test_core_guards.py`, `test_platform_integration.py` | ITR/TDS/advance tax filing workflows, reassessment & appeal tracker |
| `REQ-ROC-001` | P0 | D05 | `PARTIAL` | Incorporation trigger creates D09 task + `WF-CS-001` seed | `test_platform_integration.py` | V2 vs V3 form routing matrix, DIN/DSC expiry alerts, SRN capture |
| `REQ-DPDP-001` | P0 | D18 | `PARTIAL` | `consents` table + `record_consent_withdrawal` + `resolve_dpdp_enforcement_stage` | `test_core_guards.py`, `test_platform_integration.py` | Privacy notice versioning UI, grievance/erasure SLA, 6-hr CERT-In breach timer |
| `REQ-CA-001` | P1 | D08 | `NOT_STARTED` | Spec & workflow only (`WF-CA-001`) | None | `TallyPrime`/`BUSY`/`Zoho Books` CSV/XML importer (debit==credit validator), BRS, UDIN tracker |
| `REQ-CS-001` | P1 | D09 | `NOT_STARTED` | Spec & workflow only (`WF-CS-001`) | None | Board/AGM/EGM wizard, SS-1/SS-2 notice-period validator, statutory registers |
| `REQ-LAB-001` | P1 | D14 | `PARTIAL` | `resolve_labour_code_status` + incorporation D14 task tagged by `state_code` | `test_core_guards.py` | 6-state Labour Code Rules matrix (`GAP-002`), EPFO/ESIC/POSH trackers |
| `REQ-LIC-001` | P1 | D12 | `PARTIAL` | Incorporation D12 task created with `state_code` | `test_platform_integration.py` | `licenses` table + 90/60/30-day renewal escalation + UI tab |
| `REQ-BNK-001` | P1 | D10 | `NOT_STARTED` | Spec & workflow only (`WF-BNK-001`) | None | LSR/title chain, CERSAI/CHG-1 sync, Sec 138 & SARFAESI 60-day timer, DRT docket |
| `REQ-TND-001` | P1 | D13 | `NOT_STARTED` | Spec & workflow only (`WF-TND-001`) | None | GeM/CPPP bid tracker, Client 360 eligibility auto-pull, human-locked pricing gate |
| `REQ-BILL-001` | P1 | D08 | `NOT_STARTED` | Spec only (`REQ-BILL-001`) | None | Retainer/time/fixed billing, govt-fee pass-through separation, GST invoice UI |
| `REQ-CMA-001` | P2 | D08 | `NOT_STARTED` | Spec & workflow only (`WF-CMA-001`) | None | Cost records, CTA threshold check, board-approval lock on `CRA-4` |
| `REQ-IBC-001` | P2 | D15 | `NOT_STARTED` | Spec only (`REQ-IBC-001`) | None | Sec 8/7/9/10 tracker, moratorium flag, CoC voting, 180/270/330-day CIRP clock |
| `REQ-IP-001` | P2 | D16 | `NOT_STARTED` | Spec only (`REQ-IP-001`) | None | Trademark/Patent/Copyright docket, FER reply & 10-year renewal alerts |

---

## 2. Non-Functional Requirements Coverage (`9 NFR-*`)

| NFR ID | Category | Current Status | Evidence / Gap |
|---|---|---|---|
| `NFR-SEC-001` | Tenant Isolation | `PARTIAL` | App-layer + repository tenant filtering verified; PostgreSQL native RLS DDL pending cloud/local Postgres |
| `NFR-SEC-002` | Encryption & Privacy | `PARTIAL` | DPDP phased status resolver + consent withdrawal built; TLS 1.3 / AES-256 / KMS required for prod |
| `NFR-REL-001` | Zero Silent Deadline Failures | `NOT_STARTED` | Dual-redundant scheduler + dead-letter alerting needed (`T18`) |
| `NFR-REL-002` | Availability / DR | `NOT_STARTED` | Multi-AZ + PITR backup drill scheduled for `Phase 10` |
| `NFR-SCL-001` | 2,000+ Client Capacity | `NOT_STARTED` | Synthetic 2,000-client load & supervisor workload sim scheduled for `Phase 10` |
| `NFR-PERF-001` | API Latency (`p95 < 300ms`) | `NOT_STARTED` | Needs benchmark harness under concurrent load |
| `NFR-ACC-001` | Citation Traceability | `PARTIAL` | `source_id` enforced in `legal_provisions`; automated LLM citation-checker pending `T16` |
| `NFR-AUD-001` | Immutable Auditability | `IMPLEMENTED_VERIFIED` | SQLite triggers reject `UPDATE`/`DELETE`; verified by `test_platform_integration.py` |
| `NFR-UX-001` | Clear Safety/Status Chips | `IMPLEMENTED_VERIFIED` | `EFFECTIVE`/`PHASED`/`PROPOSED`/`AWAITING_HUMAN_APPROVAL` badges verified in live browser |

---

## 3. Recommended Harness Priority Queue (Highest Impact First)
1. **Complete P0 Functional Gaps:** `REQ-AUTH-001` (ethical walls + conflict check) → `REQ-ADV-001` (limitation timers) → `REQ-GST-001` (GSTR-2B reco) → `REQ-TAX-001` (dual-period ITR/TDS) → `REQ-ROC-001` (V2/V3 + DSC expiry) → `REQ-DPDP-001` (notice/breach SLA).
2. **Build P1 Operational Modules:** `REQ-CA-001` (`Tally`/`BUSY` balanced importer) → `REQ-CS-001` (`SS-1/SS-2`) → `REQ-LIC-001` (`licenses` table + 90/60/30 alerts) → `REQ-LAB-001` (6-state matrix) → `REQ-BNK-001` → `REQ-TND-001` → `REQ-BILL-001`.
3. **Run `Phase 10` Readiness:** 2,000-client synthetic load test + `NFR-REL-001` deadline escalation check + `NFR-PERF-001` latency benchmark.
4. **Defer P2 Until P0/P1 Green:** `REQ-CMA-001`, `REQ-IBC-001`, `REQ-IP-001`.
