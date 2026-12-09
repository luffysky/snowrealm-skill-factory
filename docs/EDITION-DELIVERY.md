# Edition delivery and owner-only licensing

## Community-to-Enterprise capability boundary (series 0.2)

| Edition | Delivered capability in this build | Entitlement boundary |
|---|---|---|
| Community | Full one-Skill path: beginner interview, market workflow when live research is available, creation, iteration, QA record, and draft ZIP. Offline HTML text packager covers hosts without file tools. | No Factory license. User's AI-plan limits still apply. |
| Creator | Community core plus multi-job/batch workflow. | Signed Creator license. |
| Professional | Creator plus quality benchmark and host-adaptation advisory. | Signed Professional license. |
| Studio | Professional core. Custom policy controls are not delivered in this build. | Do not sell this as a delivered feature set yet. |
| Enterprise | Professional core. Enterprise policy controls are not delivered in this build. | Do not sell this as a delivered feature set yet. |

The included AI host provides the generation and any web research; the Factory does not bundle model access, API credits, n8n, or web search. ChatGPT Free can draft the files in text; users can paste them into `tools/community-skill-packager.html` and create a ZIP locally without uploading content. Archive generation is not equivalent to functional, rights, security, or marketplace approval. For current commercial price recommendations see [pricing research](PRICING-RESEARCH.md); those are proposals, not prices encoded in this development build.

The five edition DEVELOPMENT ZIPs are generated independently by packaging/build_edition.py. Each contains the same public shared core, a version-series-specific edition ceiling, and a declared feature matrix. A feature's presence in the matrix does not mean it is fully implemented. Private paid assets are not shipped because no such assets have been accepted for release. This is a local entitlement boundary, not tamper-proof DRM: source edits or pure-text AI hosts cannot be reliably constrained by a local JSON policy. The common development source deliberately permits the full entitlement matrix when the package policy is absent. Do not advertise technical protection against a modified client.

Current development series: 0.2 (not v1.0). Before the commercial release, adopt a stable major-version entitlement series and migrate/test license compatibility. Commercial update policy: purchased edition remains usable under its agreed terms; same-major bug fixes, security, feature and compatibility updates are included without repurchase; major upgrades and higher editions may be separately priced. Do not force installation. Existing buyers must be able to retrieve their entitled edition through the original marketplace or a future verified download channel. Backup/restore, update manifests, migrations, platform notifications and buyer authentication are still pending. The proposed SnowRealm Skill website and payment integration are deferred; no infrastructure dependency is introduced.

## Owner-only tool

On a trusted offline owner-controlled machine, install the project's build dependencies. Use owner-tools/issue_license.py to generate an encrypted Ed25519 private key outside the repository and export its public key. The interactive tool prompts for the passphrase, never includes it in CLI arguments or prints private material. Use a strong unique passphrase, restrict directory permissions, and maintain encrypted offline backups. Do not run real key generation in a shared AI execution environment; do not share the private key or passphrase, and do not commit either. The tool refuses overwrite and repository-local output. POSIX file creation requests mode 0600 for private/license files; Windows access controls and operational backups must be checked separately.

Commands (use owner-controlled external paths):

- `python owner-tools/issue_license.py generate /secure/issuer-private.pem`
- `python owner-tools/issue_license.py public-key /secure/issuer-private.pem /secure/issuer-public.pem`
- `python owner-tools/issue_license.py issue /secure/issuer-private.pem /secure/customer-license.json --edition creator`
- `python packaging/build_edition.py creator /output/SnowRealm-Creator-DEVELOPMENT.zip --issuer-public-key /secure/issuer-public.pem --issuer-fingerprint FINGERPRINT`

The last command requires an explicitly matched SHA-256 fingerprint of the raw Ed25519 public key. It embeds only the public key. Without this pair, the development archives include no issuer trust anchor. The issuer verifies the resulting license with the shared verifier before saving it. All licenses are series-bound and may have an optional UTC/timezone-aware expiry. Community does not need a license; effective paid privileges are the lesser of the verified license and the distribution ceiling. Neither archive generation nor licensing constitutes product release approval.

## Verification and remaining work

Linux Python 3.13.5: `xvfb-run -a env PYTHONPATH=src python -m unittest discover -s tests -v` (364 tests, 13.199s, OK); `python tests/browser_smoke.py` (12 grouped checks passed). 17 new tests compared with the 347-test batch: 11 edition tests and 6 owner issuer tests. The tests exercise encrypted key generation, actual signatures, incorrect key/password, expiry, series mismatch, tampering, file overwrite, metadata validation and pinned public key packaging. All five separate DEVELOPMENT archives were produced and checked for CRC, manifest hashes and absence of signing material and owner tools. Additional isolated CLI smoke checks extracted five temporary packages containing a fixture public key, used actual test signatures to verify each edition ceiling and unlicensed fallback, and built and installed a wheel containing the fixture public key and edition policy. Temporary fixture keys/licenses were not retained in the deliverables. Actual host installation, production key custody, secret asset segregation, all direct entrypoint gates, real commercial license issuance, stable v1 compatibility, updates and remote CI remain open.


## P01 application-layer acceptance

Current paid public services use shared entitlement checks. JobStore public lifecycle controls cannot enter production; canonical production service verifies the current approved scope and entitlement. Confirmation-based paid operations recheck entitlement. Read-only planning and validation remain intentionally available without production authority. Local code is not DRM. New paid services must extend the current test inventory. See docs/evidence/P01-core-closeout.md. Real owner keys and formal release remain pending.


## P08-T007 scoped edition isolation acceptance

Five separate pinned DEVELOPMENT archives were built, extracted to independent temporary directories, and each executed in its own Python process using its packaged issuer public key and a real ephemeral Ed25519 Enterprise fixture signature. Every feature was evaluated through the packaged policy: effective edition exactly matched the package ceiling, all higher features were denied. Shared new commercial_delivery/paired_capture modules included in the explicit host-file allowlist. Existing no-key/no-private-assets, deterministic ZIP and wrong-fingerprint negative tests retained. This is engineering-only isolation of distributed policies, not DRM or a sale-ready package; no production issuer key, paid private asset or real customer license. Owner key custody, final five commercial ZIPs and buyer authorization remain P09-T006/T012. See [evidence](evidence/P07-P08-commercial-boundary.md).
