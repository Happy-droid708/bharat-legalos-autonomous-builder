# Bharat LegalOS — Requirements Traceability Matrix & Gap Analysis

**Generated:** `2026-12-27`  
**Skill Version:** `bharat-legalos-autonomous-builder` V3.0  
**Purpose:** Gives any agent harness an exact, verified view of what is **built & tested** vs **partial** vs **not started** across all **20 Functional Requirements (`REQ-*`)** and **9 Non-Functional Requirements (`NFR-*`)**.

> **Status Definitions:**
> - `IMPLEMENTED_VERIFIED` — Working code + automated test + (where UI exists) API/UI validation passed.
> - `PARTIAL` — Core guard/schema/slice exists and passes tests, but full domain breadth or external infra is pending.
> - `NOT_STARTED` — Specified in research/PRD; implementation not yet begun.

---

## 1. Functional Requirements Coverage (`20 REQ-*`)

| REQ ID | Priority | Domain | Status | Built Surface / Evidence | Automated Test | Remaining Work for Full Production |
|---|---|---|---|---|---|---|
| `REQ-AUTH-001` | P0 | D19 | `IMPLEMENTED_VERIFIED` | `rbac_gates.py`, `ethical_walls` table, `POST /api/matters/<id>/ethical-wall` + UI form | `test_core_guards.py`, `test_sprint1_sprint_backlog.py` | Real SSO/JWT + MFA + DB-backed session revocation |
| `REQ-CORE-001` | P0 | D05 | `IMPLEMENTED_VERIFIED` | `db.py` (`clients`/`entities`), `services.py` (`incorporate_entity_with_triggers`), Client 360 + 120-Client Desk | `test_platform_integration.py`, `test_scale_100plus_clients.py` | Full KYC vault, director/beneficial-owner graph |
| `REQ-AUD-001` | P0 | D19 | `IMPLEMENTED_VERIFIED` | `audit_logs` + DB triggers + SHA-256 hash chain (`GET /api/audit/verify`) + Audit UI | `test_platform_integration.py`, `test_sprint1_sprint_backlog.py` | AI prompt/token cost trace capture |
| `REQ-RAG-001` | P0 | D01 | `IMPLEMENTED_VERIFIED` | `legal_provisions` + bi-temporal `grounded_legal_search` (`PROPOSED` hidden by default) | `test_sprint2_rag_dpdp.py`, `test_indian_law_kb.py` | PostgreSQL `pgvector` + full `GAP-D01`..`GAP-D20` PDF corpus |
| `REQ-AGT-001` | P0 | D19 | `IMPLEMENTED_VERIFIED` | Non-bypassable legacy `5/7/8` & canonical `6/8/9` gates + Approval Queue UI | `test_core_guards.py`, `test_sprint1_sprint_backlog.py` | LangGraph durable checkpointer + 4 Specialist Pods |
| `REQ-ADV-001` | P0 | D02 | `IMPLEMENTED_VERIFIED` | `matters` + `resolve_criminal_regime` (`IPC`/`BNS`) + conflict/ethical wall + Matters UI | `test_platform_integration.py`, `test_sprint1_sprint_backlog.py` | Cause-list sync, limitation countdowns, BSA evidence checklist |
| `REQ-GST-001` | P0 | D06 | `IMPLEMENTED_VERIFIED` | `reconcile_gst_books_vs_2b`, `POST /api/gst/reconcile-2b` + Specialist Ops UI form | `test_sprint3_practice_modules.py`, `test_http_sprint1_4_routes.py` | Live GSTN/IRP API connector & GSTAT appeal timer |
| `REQ-TAX-001` | P0 | D07 | `IMPLEMENTED_VERIFIED` | `resolve_income_tax_period_schema` (`1961` vs `2025`) + `GET /api/tax/regime` + UI | `test_core_guards.py`, `test_sprint3_practice_modules.py` | ITR/TDS/advance tax filing workflows |
| `REQ-ROC-001` | P0 | D05 | `IMPLEMENTED_VERIFIED` | `check_roc_governance_cadence` (SS-1 120d + triennial DIR-3 KYC Web) + `GET /api/roc/cadence` | `test_sprint3_practice_modules.py`, `test_http_sprint1_4_routes.py` | MCA V3 live SRN capture & DIN/DSC expiry alerts |
| `REQ-DPDP-001` | P0 | D18 | `IMPLEMENTED_VERIFIED` | `consents`, `dpdp_breach_incidents` (72h SLA), `GET /api/dpdp/rules-matrix`, `POST /api/dpdp/breaches` + UI | `test_sprint2_rag_dpdp.py`, `test_http_sprint1_4_routes.py` | Privacy notice versioning & automated erasure workflow |
| `REQ-CA-001` | P1 | D08 | `IMPLEMENTED_VERIFIED` | `import_ca_voucher_batch` (TallyPrime/BUSY/Zoho Books, `debit==credit`, CA-only UDIN), `POST /api/ca/import-batch` + UI | `test_sprint6_ca_billing.py` | BRS, AR/AP ageing & working paper vault |
| `REQ-CS-001` | P1 | D09 | `PARTIAL` | `check_roc_governance_cadence` covers SS-1 120-day board meeting gap | `test_sprint3_practice_modules.py` | Board/AGM/EGM wizard, SS-2 notice validator, statutory registers |
| `REQ-LAB-001` | P1 | D14 | `IMPLEMENTED_VERIFIED` | `evaluate_labour_code_compliance` (Central `2025-11-21` / `2026-05-08` + State Rules gate) + `GET /api/labour/status` | `test_sprint4_labour_tender.py`, `test_http_sprint1_4_routes.py` | 2026 Central Rules PDFs (`GAP-D14-002`) & EPFO/ESIC/POSH trackers |
| `REQ-LIC-001` | P1 | D12 | `IMPLEMENTED_VERIFIED` | `evaluate_licensing_status` (Udyam, IEC annual, FSSAI perpetual order) + `GET /api/licensing/status` | `test_sprint5_specialist_modules.py` | `licenses` table + 90/60/30-day renewal escalation alerts |
| `REQ-BNK-001` | P1 | D10 | `IMPLEMENTED_VERIFIED` | `evaluate_sarfaesi_cersai_timeline` (CERSAI 30d, s.13(2) 60d, DRT s.17 45d) + `GET /api/banking/sarfaesi` | `test_sprint5_specialist_modules.py` | LSR/title chain & live CERSAI/DRT docket sync |
| `REQ-TND-001` | P1 | D13 | `IMPLEMENTED_VERIFIED` | `evaluate_tender_bid_readiness` (24h cutoff, corrigenda, EMD, CFO/DSC gate) + `POST /api/tenders/readiness` + UI | `test_sprint4_labour_tender.py`, `test_http_sprint1_4_routes.py` | GeM/CPPP live portal sync & Client 360 eligibility auto-pull |
| `REQ-BILL-001` | P1 | D08 | `IMPLEMENTED_VERIFIED` | `create_gst_billing_invoice` (Retainer/Fixed/Time, 18% GST on prof. fee only, tax-exempt govt-fee pass-through), `POST /api/billing/invoices` + UI | `test_sprint6_ca_billing.py` | Client portal payment gateway & AR ageing |
| `REQ-CMA-001` | P2 | D08 | `IMPLEMENTED_VERIFIED` | `evaluate_cma_cost_audit_gate` (CMA Step 9, CRA-3 board approval, ICMAI UDIN) + `POST /api/cma/cra4-gate` + UI | `test_sprint5_specialist_modules.py` | Cost records & CTA turnover threshold calculator |
| `REQ-IBC-001` | P2 | D15 | `IMPLEMENTED_VERIFIED` | `evaluate_ibc_timeline` (CIRP 180/270/330d, PPIRP 120d, CoC) + `GET /api/ibc/timeline` | `test_sprint5_specialist_modules.py` | Sec 7/9/10 filing pack & NCLT docket integration |
| `REQ-IP-001` | P2 | D16 | `IMPLEMENTED_VERIFIED` | `evaluate_ip_lifecycle` (TM 4-month opposition & 10-yr renewal, Patent) + `GET /api/ip/lifecycle` | `test_sprint5_specialist_modules.py` | IP India FER reply & docket watch |

---

## 2. Non-Functional Requirements Coverage (`9 NFR-*`)

| NFR ID | Category | Current Status | Evidence / Gap |
|---|---|---|---|
| `NFR-SEC-001` | Tenant Isolation | `IMPLEMENTED_VERIFIED` | App-layer + repository tenant filtering + ethical walls verified; PostgreSQL RLS DDL pending prod |
| `NFR-SEC-002` | Encryption & Privacy | `PARTIAL` | DPDP phased status resolver, 72h breach SLA, consent withdrawal built; TLS 1.3 / AES-256 / KMS required for prod |
| `NFR-REL-001` | Zero Silent Deadline Failures | `PARTIAL` | Command Desk SLA buckets (`OVERDUE`, `DUE_7D`, `DUE_30D`) & 24h tender cutoff verified; dual-redundant cron scheduler pending prod |
| `NFR-REL-002` | Availability / DR | `NOT_STARTED` | Multi-AZ + PITR backup drill scheduled for `Phase 10` |
| `NFR-SCL-001` | 2,000+ Client Capacity | `PARTIAL` | 120-client Command Desk benchmarked at `~1.4ms` (`test_scale_100plus_clients.py`); 2,000-client Postgres load test pending `Phase 10` |
| `NFR-PERF-001` | API Latency (`p95 < 300ms`) | `PARTIAL` | Local Command Desk query verified `< 5ms`; multi-user concurrent benchmark pending `Phase 10` |
| `NFR-ACC-001` | Citation Traceability | `IMPLEMENTED_VERIFIED` | `source_id` enforced in `legal_provisions`, 63/63 sources & 14/14 critical claims `VERIFIED` (`ROUND-008`) |
| `NFR-AUD-001` | Immutable Auditability | `IMPLEMENTED_VERIFIED` | SQLite triggers reject `UPDATE`/`DELETE` + SHA-256 hash chain verified (`test_sprint1_sprint_backlog.py`) |
| `NFR-UX-001` | Clear Safety/Status Chips | `IMPLEMENTED_VERIFIED` | `EFFECTIVE`/`PHASED`/`PROPOSED`/`AWAITING_HUMAN_APPROVAL` badges + Specialist Ops UI verified |

---

## 3. Recommended Harness Priority Queue (Next)
1. **Remaining P1 Operational Modules:** `REQ-CA-001` (`Tally`/`BUSY` balanced importer + UDIN) → `REQ-CS-001` (SS-2 / statutory registers) → `REQ-BILL-001` (retainer/GST billing).
2. **Research Gap Closure:** `TASK-CROSS-007` final sign-off, `GAP-D14-002` (2026 Central Labour Rules PDFs), `GAP-BENCH-001` (vendor Trust PDFs).
3. **Production Readiness (`Phase 10`):** PostgreSQL 16 + `pgvector` + native RLS migration, 2,000-client load & `NFR-PERF-001` benchmark, `NFR-REL-002` PITR drill.
