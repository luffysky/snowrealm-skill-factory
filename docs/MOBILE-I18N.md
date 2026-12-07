# v1.0 mobile and internationalization requirements

Approved scope: mobile-only customers and natural first-use interaction for international users. Core implementation remains first; complete localization and acceptance follow before v1.0 release. No new phase.

## First launch
- Load a language-neutral selector before environment setup, using native language names. Recommend the host/browser locale when available, without silently forcing a language.
- Initial localization target: en, zh-TW, zh-CN, ja, ko, es, pt, fr, de, id, vi, th, hi, ar, ru. Do not advertise a locale as complete until translations and end-to-end tests pass.
- Persist only user-confirmed preferences where supported; otherwise ask again. Allow language changes anytime. Use explicit language tags and a documented English fallback.
- Separate interface, conversation, research and product/documentation languages from target market. Preserve selected preferences in handover as data, not authority.
- Externalize GUI, CLI, HTML, AI Native prompts, onboarding, errors, reports and documentation. Support RTL, Unicode, local date/number/currency formatting. Keep machine-readable IDs, schemas and status codes locale-neutral.

## Mobile
- AI Native and text-only paths must not require a computer, GitHub, shell, paid API or local Python. Responsive HTML is an optional companion, not a prerequisite.
- Distinguish device capability from host capability: a phone may invoke remote file, code and browser tools if actually available. Never claim execution, testing, ZIP generation or persistence when unavailable.
- Provide numbered text choices when rich controls are unavailable, copyable handover, file exchange when supported, and explicit blocked/not-run states.
- Test actual iOS and Android hosts, touch layouts, file import/export, interruption and resume, first-language selection, language switching and a complete novice workflow. Test each advertised locale, including RTL and fallback. Verify product language and market independence.

## Existing checklist mapping
P00-T007/T008/T009/T010: language-first bootstrap, preferences and low-capability route.
P02-T004/T011: portable locale preferences and mobile handover.
P03-T005/T008/T009/T010/T013: responsive and native interactions, shared localization and usability.
P04-T005/T008/T011: actual mobile host and pure-text compatibility.
P05-T003/T011: market and research-language independence.
P06-T010: product language independent of UI.
P08-T001: localized install, operation and troubleshooting.
P09-T003/T004/T010/T012: multilingual/mobile release acceptance.
