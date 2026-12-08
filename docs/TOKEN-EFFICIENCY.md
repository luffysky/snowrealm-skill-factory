# Token and host usage efficiency

Goal: reduce avoidable context and repeated calls at equivalent quality. Never omit safety, permissions, scope approval, required tests, rights or release evidence to reduce usage. The user may have a flat subscription, a quota, metered API charges, or no usage telemetry. Treat these separately.

## Default behavior
- ECO (default): summarize current state, load at most two relevant reference documents initially, request specific sections or diffs, use deterministic tools for calculations, schema checks, hashes, packaging and exact output comparisons. Do not load all locale files, source files, history, or test logs. Do not regenerate unchanged artifacts. Show only changes, evidence, blockers and next action unless asked for a full report.
- BALANCED: use more cases or documents when necessary for quality; preserve the same gates.
- DEEP: explain additional cases, repeats, tool calls, time and possible charges before expanding a batch. Require genuine user consent for paid API use or any extra expenditure. Do not infer consent from the edition, host, subscription or existing API key. No unbounded retries or parallel subagents by default. Stop on repeated failures or quota warnings, preserve a checkpoint and report the blocker.
- Initial document count is a planning target, not an enforced host budget. Load more relevant resources when needed to satisfy a requirement; do not silently skip mandatory evidence. Respect the user's stated budget. If the host offers verified cost/call ceilings, use them before invoking paid work. Otherwise disclose best-effort control and stop before unauthorised additional expenditure.

## Measurement
Record only provider/host-reported input, output, cache and total tokens when available; distinguish their definitions and scope. Use UNKNOWN for unavailable telemetry, never zero or fabricated values. Track UTF-8 bytes, files loaded, calls, retries and elapsed time separately when observed; none is a token count. Dollar estimates require a documented current rate and an actual or explicitly estimated usage basis; subscriptions are not unlimited. Do not read private billing data or transmit telemetry without permission.

## Comparison
Predefine matched model/version, tools, inputs, expectations and repetition counts. Compare quality, completion, rework, observed usage and cost at equivalent acceptance. If usage or conditions cannot be verified, disclose the gap; never advertise a fixed saving. Pilot a small set, evaluate whether to expand, and run required full regression before release. Benchmark results and budgets do not grant release authority.

## Packaging
SKILL.md is the compact router. File and text kits ship reference documents separately. START-TEXT.md contains only the router and navigation instructions; paste only the current resource if a pure-text host cannot read files. The static 6 KiB entry target is a size proxy, not a token guarantee. Full reference files remain available and required gates remain in force.
