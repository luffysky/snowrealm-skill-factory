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


## Browser localization engineering increment
The optional offline planner has localized primary labels, safety notices, confirmations, handover text and main statuses in all 15 locales, actual HTML lang/dir (Arabic RTL), independent product language selection across 15 codes and an explicit session language switch preserving draft data. Validation details use the original Traditional Chinese messages in zh-TW and a localized general invalid-data message in other locales. Core machine-readable identifiers remain stable. The Chromium mobile emulation tests switch all locales, preserve the draft, inspect actual computed direction, check touch target size and horizontal overflow. This is not full P03-T013 acceptance: desktop/native detailed labels, CLI human-readable errors, localized reports/documents, date/number/currency formatting and actual device/linguistic review still need verification. No claim of complete localization.


## Desktop and localized presentation engineering increment
A shared presentation resource contains the fifteen locale catalogs, human-readable error messages, localized summary and quickstart rendering, date/number/explicit minor-unit currency formatting (no conversion). Desktop primary buttons/dialogs and scope/authorization notices use these resources, with Arabic form column order and packing mirrored. CLI `localized-summary FILE --language CODE` retains original structured response and adds translated human-readable summary; `localized-guide --language CODE` renders the current module menu and safety notices. Stable command/field IDs, protocol JSON, developer documentation and actual user-generated content are not translated. This is an incremental localization surface, not a claim of full documentation translation or native-speaking linguistic review. Changing desktop language preserves persisted workspace and other language preferences; in-memory unsubmitted form values are not retained. Native host, OS dialogs, fonts/shaping and real device accessibility remain separate verification.

Native first_run now uses localized primary messages and explicit no-tool limitations in all 15 languages; technical identifiers remain stable. The desktop module selector renders localized module names with stable IDs. `--human-language CODE` adds a localized summary on stderr for parsed commands (stdout remains machine JSON); malformed command-line arguments retain the generic stable JSON error. User-facing report summaries retain the original untrusted payload and grant no authority. The localized primary-interface engineering target does not imply full translation of developer docs, OS dialogs or user-supplied contents; the localized commercial installation/operation/troubleshooting manuals remain P08-T001, human linguistic review and actual mobile/Owner testing remain P09.

### P03-T013 engineering acceptance (2026-12-08)
[Evidence](evidence/P03-P04-closeout.md): all fifteen primary localized UI/Native/CLI presentation routes and real Tk module selection/locale switch, Arabic mirrored desktop controls, Chromium actual RTL and responsive emulated mobile, no-tools novice fixture, explicit date/number/currency formatting passed. This completes the existing interface engineering acceptance, not the actual human/device/linguistic acceptance. Detailed commercial user manuals are P08-T001; machine identifiers, third-party OS dialogs and user content stay as authored; P09-T003/T010/T012 still requires full commercial multilingual review, actual iOS/Android and Owner tests. Desktop language switch explicitly warns that unsent fields clear; persisted jobs and other language preferences remain unchanged. No claim of universal RTL shaping across OS/fonts.
