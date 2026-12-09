# SnowRealm Skill Factory — version pricing research

**Research date:** 2026-12-09  
**Status:** Market-informed proposal, not an approved price list. The project is still a v0.2 development package and several higher-tier features are not implemented. Do not list development ZIPs for sale.

## Market observations

| Observation | Evidence | What it means for Factory |
|---|---|---|
| Comparable downloadable AI skills are often sold as one-time purchases, with free samples and bundles. | [CreatorSkills pricing](https://creatorskills.co/pricing) currently advertises 80 free skills, $19 per premium skill, and a $49 toolkit; it explicitly states one-time/no subscription. | Supports free useful core plus paid time-saving/scale upgrades; subscription is hard to justify for a local ZIP utility with no hosted service. |
| Bundles are priced well below the sum of individual skills. | [CreatorSkills packs](https://creatorskills.co/packs) lists several $19 bundles and a $49 all-skills toolkit. | Price by saved work and recurring workflow, not by how many pages of instructions are inside the ZIP. |
| Skills depend on a compatible host; the runtime platform itself may impose its own account/plan limits. | [Anthropic's Skills overview](https://claude.com/resources/articles/skills) describes Skills as portable across products and able to include executable code; its current article lists Claude app availability as Pro, Max, Ultra, Team, and Enterprise. | Make host/account requirements visible. Factory price must not imply the buyer gets a paid AI plan or model usage. |
| ChatGPT subscription and API billing are separate. | [OpenAI billing help](https://help.openai.com/en/articles/9039756-managing-billing-for-chatgpt-and-the-api-platform) states the API platform has separate billing and API usage is billed independently. | A $0 Factory path must avoid mandatory API calls. This implementation uses the user's existing AI chat and a local packager. |
| n8n Cloud is paid after trial; self-hosted Community exists but carries deployment and license constraints. | [n8n pricing](https://n8n.io/pricing/) lists Cloud Starter at €20/month annual and Pro at €50/month annual; [n8n help](https://support.n8n.io/article/how-do-i-cancel-my-trial) says Cloud has no free plan after trial. The [license FAQ](https://support.n8n.io/article/can-i-use-your-license-for-my-use-case) explains Community is self-hosted under SUL and restricts customer-facing workflow construction/configuration. | Do not make n8n a prerequisite or bundle a customer-facing n8n editor into free Factory. Keep automation optional and separately licensed where applicable. |
| Individual Skill creation and publishing capability differs by AI provider/account and changes over time. | [OpenAI's GPT creation help](https://help.openai.com/en/articles/8554397-creating-and-editing-gpts) currently says personal ChatGPT accounts cannot create or publish new GPTs. | Sell a portable Skill package and honest instructions, not a promise that every host has a native store/publishing button. |

## Proposed price architecture

All values below are **launch hypotheses** for after the listed differentiators are actually shipped and P09-accepted. One-time prices are appropriate while the Factory is a downloadable, locally run product with no hosting or recurring model costs. TWD figures are rounded launch equivalents, not exchange-rate quotes.

| Edition | Proposed public price | Billing | Rationale and release condition |
|---|---:|---|---|
| Community | US$0 / NT$0 | Free | Keep the single-Skill path genuinely usable: guided interview, one product at a time, basic QA records, and ZIP export. User supplies the AI host and research capability. |
| Creator | US$19 / NT$590 | One-time | Aligns with the observed $19 premium Skill price while selling batch creation and creator workflow time savings. Ship documentation/support scope and test batch against a real host first. |
| Professional | US$49 / NT$1,490 | One-time | Anchors near the observed $49 creator toolkit; must include accepted benchmark comparisons, host adaptation, reproducible evidence exports, and meaningful commercial research workflow. No guaranteed sales or certification. |
| Studio | US$149 / NT$4,490 per year, **provisional** | Annual only after delivered | Currently no implemented differentiator beyond Professional. Hold sale until custom policies, shared project operations, role controls, and team handover are implemented and tested. Recheck whether annual billing is warranted then. |
| Enterprise | From US$1,200 / NT$38,000 per year, **provisional/custom quote** | Annual contract only after delivered | Currently no delivered enterprise policy feature. Do not sell until organization controls, audit/export, licensing/seat policy, migration/support terms, security documentation, and service obligations are concrete. This is a future planning floor, not a live quote. |

## Recommendation

1. Make Community the proof of utility, not a crippled demo. That is the implementation boundary being changed now.
2. For first commercial release, launch only Community, Creator, and Professional. Keep Studio and Enterprise visibly “planned / not available” until there is a real team/organization feature set.
3. Start Creator at $19 and Professional at $49 as US-facing one-time launch prices; offer an introductory 30–40% discount for the first cohort and measure conversion, refund rate, support burden, and completed packages before changing the list price.
4. Do not add a monthly subscription until we operate a continuously valuable hosted service. Do not market API, n8n, live research, marketplace placement, legal clearance, or guaranteed acceptance as included.
5. Validate price with actual buyer interviews and paid checkout tests. Competitor list prices show positioning, not demand or willingness to pay for Factory.

## Limitations

Research was a public-source scan, not a statistically representative pricing study. CreatorSkills is the closest observable downloadable-skill seller found in this pass; its price is not proof that buyers will pay the same for a Skill-making toolkit. Provider plan access and marketplace rules are volatile. TWD equivalents are rounded estimates; settle local tax, currency conversion, payment fees, refund rules, and regional purchasing power before publishing prices. Studio/Enterprise figures are intentionally marked provisional because those feature boundaries are not implemented.
