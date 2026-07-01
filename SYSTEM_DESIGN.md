# EmbriAI — System Design

> AI-powered maternal and neonatal risk stratification for antenatal care in Nigerian primary health facilities.

Version 0.1 · Draft for Phase 0–1 implementation · Source of truth: `EmbriAI_Concept_Note.docx`

---

## 1. Executive Summary

EmbriAI is a point-of-care decision-support tool that converts routinely collected antenatal care (ANC) data into a three-tier risk classification (Low / Moderate / High) within ten seconds, at the moment a health worker enters it. It targets Nigeria's primary health care (PHC) network, where the earliest contact with at-risk pregnancies occurs but where no validated, standardised risk stratification system currently exists.

The system is built around a **deterministic, auditable classification core** — not a generative model. A hard-coded clinical rule engine runs first and can unilaterally force a High-risk classification regardless of model output. Beneath that, XGBoost (with SHAP explainability) is the primary statistical classifier, with an Explainable Boosting Machine (EBM) maintained in parallel as a glass-box alternative for regulatory or ethics-board contexts. Missing data is handled via MICE imputation with explicit flagging rather than silent backfilling; near-threshold values pass through a fuzzy-logic layer before being handed to the classifier. No generative or LLM-based reasoning sits in the clinical decision path — that places EmbriAI on safer ground for a high-stakes maternal health application than a generative-first design would.

The product must work in both connected and disconnected settings. PHC facilities are deployed with a serialized, sub-50MB model artifact runnable on-device (Android tablet or low-spec laptop, no GPU), backed by local SQLite storage and a PWA service worker for offline form queuing. Cloud connectivity is required only for dashboard aggregation, DHIS2 sync, and federated learning rounds — never for the inference path that drives a clinical decision at the bedside.

Architecturally, EmbriAI follows Clean Hexagonal Architecture: a `core/` domain layer with zero external dependencies, `infrastructure/adapters/` implementing `core/ports/` interfaces (XGBoost runtime, EBM runtime, Postgres, SQLite, DHIS2, ReportLab, MLflow, Flower), and a thin `api/` HTTP layer (FastAPI) that depends on core services but never the reverse. This keeps the clinical decision logic testable in isolation from any database, cloud SDK, or UI framework, and is essential for the kind of unit-level, mocked-port testing that a clinical-rule-bearing system needs to pass ethics and regulatory review.

This document is the implementation contract for Phases 0–5 as defined in the concept note (24-week timeline). It is intended to be read by the engineering team, the clinical advisory group, and any external technical reviewer (NPHCDA, ethics board, funder).

---

## 2. Design Decisions

Each decision below is traceable to a specific requirement or constraint in the concept note. Where the concept note is silent, the assumption is stated explicitly and flagged `[ASSUMPTION]`.

### D1 — Discriminative ML core, not generative

**Decision:** XGBoost is the primary classifier; EBM is maintained as a parallel glass-box alternative. No LLM sits in the clinical decision path.

**Rationale:** The concept note explicitly removed MedGemma and all generative infrastructure from the prior architecture, citing non-determinism, lack of validation on African data, and GPU dependency as disqualifying for a high-stakes classification task. XGBoost handles missing values natively, runs on commodity hardware, and produces deterministic, auditable, reproducible outputs — properties a regulator or ethics board can verify by re-running the same input twice and getting the same output. This is a hard constraint inherited directly from the concept note's "Removed from Prior Stack" table, not a stylistic preference.

### D2 — Rule engine executes before, and can override, the ML classifier

**Decision:** `core/services/rule_engine.py` runs as a mandatory pre-classification gate. Any triggered hard rule (BP ≥ 140/90, Hb < 7.0 g/dL, multiple pregnancy, prior maternal death, confirmed preterm < 28 weeks with symptoms, etc.) forces an immediate High-risk classification and referral flag, independent of what the ML model would have predicted.

**Rationale:** Stated directly in the concept note as a deterministic safety layer, version-controlled and reviewed by the clinical advisory group. This is the single most important safety property of the system: it means a poorly calibrated or drifted ML model can never *suppress* a known life-threatening presentation, only ever add sensitivity beyond the hard-coded floor.

### D3 — Two-track explainability (SHAP for XGBoost, ante-hoc for EBM)

**Decision:** SHAP values are computed and surfaced per-visit for every XGBoost classification. The EBM track is maintained separately and selected at validation milestones by the clinical governance group, not hard-switched in production.

**Rationale:** Concept note §5.1 specifies SHAP as the explainability layer for XGBoost and EBM as the "glass-box alternative for regulatory or ethics-board review contexts where post-hoc SHAP is insufficient." Both live in the model registry simultaneously; this is a governance decision, not an engineering one, so the architecture must support holding both without requiring a redeploy to switch.

### D4 — Borderline values pass through a fuzzy front-end before hard-threshold encoding

**Decision:** A `FuzzyPreprocessor` port, implemented with `scikit-fuzzy` or a custom NumPy membership-function module, sits between input validation and the classifier for continuous clinical variables (BP, Hb, gestational age).

**Rationale:** The concept note specifically calls out BP 139/89 as an example of a value that should not be hard-binarized against a 140/90 threshold. A fuzzy membership layer calibrates these values into the feature space the classifier expects, rather than encoding a clinically meaningless cliff at the threshold boundary.

### D5 — MICE for missing data, with a withhold-rather-than-guess floor

**Decision:** `sklearn.experimental.IterativeImputer` (MICE) imputes missing fields. Imputed fields are flagged in every downstream output. If more than two of the five highest-weight variables are missing, the system **withholds classification** and prompts re-measurement instead of returning an imputed result.

**Rationale:** Directly specified in the concept note. This is a clinical-safety constraint: an output presented with high confidence but built on guessed inputs is more dangerous than no output at all, in a workflow where the health worker may not otherwise notice which fields were imputed.

### D6 — Offline-first storage with SQLite, cloud sync via Postgres

**Decision:** Every facility-level deployment writes synchronously to local SQLite (AES-256 encrypted at rest). Sync to PostgreSQL is asynchronous and best-effort, never blocking the classification path.

**Rationale:** Concept note target: offline uptime above 95%, and explicit naming of SQLite for offline facility storage vs. PostgreSQL for "production storage at coordinating facilities with connectivity." The inference path (rule engine → fuzzy layer → XGBoost/EBM → SHAP) must never have a network call on its critical path — this is what makes the sub-10-second response time target achievable at a facility with intermittent connectivity.

### D7 — Model artifact size and format constraints drive the serving design

**Decision:** Models are serialized via `joblib` or ONNX, target size < 50MB, served either through a locally-running FastAPI instance on the facility device or directly in-process via the PWA's bundled inference runtime.

**Rationale:** Concept note §5.5: "Model size is under 50 MB... Offline inference runs entirely on-device via the PWA or a locally served FastAPI instance." This rules out any model format requiring a GPU runtime or a large serving framework footprint.

### D8 — Federated learning across facilities, no raw data leaves the site

**Decision:** Flower (`flwr`) coordinates cross-facility training rounds across the 8 FCT validation facilities. Only model updates (gradients/weights), never raw patient records, cross the facility boundary.

**Rationale:** Concept note §5.6, explicitly tied to satisfying NDPA 2023 data governance requirements while still producing a model that reflects the full distribution of FCT presentations. This is both a clinical-performance decision (avoiding single-facility overfitting) and a compliance decision.

### D9 — Hausa/Yoruba localisation is a Phase 1 requirement, not a deferred nice-to-have

**Decision:** The `api/` and `infrastructure/` layers carry an `i18n` concern from day one — all user-facing strings (form labels, output text, error messages) are resolved through a localisation service keyed off a per-device language setting, not hardcoded English with translation bolted on later.

**Rationale:** Concept note states explicitly: "Language Toggle — Hausa and Yoruba localisations delivered in Phase 1 (not deferred)." Retrofitting i18n after string literals are scattered through the codebase is expensive; this decision exists to prevent that.

### D10 — Two interpretability/regulatory tracks live in the same model registry

**Decision:** MLflow's model registry holds both the XGBoost+SHAP and EBM model lineages under the same experiment namespace, versioned independently, with the deployed variant selected via configuration, not code branching.

**Rationale:** Supports D3. Concept note: "Both XGBoost and EBM classifiers are maintained in the model registry; the deployed variant is determined by the clinical governance group at each validation milestone." This must be a config-driven decision the clinical team can act on without an engineering deploy cycle.

### D11 — `[ASSUMPTION]` Authentication is device/facility-scoped, not individual health-worker-scoped, for Phase 1–2

**Rationale:** The concept note does not specify an auth model. Given that PHC health workers in this context share devices, rotate shifts, and the highest near-term priority is offline operability, Phase 1–2 authenticates at the **facility device** level (a long-lived device credential issued during onboarding) rather than per-user login. Individual health-worker attribution (for audit trail purposes) is layered on in Phase 3+ via a lightweight PIN tied to the device credential, once usability testing (Phase 2) has established that this doesn't slow down the sub-3-minute data entry target. This is flagged for clinical governance group review — if regulatory requirements demand individual attribution earlier, this assumption should be revisited before Phase 4 validation begins.

### D12 — `[ASSUMPTION]` API style is REST/JSON, not GraphQL or gRPC

**Rationale:** Not specified in the concept note. FastAPI + Pydantic v2 + REST is the simplest combination that satisfies "structured JSON output enforcement across all API endpoints" (§5.3) while remaining easy to mock for unit tests and easy for a DHIS2 integration (itself REST/JSON) to interoperate with. gRPC would add complexity with no stated requirement driving it.

### D13 — `[ASSUMPTION]` Deployment topology is three-tier: facility (offline-capable) → district/state aggregation → NPHCDA cloud

**Rationale:** Inferred from concept note's phase 5 description ("NPHCDA cloud migration", "state deployment plan") and the offline/online split in §5.5. Facility nodes run the full inference stack locally; district/state nodes run the dashboard and DHIS2 sync; the NPHCDA cloud environment is the eventual home for aggregation and federated learning coordination once validation is complete. Docker Compose is used at all three tiers so the same containers can be promoted facility → district → NPHCDA without rebuilds, satisfying the "containerised deployment across facility, district, and state environments" requirement.

---

## 3. Technology Recommendations

| Concern | Chosen technology | Alternatives considered | Reasoning |
|---|---|---|---|
| Primary classifier | XGBoost | LightGBM, CatBoost, generative LLM | Concept note mandates XGBoost explicitly; it is also the best-supported choice for SHAP integration and has the strongest published validation evidence for ANC risk classification in LMIC settings cited in the note. |
| Explainability | SHAP (`shap`) | LIME, permutation importance | Concept note specifies SHAP for per-patient, per-variable contribution scores. SHAP's additive consistency property matters for clinical trust — contributions sum to the prediction, which LIME's local linear approximation does not guarantee. |
| Glass-box alternative | InterpretML EBM | Decision trees, logistic regression with splines | Concept note names EBM specifically as the regulatory-review fallback. EBM is ante-hoc interpretable (the model *is* its own explanation) rather than requiring a post-hoc explainer, which matters when a reviewer wants causal confidence rather than approximation. |
| Borderline value handling | scikit-fuzzy / custom NumPy membership functions | Hard threshold + manual override flag | Concept note explicitly rejects hard binary encoding of continuous values near thresholds (BP 139/89 example). A lightweight, dependency-light fuzzy layer is preferred over `scikit-fuzzy`'s heavier dependency footprint if device constraints (50MB target) become tight — both are kept as an explicit option pending Phase 1 sizing tests. |
| Missing data | MICE via `sklearn.experimental.IterativeImputer` | Mean/median imputation, KNN imputation, listwise deletion | Concept note specifies MICE explicitly. MICE preserves inter-variable correlation structure (e.g., BP and weight gain trajectory), which simple imputation destroys — important when five of the highest-weight variables interact clinically. |
| Calibration | Platt scaling + isotonic regression (`sklearn.calibration.CalibratedClassifierCV`) | Temperature scaling | Concept note specifies both Platt and isotonic, selectable based on dataset size (Platt for smaller calibration sets, isotonic once enough validation data accumulates in Phase 4). |
| API framework | FastAPI (Python 3.11, async) | Flask, Django REST Framework | Concept note specifies FastAPI explicitly. Native async support matters for the dashboard aggregation and DHIS2 sync paths, which are I/O-bound; Pydantic v2 integration gives schema validation "for free" at the framework boundary. |
| Schema/validation | Pydantic v2 | Marshmallow, attrs + manual validation | Concept note specifies Pydantic v2 for ANC schema definition and structured JSON output enforcement. v2's Rust core gives meaningfully better validation throughput than v1, relevant at the point-of-care path where sub-10-second response is a hard target. |
| Online storage | PostgreSQL | MySQL, MongoDB | Concept note specifies PostgreSQL for connected facilities. Relational integrity matters for longitudinal multi-visit tracking per patient, and Postgres's JSONB columns let SHAP contribution payloads be stored without a schema migration per model version. |
| Offline storage | SQLite (AES-256 at rest) | Realm, IndexedDB only | Concept note specifies SQLite for offline facility storage. SQLite's single-file format is what makes the "no GPU, no server process required" offline deployment target achievable on a bare Android tablet. |
| Frontend / interface | Streamlit | React + custom API, Flutter | Concept note specifies Streamlit for both the health worker interface and the programme dashboard. Streamlit minimizes the engineering surface for a small team shipping a 24-week MVP, at the cost of less fine-grained UI control — acceptable given the target users are not expecting a polished consumer app. |
| Offline web delivery | Progressive Web App (service worker) | Native Android app | Concept note specifies PWA explicitly for offline browser caching and form submission queuing. A PWA avoids app-store distribution friction across hundreds of PHC facilities, and Streamlit can be wrapped with a service worker without a full native rewrite. |
| Federated learning | Flower (`flwr`) | TensorFlow Federated, custom gRPC aggregation | Concept note specifies Flower explicitly. Flower is framework-agnostic (works with XGBoost via its `flwr.server.strategy` extensions), which matters since the core classifier is XGBoost, not a neural network — most FL frameworks assume the latter. |
| Model registry / drift monitoring | MLflow | Weights & Biases, custom registry | Concept note specifies MLflow for experiment tracking, model registry, and the ±2 SD drift-alert mechanism. MLflow's model registry natively supports holding multiple model lineages (XGBoost, EBM) under version control, which D10 depends on. |
| Health system integration | DHIS2 Web API | Custom HMIS connector | Concept note specifies DHIS2 explicitly — it is Nigeria's national HMIS backbone, so this is not a choice but a constraint. |
| PDF generation | ReportLab | WeasyPrint, wkhtmltopdf | Concept note specifies ReportLab for referral letters. ReportLab's programmatic API (vs. HTML-to-PDF conversion) gives tighter control over a clinical document's exact layout, which matters for a document a referral facility will act on. |
| Containerisation | Docker + Docker Compose | Kubernetes (Phase 1–3), bare-metal install scripts | Concept note specifies Docker/Compose for facility/district/state tiers. Kubernetes is deliberately deferred — facility-tier deployment targets a single Android tablet or laptop, where a full orchestrator is unjustified overhead; Compose is revisited for the NPHCDA cloud tier in Phase 5 if scale demands it. |
| Auth (Phase 1–2) | Device-scoped long-lived credential + facility ID | Per-user OAuth2/OIDC | See D11. `[ASSUMPTION]` — revisit before Phase 4 if regulatory or governance review requires individual attribution sooner. |
| CI/CD | GitHub Actions | GitLab CI, Jenkins | `[ASSUMPTION]` — not specified in concept note; GitHub Actions chosen for parity with the reference architecture pattern and zero additional infrastructure to stand up. |

---

## 4. System Architecture

### 4.1 Component overview

```
                                ┌─────────────────────────────┐
                                │   Health worker (PHC site)   │
                                │   Android tablet / laptop    │
                                └──────────────┬───────────────┘
                                               │ HTTPS (LAN or offline)
                                               ▼
                                ┌─────────────────────────────┐
                                │   Streamlit UI (PWA-wrapped) │
                                │   ANC form · risk display ·  │
                                │   SHAP flags · i18n toggle   │
                                └──────────────┬───────────────┘
                                               │ REST/JSON
                                               ▼
                         ┌──────────────────────────────────────────┐
                         │         FastAPI application (api/)        │
                         │  routers/  schemas/  middleware/ (auth,    │
                         │  i18n, request validation, rate limit)     │
                         └──────────────────┬─────────────────────────┘
                                            │ calls core services (no framework imports below this line)
                                            ▼
                         ┌──────────────────────────────────────────┐
                         │            core/ (domain layer)            │
                         │  ┌────────────────────────────────────┐  │
                         │  │ services/rule_engine.py              │  │  ◄── runs FIRST, can force High-risk
                         │  └──────────────┬───────────────────────┘  │
                         │                 ▼                          │
                         │  ┌────────────────────────────────────┐  │
                         │  │ services/preprocessing.py            │  │  ◄── MICE + fuzzy front-end
                         │  └──────────────┬───────────────────────┘  │
                         │                 ▼                          │
                         │  ┌────────────────────────────────────┐  │
                         │  │ services/risk_classifier.py          │  │  ◄── calls ports.ClassifierPort
                         │  └──────────────┬───────────────────────┘  │
                         │                 ▼                          │
                         │  ┌────────────────────────────────────┐  │
                         │  │ services/explainability.py           │  │  ◄── SHAP / EBM native explanation
                         │  └────────────────────────────────────┘  │
                         │  ports/ (interfaces only — no impl here)  │
                         └──────────────────┬─────────────────────────┘
                                            │ implemented by
                                            ▼
                         ┌──────────────────────────────────────────┐
                         │      infrastructure/adapters/              │
                         │  xgboost_adapter · ebm_adapter ·            │
                         │  postgres_adapter · sqlite_adapter ·        │
                         │  dhis2_adapter · reportlab_adapter ·        │
                         │  mlflow_adapter · flower_adapter            │
                         └──────────────────┬─────────────────────────┘
                                            │
                  ┌─────────────────────────┼─────────────────────────┐
                  ▼                         ▼                         ▼
         ┌────────────────┐      ┌────────────────────┐    ┌──────────────────┐
         │ SQLite (local)  │      │ PostgreSQL (cloud)   │    │ DHIS2 Web API     │
         │ AES-256 at rest │ sync │ district/state/NPHCDA│    │ national HMIS      │
         └────────────────┘ ───► └────────────────────┘    └──────────────────┘

                  (async, best-effort — never blocks the inference response)
```

### 4.2 Request/data flow — single ANC visit classification

```
1.  Health worker submits ANC form (Streamlit UI)
       │
2.  POST /api/v1/classifications  (FastAPI router, validated against ANCVisitSchema)
       │
3.  api/routers/classifications.py → core/services/classification_service.py
       │
4.  rule_engine.evaluate(anc_visit)
       ├── any hard rule triggered? ──► YES ──► RiskResult(tier=HIGH, source="rule_engine", rules=[...])
       │                                              │
       │                                              ▼
       │                                   (skip ML path entirely, go to step 8)
       │
       └── NO ──► continue to ML path
       │
5.  preprocessing.run(anc_visit)
       ├── MICE imputation on missing fields (flag each)
       ├── withhold check: >2 of top-5 weighted vars missing? ──► YES ──► RiskResult(tier=WITHHELD, reason=...)
       └── fuzzy_preprocessor.calibrate(borderline continuous fields)
       │
6.  risk_classifier.predict(features)  → calls ClassifierPort (XGBoost or EBM, per active config)
       │
7.  explainability.explain(features, prediction)  → SHAP values or EBM native term contributions
       │
8.  RiskResult assembled: {tier, confidence, contributing_factors, imputed_fields, source, rules_triggered}
       │
9.  classification_service persists via StoragePort
       ├── SQLite write (synchronous, always happens, <50ms target)
       └── PostgreSQL write (async, fire-and-forget, retried on reconnect)
       │
10. Response returned to UI within target <10s end-to-end (steps 2–10)
       │
11. UI renders risk tier + SHAP/EBM contribution flags + recommended action
       │
12. (if tier == HIGH) referral PDF generation triggered on demand → ReportLab adapter
```

### 4.3 Offline mode variance

When the facility device has no connectivity, steps 1–8 above are identical (the inference path never depended on the network). Step 9's PostgreSQL write is queued by the PWA service worker instead of attempted; the dashboard/DHIS2 sync paths simply have nothing to sync until connectivity returns. This is the architectural basis for the >95% offline uptime target — uptime here means *inference uptime*, which has zero network dependency by construction.

---

## 5. AI/ML Pipeline Design

### 5.1 Training pipeline (offline, not part of the runtime request path)

```
Retrospective + prospective ANC dataset (Phase 0 / Phase 4)
        │
        ▼
Clinical annotation panel labels risk tier per WHO ANC + FIGO criteria
        │
        ▼
Feature engineering: BP, Hb, gestational age, weight gain trajectory,
gravidity/parity, obstetric history, presenting symptoms, age, comorbidities
        │
        ▼
Train/validation/test split, stratified by facility (to avoid facility leakage)
        │
        ▼
   ┌─────────────────────┬─────────────────────┐
   ▼                       ▼
XGBoost training        EBM training
(SHAP computed           (ante-hoc explanation
 post-hoc per model)      built in)
   │                       │
   ▼                       ▼
Platt / isotonic         (EBM probabilities are
calibration                already well-calibrated
   │                       by construction)
   ▼                       ▼
   └─────────────┬─────────────┘
                  ▼
   Evaluation against target metrics:
   sensitivity >85%, specificity >88%, kappa >0.70
                  │
                  ▼
   MLflow model registry (both lineages versioned)
                  │
                  ▼
   Clinical governance group selects deployed variant per milestone
                  │
                  ▼
   Export: joblib/ONNX serialization, <50MB target, pushed to facility devices
```

### 5.2 Federated training rounds (Phase 4, across 8 FCT facilities)

```
NPHCDA / coordinating server (Flower server)
        │
        │  broadcasts current global model weights
        ▼
┌─────────┬─────────┬─────────┬─────────┬─────────┬─────────┬─────────┬─────────┐
│ Fac. 1  │ Fac. 2  │ Fac. 3  │ Fac. 4  │ Fac. 5  │ Fac. 6  │ Fac. 7  │ Fac. 8  │
│ local   │ local   │ local   │ local   │ local   │ local   │ local   │ local   │
│ training│ training│ training│ training│ training│ training│ training│ training│
│ round   │ round   │ round   │ round   │ round   │ round   │ round   │ round   │
└────┬────┴────┬────┴────┬────┴────┬────┴────┬────┴────┬────┴────┬────┴────┬────┘
     │         │         │         │         │         │         │         │
     └─────────┴─────────┴─────────┴─────────┴─────────┴─────────┴─────────┘
                          │  only weight updates returned — no raw patient data
                          ▼
            Flower server aggregates (federated averaging)
                          │
                          ▼
            Updated global model → MLflow registry → next round
```

### 5.3 Inference pipeline (runtime, on-device or local FastAPI)

```
ANCVisit (validated Pydantic model)
        │
        ▼
rule_engine.evaluate()  ──[hard rule triggered]──► RiskResult(HIGH, deterministic) ─┐
        │ [no rule triggered]                                                        │
        ▼                                                                            │
preprocessing.run()  (MICE + fuzzy)  ──[withhold condition met]──► RiskResult(WITHHELD) ─┤
        │ [proceeds]                                                                 │
        ▼                                                                            │
ClassifierPort.predict(features)  →  raw_probability, predicted_tier                 │
        │                                                                            │
        ▼                                                                            │
calibration (Platt/isotonic, baked into the served model)                            │
        │                                                                            │
        ▼                                                                            │
ExplainabilityPort.explain(features, prediction)  →  contributing_factors[]          │
        │                                                                            │
        ▼                                                                            │
RiskResult(tier, confidence, contributing_factors, imputed_fields=[...]) ◄───────────┘
        │
        ▼
returned to API layer, persisted, rendered to health worker
```

### 5.4 Drift monitoring

MLflow logs the classification distribution (proportion Low/Moderate/High) per facility, per month. A scheduled job (`scripts/check_drift.py`) compares the current month's distribution against the facility's rolling baseline; a deviation beyond ±2 standard deviations triggers an automated alert routed to the clinical review queue, not a silent auto-retrain. Model retraining itself is always a human-gated action taken by the clinical governance group, not an automated pipeline — given the safety-critical nature of the tool, an unsupervised model update is treated as an unacceptable risk regardless of drift-detection confidence.

---

## 6. Data Models

### 6.1 Core domain entities

**Facility**
| Field | Type | Notes |
|---|---|---|
| facility_id | UUID | Primary key |
| name | str | |
| state | str | |
| lga | str | Local Government Area |
| connectivity_tier | enum(`always_on`, `intermittent`, `offline_only`) | Drives sync behaviour |
| device_credential_hash | str | See D11 |
| dhis2_org_unit_id | str \| None | Set once DHIS2-linked |

**Patient**
| Field | Type | Notes |
|---|---|---|
| patient_id | UUID | Primary key, generated client-side for offline-first creation |
| facility_id | UUID (FK) | |
| age | int | |
| gravidity | int | |
| parity | int | |
| known_comorbidities | list[str] | Coded against NPHCDA guideline list |
| consent_record_id | UUID (FK) | Links to Phase 0 consent materials |
| created_at | datetime | |

**ANCVisit**
| Field | Type | Notes |
|---|---|---|
| visit_id | UUID | Primary key |
| patient_id | UUID (FK) | |
| facility_id | UUID (FK) | |
| visit_date | date | |
| systolic_bp | float \| None | mmHg |
| diastolic_bp | float \| None | mmHg |
| haemoglobin | float \| None | g/dL |
| gestational_age_weeks | float \| None | |
| weight_kg | float \| None | |
| weight_gain_trajectory | float \| None | Derived from visit history |
| presenting_symptoms | list[str] | Coded symptom list |
| equipment_available | dict[str, bool] | `{"bp_machine": true, "haemocue": false}` |
| imputed_fields | list[str] | Set by preprocessing service |
| recorded_by_device_id | UUID (FK) | |

**RiskResult**
| Field | Type | Notes |
|---|---|---|
| result_id | UUID | Primary key |
| visit_id | UUID (FK) | |
| tier | enum(`low`, `moderate`, `high`, `withheld`) | |
| confidence | float \| None | Null if `source == rule_engine` (deterministic, confidence not applicable) or if `tier == withheld` |
| source | enum(`rule_engine`, `xgboost`, `ebm`) | Which layer produced the result |
| rules_triggered | list[str] | Empty unless `source == rule_engine` |
| contributing_factors | list[ContributingFactor] | SHAP or EBM term contributions |
| recommended_action | str | |
| model_version | str | MLflow registry version tag |
| created_at | datetime | |

**ContributingFactor** (embedded)
| Field | Type | Notes |
|---|---|---|
| variable_name | str | |
| contribution_value | float | SHAP value or EBM term weight |
| direction | enum(`increases_risk`, `decreases_risk`) | |

**Referral**
| Field | Type | Notes |
|---|---|---|
| referral_id | UUID | Primary key |
| visit_id | UUID (FK) | |
| result_id | UUID (FK) | |
| referring_facility_id | UUID (FK) | |
| receiving_facility_id | UUID \| None | Set if known at generation time |
| pdf_storage_path | str | |
| status | enum(`generated`, `acknowledged`, `outcome_recorded`) | |
| outcome | str \| None | Populated during Phase 4 outcome tracking |

**ModelVersion** (MLflow-backed, mirrored locally for offline serving metadata)
| Field | Type | Notes |
|---|---|---|
| version_tag | str | |
| model_type | enum(`xgboost`, `ebm`) | |
| training_dataset_hash | str | |
| validation_metrics | dict | sensitivity, specificity, kappa |
| is_active | bool | Only one active per facility connectivity tier at a time |
| approved_by | str | Clinical governance group sign-off reference |

### 6.2 Database schema notes

- **PostgreSQL** (cloud, connected facilities/district/state): full relational schema above, with `ANCVisit` and `RiskResult` partitioned by `facility_id` for query performance at scale, and `contributing_factors` stored as JSONB (avoids a schema migration every time a new SHAP feature is added to the model).
- **SQLite** (offline, facility-local): identical logical schema, single file, AES-256 encryption applied at the filesystem/file-handle level via `pysqlcipher3` or equivalent. Sync to Postgres uses a `synced_at` nullable timestamp column on every table; the sync worker pushes any row where `synced_at IS NULL`.

---

## 7. API Design

Base path: `/api/v1`. All endpoints return Pydantic-validated JSON. Auth: facility device credential (see D11) passed as a bearer token, validated by `api/middleware/auth.py`.

### 7.1 Endpoints

**`POST /api/v1/classifications`**
Submit an ANC visit and receive a risk classification.
Request: `ANCVisitCreateSchema` (patient_id, facility_id, clinical fields above)
Response `200`: `RiskResultSchema`
Response `422`: validation error (missing required field, out-of-range value)
Response `200` with `tier="withheld"`: too many high-weight variables missing — UI must prompt re-measurement, not treat as a normal result.

**`GET /api/v1/classifications/{result_id}`**
Retrieve a previously generated result (e.g., for re-rendering the referral PDF).
Response `200`: `RiskResultSchema`
Response `404`: not found

**`POST /api/v1/referrals`**
Generate a referral PDF for a given result.
Request: `ReferralCreateSchema` (visit_id, result_id, receiving_facility_id?)
Response `201`: `ReferralSchema` with `pdf_storage_path`

**`GET /api/v1/patients/{patient_id}/visits`**
Retrieve visit history for trend tracking (weight gain trajectory, multi-visit risk progression).
Response `200`: `list[ANCVisitSchema]`

**`GET /api/v1/dashboard/facility/{facility_id}/summary`**
Aggregate risk distribution, referral outcomes, and data quality indicators for a facility.
Response `200`: `FacilitySummarySchema`

**`GET /api/v1/dashboard/district/{lga}/summary`**
District-level aggregation across all facilities in an LGA. Powers the district health officer dashboard.
Response `200`: `DistrictSummarySchema`

**`POST /api/v1/sync/push`**
Facility-initiated sync push (offline → cloud). Idempotent; accepts a batch of unsynced records.
Request: `SyncBatchSchema`
Response `200`: `SyncResultSchema` (per-record success/conflict status)

**`GET /api/v1/models/active`**
Returns metadata on the currently active model version for a given facility connectivity tier (used by the offline client to check if a local model update is needed).
Response `200`: `ModelVersionSchema`

**`GET /api/v1/health`**
Liveness/readiness probe for Docker/orchestration health checks.
Response `200`: `{"status": "ok", "version": str}`

### 7.2 Authentication

Phase 1–2 (per D11): device-scoped bearer token issued during facility onboarding, validated against `device_credential_hash` stored on the `Facility` record. Phase 3+: optional per-health-worker PIN layered on top, attributed in the `recorded_by_device_id` → extended worker-attribution table, pending clinical governance sign-off.

### 7.3 Error handling convention

All error responses follow a single shape: `{"error_code": str, "message": str, "details": dict | None}`. `error_code` values are stable identifiers (e.g., `CLASSIFICATION_WITHHELD`, `VALIDATION_ERROR`, `SYNC_CONFLICT`) so the Streamlit UI can branch on code rather than parsing message text — important given the localisation requirement (D9), where `message` may be rendered in Hausa or Yoruba but `error_code` must remain stable for UI logic.

---

## 8. Security Design

- **Encryption at rest:** AES-256 for SQLite (facility devices); PostgreSQL with disk-level encryption at the cloud provider layer.
- **Encryption in transit:** TLS 1.3 for all API traffic, including facility-to-cloud sync.
- **Data minimisation:** no PII is sent to any third-party API. DHIS2 sync transmits only aggregate facility-level risk-tier counts, never patient-identifiable records.
- **NDPA 2023 compliance:** formal DPIA completed in Phase 0 before data collection begins; DPO appointed; DSAs executed with each participating facility; documented incident response plan for breaches.
- **Federated learning as a privacy control:** per D8, raw patient data never leaves a facility for model training purposes — this is treated as a security control, not just an ML-architecture choice.
- **Auth:** see §7.2 / D11. Device credentials are rotated on facility re-onboarding; a compromised device credential is revocable from the district/state dashboard without affecting other facilities.
- **Audit logging:** every `RiskResult` is immutable once created (no update endpoint — only new visits/results); the rule engine's `rules_triggered` field and the model's `model_version` field are always recorded, so any classification can be reconstructed and explained after the fact, which matters for both clinical incident review and regulatory audit.
- **Secrets management:** `[ASSUMPTION]` no cloud provider is mandated by the concept note; `.env`-based secrets for Phase 0–2 local/facility deployment, migrating to a managed secret store (e.g., cloud provider's secret manager) at the NPHCDA cloud tier in Phase 5, consistent with D13's three-tier topology.

---

## 9. Monitoring & Observability

**Metrics tracked (per facility, aggregated to district/state):**
- Classification volume (visits/day)
- Risk tier distribution (Low/Moderate/High/Withheld %)
- Rule-engine trigger rate (proportion of classifications forced by hard rules vs. ML-derived)
- Withhold rate (proportion of visits where classification was withheld for missing data — a high rate signals a data-quality problem at that facility, not a model problem)
- Response latency (p50/p95/p99, target p95 < 10s)
- Offline uptime (proportion of time the local inference path is available — should be ~100% by construction; this metric instead tracks *sync* uptime)
- Sync lag (time between offline record creation and successful cloud sync)
- Model drift signal (±2 SD deviation alerts per facility per month, per D-architecture in §5.4)

**Alerting:**
- Drift alert → routed to clinical review queue (MLflow-triggered, human-gated as described in §5.4)
- Sync failure exceeding 48h for any facility → routed to ops/IT support queue
- Withhold rate exceeding a facility-specific baseline → routed to clinical training/support queue (likely indicates equipment unavailability or workflow issue, not a model issue)

**Log format:** structured JSON logs (`timestamp`, `facility_id`, `request_id`, `event_type`, `level`, `payload`), with patient-identifiable fields excluded from logs by construction (logging middleware strips any field matching the `Patient`/`ANCVisit` PII schema before emission). `request_id` propagates from the API layer through to the persisted `RiskResult`, so a specific classification can be traced through logs end-to-end without re-exposing the underlying clinical data in the log stream itself.

---

## 10. Implementation Roadmap

Mirrors the concept note's six-phase, 24-week plan. Each phase below maps to specific repository deliverables.

| Phase | Weeks | Key deliverables (this repo) |
|---|---|---|
| **Phase 0** — Governance | 1–4 | DPIA documentation, consent materials, retrospective dataset assembly scripts (`scripts/ingest_retrospective_data.py`), repo scaffolding, CI/CD skeleton |
| **Phase 1** — ML baseline | 5–7 | `core/services/rule_engine.py`, `core/services/preprocessing.py` (MICE + fuzzy), `infrastructure/adapters/xgboost_adapter.py`, SHAP integration, FastAPI skeleton (`api/`), Pydantic schemas (`api/schemas/`) |
| **Phase 2** — Interface | 8–10 | Streamlit UI, `infrastructure/adapters/sqlite_adapter.py`, PWA service worker config, Hausa/Yoruba localisation (`config/locales/`), Docker setup, usability test scripts |
| **Phase 3** — Regulatory + FL | 11–12 | `infrastructure/adapters/ebm_adapter.py`, `infrastructure/adapters/flower_adapter.py`, `infrastructure/adapters/reportlab_adapter.py`, MLflow integration (`infrastructure/adapters/mlflow_adapter.py`), programme dashboard endpoints |
| **Phase 4** — Validation | 13–20 | Evaluation scripts (`scripts/evaluate_model.py`, `tests/evaluation/`), federated training round orchestration, outcome tracking schema, SHAP subgroup analysis tooling |
| **Phase 5** — Deploy + scale | 21–24 | `infrastructure/adapters/dhis2_adapter.py`, NPHCDA cloud deploy configs (`deploy/`), open-source release prep, training materials, state deployment runbook |

This SYSTEM_DESIGN.md, the project scaffold, and the starter code delivered alongside it correspond primarily to **Phase 1** readiness — the rule engine, preprocessing pipeline, XGBoost adapter, and API skeleton are implemented to a working-but-incomplete standard (TODOs marked explicitly); Phase 2–5 adapters are stubbed at the port/interface level so the architecture is correct from day one, with implementation filled in as each phase begins.

---

## 11. Project Structure

```
embriai/
├── src/embriai/
│   ├── core/                          # Domain layer — zero external dependencies
│   │   ├── models/                    # Pydantic domain models (Patient, ANCVisit, RiskResult, ...)
│   │   │   ├── __init__.py
│   │   │   ├── patient.py
│   │   │   ├── anc_visit.py
│   │   │   ├── risk_result.py
│   │   │   ├── referral.py
│   │   │   └── facility.py
│   │   ├── ports/                     # Interfaces — implemented by infrastructure/adapters/
│   │   │   ├── __init__.py
│   │   │   ├── classifier_port.py     # ClassifierPort: predict(features) -> RawPrediction
│   │   │   ├── explainability_port.py # ExplainabilityPort: explain(...) -> list[ContributingFactor]
│   │   │   ├── storage_port.py        # StoragePort: save/get for all entities
│   │   │   ├── pdf_port.py            # PDFGenerationPort: generate_referral(...) -> bytes
│   │   │   ├── hmis_sync_port.py      # HMISSyncPort: push_aggregate(...) for DHIS2
│   │   │   └── model_registry_port.py # ModelRegistryPort: get_active_version(...), log_metrics(...)
│   │   └── services/                  # Business logic — orchestrates ports, contains the actual rules
│   │       ├── __init__.py
│   │       ├── rule_engine.py         # D2 — hard clinical override rules
│   │       ├── preprocessing.py       # D4/D5 — MICE + fuzzy front-end
│   │       ├── risk_classifier.py     # Orchestrates rule_engine → preprocessing → ClassifierPort
│   │       ├── explainability.py      # Wraps ExplainabilityPort, formats ContributingFactor list
│   │       └── referral_service.py    # Orchestrates RiskResult -> PDFGenerationPort
│   ├── infrastructure/
│   │   └── adapters/                  # Concrete implementations of core/ports/ interfaces
│   │       ├── __init__.py
│   │       ├── xgboost_adapter.py     # ClassifierPort impl — XGBoost + SHAP
│   │       ├── ebm_adapter.py         # ClassifierPort impl — InterpretML EBM
│   │       ├── postgres_adapter.py    # StoragePort impl — cloud
│   │       ├── sqlite_adapter.py      # StoragePort impl — offline facility
│   │       ├── reportlab_adapter.py   # PDFGenerationPort impl
│   │       ├── dhis2_adapter.py       # HMISSyncPort impl
│   │       ├── mlflow_adapter.py      # ModelRegistryPort impl
│   │       └── flower_adapter.py      # Federated learning client/server wrapper
│   ├── api/                           # HTTP layer — depends on core/, never the reverse
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app factory, router registration, middleware wiring
│   │   ├── dependencies.py            # FastAPI DI — wires adapters into core services
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── classifications.py     # POST/GET /classifications
│   │   │   ├── referrals.py           # POST /referrals
│   │   │   ├── patients.py            # GET /patients/{id}/visits
│   │   │   ├── dashboard.py           # GET /dashboard/facility/.. /dashboard/district/..
│   │   │   ├── sync.py                # POST /sync/push
│   │   │   ├── models.py              # GET /models/active
│   │   │   └── health.py              # GET /health
│   │   ├── schemas/                   # Pydantic request/response schemas (separate from core/models/)
│   │   │   ├── __init__.py
│   │   │   ├── classification_schemas.py
│   │   │   ├── referral_schemas.py
│   │   │   ├── dashboard_schemas.py
│   │   │   └── sync_schemas.py
│   │   └── middleware/
│   │       ├── __init__.py
│   │       ├── auth.py                # Device-credential bearer auth (D11)
│   │       ├── i18n.py                # Hausa/Yoruba/English resolution (D9)
│   │       ├── error_handling.py      # Stable error_code response shape (§7.3)
│   │       └── logging_middleware.py  # Structured JSON logs, PII stripping (§9)
│   └── config/
│       ├── __init__.py
│       ├── settings.py                # Pydantic BaseSettings — all env-driven config
│       ├── clinical_rules.yaml        # D2 hard rule thresholds — versioned, clinically reviewed
│       ├── variable_weights.yaml      # §6 of concept note — variable weight tiers
│       └── locales/
│           ├── en.json
│           ├── ha.json                # Hausa
│           └── yo.json                # Yoruba
├── scripts/
│   ├── ingest_retrospective_data.py   # Phase 0 dataset assembly
│   ├── train_xgboost.py               # §5.1 training pipeline
│   ├── train_ebm.py
│   ├── evaluate_model.py              # Sensitivity/specificity/kappa against target metrics
│   ├── check_drift.py                 # §5.4 ±2 SD drift check, scheduled job
│   ├── seed_facilities.py             # Seed the 8 FCT validation facilities
│   └── run_federated_round.py         # Flower server orchestration
├── deploy/
│   ├── Dockerfile.api                 # FastAPI service image
│   ├── Dockerfile.facility             # Lightweight offline-capable facility image
│   ├── docker-compose.facility.yml    # D13 — facility tier
│   ├── docker-compose.district.yml    # D13 — district/state tier
│   ├── docker-compose.nphcda.yml      # D13 — NPHCDA cloud tier
│   └── ci/
│       └── github-actions.yml         # ruff → mypy → pytest (≥80% coverage) → build → deploy
├── tests/
│   ├── unit/                          # Mocked ports — no real DB/model/network
│   │   ├── test_rule_engine.py
│   │   ├── test_preprocessing.py
│   │   ├── test_risk_classifier.py
│   │   └── test_api_classifications.py
│   ├── integration/                   # Real adapters against test DB/test model artifact
│   │   ├── test_sqlite_adapter.py
│   │   └── test_postgres_adapter.py
│   └── evaluation/                    # Model performance evaluation, not unit correctness
│       └── test_target_metrics.py     # Asserts sensitivity >85%, specificity >88%, kappa >0.70
├── pyproject.toml
├── .env.example
├── .gitignore
├── README.md
└── SYSTEM_DESIGN.md                   # This file
```

**Why this structure enforces the safety properties above:** the dependency rule (`core/` imports nothing from `infrastructure/` or `api/`) means `tests/unit/test_rule_engine.py` can verify D2's override behaviour with a fake `ClassifierPort` that always returns Low-risk, and assert the rule engine still produces High-risk when a hard rule is triggered — without spinning up XGBoost, a database, or the API server. This is what makes the safety-critical logic in this system independently auditable by a reviewer who is not a software engineer: `core/services/rule_engine.py` and `config/clinical_rules.yaml` can be read and verified in isolation.
