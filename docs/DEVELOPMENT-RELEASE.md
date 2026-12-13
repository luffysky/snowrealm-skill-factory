# Development release candidate

The local release inventory records the exact source commit, fixed development version and SHA-256/size of every included asset. Native CI produces per-platform build-environment CycloneDX inventories and a combined npm candidate. Repeated packaging of identical input bytes must match; this is not a claim that independently compiled binaries are bit-identical.

Optional GitHub draft plan:

```sh
python packaging/github_draft_plan.py candidate.zip --commit FULL_COMMIT_SHA --repository OWNER/REPO
```

The command prints a structured plan only. It verifies the archive against the commit and generates an explicit draft/prerelease command. It does not contact GitHub, sign anything or authorize publication. Review the artifact hash and exact target before using the plan. Never upload customer data or private paid assets. Actual draft creation, remote asset readback, commercial signing, release approval and public distribution are separate gates. The existing product-level local release security gates remain unchanged.

Native contents inventory additionally records actual PyInstaller CArchive entry hashes and embedded PYZ module names, bound to the executable hash. It does not cover external OS dependencies or certify vulnerabilities.

Automated development QA: a successful main native push triggers a separate temporary draft-only release roundtrip. The job verifies local assets, uploads a uniquely named draft, reads back exact bytes, verifies draft status and deletes only that draft. It never publishes a release; actual PASS requires the recorded workflow evidence. No commercial authorization is implied.
