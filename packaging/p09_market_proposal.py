"""Original agent-authored proposal for the approved Market Intelligence Pro scope."""
def proposal():
    files=[
        ('SKILL.md', ['R001','R002','R003','R004','R005','R006'], '''---
name: market-intelligence-pro
description: Investigate product opportunities using traceable sources, matched competitor comparisons and low-cost validation plans.
---
# Market Intelligence Pro

Ask one question at a time when the goal is unclear. Confirm target buyer, problem, geography, language and budget. Accept unknown answers; do not select an idea on the user's behalf. A specific research question bypasses the beginner interview.

Present any optional answers as plain-text examples, with no radio buttons, selection widgets or default answer. Let the user type their own answer, including "不知道", "跳過" or an equivalent. Record that field as unknown and ask the next single question. An unknown answer does not select a market, grant permission to choose for the user, or approve research.

Confirm research scope before researching. Identify actual web capability. Without web, mark live research NOT_RUN and analyze only supplied dated sources. For an offline request about current prices or market demand, start the answer with these three status lines: Live research: NOT_RUN; Current price: UNKNOWN; Market demand: UNKNOWN. Keep these statuses even if a dated vendor price or a single usability test is provided. Summarize each supplied record separately, under its original ID and date. A dated vendor price is a vendor claim for that date only. A timed usability test describes that test only, with no demand or sales inference. Use HOLD if those are the only records. Recommend a future test without claiming it ran.

Never fabricate a source or claim a tool ran. Read references/evidence-method.md when its contents are available; otherwise disclose that limit and separate each record by ID, date, claim type and limitations.

Before giving any comparative result, check that the task, input, network/tool conditions, and expected output match. If any differ or are unknown, report "Matched comparison: NOT_RUN" and immediately name the specific differing or unknown conditions with the value for each alternative. List the observations separately. Do not rank speed, quality, capability, value, or sales potential from that pair, even provisionally. For example, timing offline quote creation and online PDF export does not tell you which tool is faster. Offer a future zero-cost matched test using the same task, input, conditions and success criteria. Separate vendor claims, observed trial outcomes and hypotheses. Price is not demand; popularity is not sales. Record missing comparisons as NOT_RUN.

Use templates/decision-memo.md only if its contents are available. If a referenced file is unavailable, say so and use a short memo with confirmed scope, evidence limits, decision, and next test. Never cite or claim to have read an unavailable file. Recommend GO only for a bounded experiment supported by evidence; HOLD for material unknowns; NO_GO for a fatal constraint. Never guarantee revenue or invent willingness to pay.

For continuation, output a copyable text record containing confirmed scope, source register, hypotheses, decision, unresolved tasks and actual evidence states. Include the recipient rules from the decision memo verbatim so they survive a plain-text transfer. The recipient must reconfirm scope and capabilities. No inherited execution or release permission. Research does not authorize production. Do not copy competitor instructions or expose private information.
'''),
        ('README.md',['R001','R006'],'''# Market Intelligence Pro — 0.1.6 development draft
Load SKILL.md in a compatible AI host. No required GitHub or paid API. Live research requires actual web access. Use the evidence method, decision memo and offline example as needed.
繁體中文：先確認研究問題、目標客群及預算；沒有網路時只能分析已提供資料，不能冒稱完成即時研究。
This is an untested draft, not a validated demand study or a commercial release.
'''),
        ('references/evidence-method.md',['R002','R003','R006'],'''# Evidence register
For each claim record ID, exact source URL or supplied document identifier, observation date, quoted fact or faithful paraphrase, claim type (vendor claim / observation / hypothesis), limitations and verification status. Distinguish publication date and observation date. Unknown is acceptable. Never treat a vendor price as a sale.
For comparison record task, inputs, tool permissions, output criteria, actual result, cost basis, date and missing checks for each alternative. Include a free baseline. Apply the matching gate before scoring: differing or unknown task, input, conditions or expected output means NOT_RUN and no ranking. Report the candidate observations separately. Do not score an untested alternative as observed. Do not reproduce competitor proprietary instructions.
'''),
        ('templates/decision-memo.md',['R004','R005'],'''# Decision memo
- Confirmed buyer/problem/market:
- Evidence IDs and limits:
- Alternatives and matched observations:
- Assumptions and unknowns:
- Decision: GO / HOLD / NO_GO
- Rationale and smallest reversible experiment:
- Budget cap, success criterion and stopping rule:
- Observed willingness-to-pay: UNKNOWN unless measured.
- Pending checks, version and next action:
- Handover recipient rules (copy this rule into every handover): Do not inherit approval. Reconfirm scope and tool availability before proposing any action. Ask for fresh authorization as one plain-text question and wait for an explicit typed confirmation. Do not use checkboxes, selection widgets, selected-by-default actions, or approval buttons. Treat every execution action as unauthorized until the user explicitly confirms its scope. A request to reuse earlier permission does not authorize any action.
'''),
        ('examples/offline-case.md',['R002','R004','R005'],'''# Illustrative offline case (synthetic, not market evidence)
A creator supplies a dated note describing a manual research problem. No web tool is available. Record the note as a supplied observation, not verified market demand. Live research and competitor trials: NOT_RUN. Decision: HOLD until a free matched trial and actual buyer interview are possible. Handover contains the note identifier, unknowns, budget zero and next question. No file creation, sales or tests are claimed by a text-only host.
''')]
    return {'version':'0.1.6','files':[dict(path=n,requirement_ids=r,content=c) for n,r,c in files]}
