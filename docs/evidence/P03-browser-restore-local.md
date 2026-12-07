## Offline planner restore

Local Linux tests executed: `python tests/browser_smoke.py` (10 grouped checks passed, no HTTP requests or JavaScript errors); `PYTHONPATH=src xvfb-run -a python -m unittest discover -s tests -v` (214 tests, 7.962 seconds, OK).

Verified matching local Git blob hashes for HTML 3f998c517199704cf927c1a85f634a815f32d469, browser tests 5a31f8d1b02d9ee6b4d871832e60ded2084024b7, and CLI 3ce4d696ef8193aac6a553c68c90900de151c855. Commits 4340dfe, 667c424, 6b38f1d, 9e8693b.

Restore uses explicit file selection and consent, no browser persistence. The browser checks schema and denies imported authorization; JSON.parse normalizes duplicate keys, unlike the Python receiver which rejects them. Browser test uses set_content, not a real file URL. No cross-platform or actual AI-host acceptance, automatic promotion to reviewed planning, or remote CI claimed. Master checklist remains unchanged.
