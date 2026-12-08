# Opportunity Lab — research workflow

Use the current host's actual web/search tools; the local validator does not search the web. Ask only for missing constraints. A user without an idea can start from their goal, skills, budget, market and research language; allow unknown answers. For each mode, identify a question and collect observable evidence:

| Mode | Question and suggested evidence |
|---|---|
| market | Which segment has demonstrated demand? Marketplace listings, surveys, public market data. |
| pain | Which recurring problems consume time or money? User complaints, support threads, interviews. |
| competitor | Where do existing products fall short? Free and paid alternatives, documented features, reviews. |
| trend | What is changing? Dated sources and comparable historical observations. |
| capability | What can the user's verified tools and skills deliver? Demonstrations, supported functions, limitations. |
| asset | Which existing original assets may be reused legally? Inventory, rights and adaptation effort. |
| industry | Which industry workflow is repetitive? Industry documentation and practitioner feedback. |
| occupation | Which job has a repeated deliverable? Role descriptions, task examples and existing tools. |
| combination | Which complementary capabilities solve one coherent problem? Workflow evidence and competing bundles. |
| cost | Which task has measurable cost or time friction? Price schedules, actual user examples, assumptions. |
| innovation | Which new capability makes a previously hard task practical? Verified tool capabilities and competing solutions. |
| audience | Which specific audience is underserved? Interviews, public feedback and alternative products. |

For every source record: stable ID, actual source URL, observation date, metric type, observation. Distinguish sales, rank, reviews, downloads, users, price, qualitative observations and estimates. Never translate a popularity proxy directly into purchase counts. Use actual source references, not invented links. Dates, market and limitations must accompany comparisons. If access fails, state that live research is blocked and leave unsupported factors unknown.

Candidate records: stable ID, name, audience, problem, sourced alternatives with free/paid/mixed/unknown pricing, and four factors (demand, gap, feasibility, maintenance). Each factor is null or an integer 0–5 with source IDs and rationale. Higher maintenance score means easier ongoing maintenance. For complete factors the initial equal-weight score is sum times five; incomplete scores are null. Scores are heuristic assessments, not revenue forecasts. Review the actual source before relying on an assessment. The validator only checks data structure and references, not truth, source accessibility or semantic entailment.

CLI:
- `srf --workspace WORKSPACE research-preview research.json`
- `srf --workspace WORKSPACE --license LICENSE research-select research.json C001 --sha256 SHA`

The selection command requires a valid entitlement and genuine user confirmation, and returns only a recommendation to enter product planning. It neither creates a product nor grants production authority. The user's selected candidate must subsequently pass the existing planning approval gate. Research files and selection output are currently caller-managed; workspace history integration, candidate comparison across runs, detailed economics, validation experiments and real live-market acceptance remain open.

## Host adaptation

The common host adapter recognizes ChatGPT, Codex, Claude, Claude Code, WorkBuddy, Cursor, Gemini CLI, OpenCode, CodeBuddy and other hosts. Host identity is not proof of a capability or installation. The adapter reuses host_setup.negotiate and first_run; untrusted claims of verification are downgraded. Actual probe callbacks must come from a trusted in-process adapter. Use a text-only path where file/code tools are absent. Phone/tablet users need no extra native app or PWA. Individual host installation, activation, execution, file delivery and interoperability must still be independently tested.


## Local candidate pool and unit economics

After initializing a job, use `research-save JOB FILE` to store a validated research snapshot, `research-history JOB` to list its versions, and `research-compare JOB LEFT_SHA RIGHT_SHA` to compare matching market, language and exploration mode. Commands require the discover entitlement. Research snapshots are job-local, keyed by SHA-256, and held under references/research; saving identical content is idempotent. Candidate comparisons match normalized names, not semantic similarity. There is a 100-record limit and a separate SAHP archive size limit. A large history may need a separately designed export strategy.

Use `research-promote JOB C001 --sha256 SHA` to confirm a candidate and construct a new, unapproved reference intake in the existing QUEUED job. Existing plans are not overwritten. Source claims remain unverified, and a separate scope review and approval is required before production.

`economics FILE` accepts currency, price_minor, fee_bps, unit_cost_minor, setup_cost_minor, fixed_cost_minor and units. All numeric values are nonnegative integers in the chosen currency's minor units except units and fee_bps (basis points). The calculator rounds the percentage fee upward per unit. Enter taxes, time cost, refunds, or other costs explicitly in assumptions where appropriate; the model does not infer them, convert currencies or forecast sales. It reports hypothetical gross revenue, costs, contribution, net and break-even units (null if no feasible break-even). Compare multiple scenarios manually. No pricing or marketing decision is made automatically.

This supersedes the earlier caller-managed-only research storage limitation. Global cross-job candidate pooling, semantic deduplication, live validation experiments, and real-market acceptance remain open.


## Cross-job portfolio and validation experiments

- `research-brief MODE MARKET LANGUAGE`: generate a focused question for any of the twelve modes. The CLI does not claim verified web access; a trusted host adapter can supply verified capability to the Python function. Research remains blocked until actual tools are verified.
- `research-portfolio`: aggregate saved records across jobs by NFKC/case-folded candidate name and market, retaining every source snapshot and assessment. This is deterministic grouping, not semantic deduplication. Maximum 500 research records; corrupted records are reported, not silently accepted.
- `economics-scenarios FILE`: provide JSON with `base` (the economics fields except units) and `volumes` (1–20 distinct nonnegative integer sales assumptions). Include zero-sales and high-sales cases explicitly. The same currency and unit-cost assumptions apply to every case; results are hypothetical, not forecasts.
- `research-experiment FILE C001 PLAN_JSON [--observations OBS_JSON]`: define an interviews, landing_page, waitlist or manual_demo experiment with minimum_sample, minimum_positive, budget_minor and currency. The plan hash binds the original research snapshot, candidate and thresholds. Record this hash before the experiment. Observations carry experiment_sha256, sample, positive, spent_minor and new dated sources (same fields as research sources, distinct IDs). The evaluator reports NOT_RUN, INCONCLUSIVE, NO_GO_BUDGET, GO_REVIEW or NO_GO_REVIEW. Neither observation truth nor pre-registration timing is independently verified. A waitlist is not a sale. The recommendation never approves production; explicit selection and scope approval remain required.

Prefix commands with `srf --workspace WORKSPACE` and provide the applicable license for portfolio and experiment. No network requests, advertising, contact collection or expenses are initiated by these commands. Real validation and live-market acceptance remain separate tasks.


## Independent research and zero-specialty exploration
Follow [PRODUCT-MODULES.md](PRODUCT-MODULES.md), sections 2–5. Use the existing twelve modes, evidence snapshots, competitor records, portfolio, economics and demand experiments rather than duplicate engines. Market-first is valid with every ability/interest answer unknown, none or skipped. Never fabricate the user's abilities. Candidate-level capability matrix, gap-filling plan, cost and professional/safety hard gates, standalone research report, save/end/continue/switch actions and actual demand verification are required acceptance work under P05-T001/T005/T009/T010/T011. No automatic product job or approval. High-risk capability gaps cannot be overridden by a score. Existing brief/scenario/portfolio functions are partial foundations, not proof of completed live market research or gap-filling.


## Standalone commercial dossier and zero-specialty exploration (P05)
Use discovery-start --market MARKET --language CODE [--profile PROFILE.json] [--constraints LIMITS.json] [--idea IDEA] [--mode MODE]. No mandatory expertise or idea. Optional answers use UNKNOWN/NONE/SKIPPED/SELF_REPORTED; profile includes interests, daily_life, experience, skills, assets, pain_points, consumption and familiar_things. Limits contain budget_minor (null if unknown), currency and free_ai_only. The installed CLI cannot verify web access and returns BLOCKED_LIVE_RESEARCH; trusted host code can produce READY_TO_RESEARCH only when its network capability has actually been verified. Neither is actual market evidence.

Use commercial-report DOSSIER.json, library-save DOSSIER.json, library-list and library-load SHA for independent research with no production job. The version-1 dossier contains research (existing validated research record), constraints, and assessments (one per candidate in the same order). See docs/COMMERCIAL-DOSSIER.md for exact schema and public-source QA example. The report carries full research, dated source IDs, comparison, claims, capability matrix, gap plans, budget assumptions, experiment and decision. All imported evidence remains EXTERNAL_UNVERIFIED. A source citation and metric type do not prove truth or actual user willingness. Library uses bounded, immutable-by-convention content-addressed JSON snapshots outside product jobs. No automatic upload or production.

commercial-select FILE C001 --sha256 HASH is the evaluated selection path; only GO_REVIEW with explicit consent permits a recommendation to review requirements. It never creates a job or authorizes production. Existing research-select/research-promote are legacy manual planning/intake routes, not evaluated commercial decisions; no commercial claim or approval can be inferred from them. Any scope still needs separate planning and approval. Regulated/high-risk use cannot become GO_REVIEW via a claimed qualification or AI plan. No spending or actual validation campaign is initiated. Full knowledge engineering and actual professional review remain P06/P07/P09.

### Engineering acceptance and actual public-source QA
See [P05-commercial-dossier.md](evidence/P05-commercial-dossier.md) for exact tested source, actual web-observation records and research-only local report/store/readback. Public source content and community accounts are observations, not independently verified demand. The real example remained BLOCKED, with selection denied and zero product jobs. No real demand experiment, commercial decision, professional certification or actual sales were fabricated. P05 engineering is complete; first real product and human demand validation remain P09. Standalone library is local JSON, not cloud sync or product-job handover; save/retrieve with digest and explicit file handling.
