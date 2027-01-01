# Magister for Home Assistant — Implementation Plan

| | |
|---|---|
| Status | **Approved by PM (2026-11-09)** |
| Date | 2026-11-09 |
| Based on | `docs/design/high-level-design.md` |

## Working method

1. For each milestone the Architect writes `docs/milestones/Mx-<name>.md` (scope,
   tasks, acceptance criteria). **The PM approves it before work starts.**
2. A **Developer session** (Sonnet 5.5, medium effort) implements it on a feature branch
   and reports back.
3. A fresh **Reviewer session** (Opus 5.5, medium effort) reviews against the milestone
   doc, the HLD and the quality bar. Findings go back to a Developer session until resolved.
4. The Architect summarizes the result. **The PM accepts the milestone** (for M1/M2/M4 this
   includes a hands-on check with a real account, because developers have no credentials).

## Milestones

### M0 — Repository foundation
Repo skeleton for a HACS custom integration: `custom_components/magister/` stub
(manifest, empty setup), `hacs.json`, `pyproject.toml` (ruff, pytest, mypy config),
`requirements_test.txt`, GitHub Actions (tests, ruff, hassfest, HACS validation),
README stub, LICENSE.
**Done when:** CI is green on an integration that loads but does nothing.

### M1 — Auth spike + API client *(highest risk, first)*
`api/` package: `auth.py` (full login incl. dynamic `authCode` scrape, TOTP, silent
renew, token expiry), `client.py` (account, children, appointments), `models.py`,
`errors.py`. `tools/magister_cli.py` for the PM: log in, list children, print a week,
optionally dump **anonymized** JSON. Unit tests with mocked HTTP.
**PM verifies:** the CLI works for each of their tenants/accounts (incl. 2FA if relevant).
Confirm the Status/InfoType codes and the `status=1` behaviour from the dumps.
**Go/no-go:** if unattended login turns out to be infeasible, we stop here and revisit R1.

### M2 — Config flow, coordinator, calendar (MVP)
Config flow (account → children), coordinator with the sync window, calendar entity
per child, event mapping incl. prefixes (`mapping.py`), devices, NL/EN translations.
**Done when:** the PM installs it via HACS (custom repo) on their HA and sees correct
calendars for all children, including cancelled lessons and tests.

### M3 — Robustness & options
Options flow (children, window, interval) with entity/device cleanup, reauth flow,
error handling/backoff, keeping last good data, diagnostics with redaction, logging
review (no secrets), test coverage targets met.
**Done when:** the reviewer signs off failure scenarios (wrong password, expired session,
Magister down, child removed) with tests.

### M4 — Release 1.0
README (NL + EN): installation, setup, TOTP secret how-to, troubleshooting, privacy note;
CHANGELOG, version tagging, GitHub release, HACS validation green.
**Done when:** v1.0.0 is tagged and installable via HACS custom repository.

## Backlog (post-v1, needs a new PM survey)
- Sensors: first lesson tomorrow, next lesson, cancelled lessons today/tomorrow.
- Homework/test sensors (open homework, tests this week).
- HA events on schedule changes (cancellation, new test) for automations.
- On-demand fetch for calendar ranges outside the sync window.
- Grades, absences; SSO login support; publishing `api/` as a PyPI library.
- **Passkey login** (discussed 2026-11-13, **not scheduled** by PM decision: no urgent need).
  Technical note for later: HA cannot use the user's own passkey. It could register its own
  software passkey via Magister's pairing step (`pair-fido`) and then sign logins instead of
  storing the password. This is undocumented and Magister may reject software authenticators,
  so it would need a spike first.
  - Update 2027-01-01 (PM: on the ideas list, not now). The login bundle (Dec 2026) has a `fido`
    login step (`clientResponse`, assertion options) and, after login, a `pairfidopromo` step with
    `pair-fido` (`attestationResponse`) and `skip-pair-fido-promo` (reasons `user-skip`,
    `browser-not-supported`, `non-user-verifying-platform-authenticator`).
  - Proposed spike: a stand-alone script, run with the PM's account: log in once with password and
    TOTP secret, register a software passkey at the promo step, then log in with the passkey only and
    check whether Magister accepts it without a TOTP code. If it works: a milestone for passkey login
    as an option next to password + TOTP secret (the password and secret can then be removed from HA;
    the key can be revoked separately in Magister).
- **Clearer TOTP secret error** (idea, 2027-01-01): when the secret field contains a 6-digit code,
  say "this looks like a code from your app; enter the secret you got when pairing", and accept
  hyphens in the secret. A PM entered the 6-digit code instead of the secret and got only
  "invalid_totp"; the login log showed "The TOTP secret is not valid base32".
- **Passkey promo step** (idea): if Magister starts showing `pairfidopromo` to accounts, skip it
  like the website does for unsupported browsers (`skip-pair-fido-promo`, reason
  `browser-not-supported`) instead of failing with `unsupported_login`.

## Publication
- HACS default store: **on hold** (PM, 2026-11-14) pending Magister's policy and a personal test period.
  See `docs/plan/hacs-default-submission.md`.

## Post-1.0 follow-ups (from the final review, non-blocking)
- Duplicate-child repair: log the warning again after a restart (`issue is None or not issue.active`),
  only once per pair; resync when the duplicate is fixed on a not-loaded entry; tests that go through the options
  flow/update listener and assert both entries' issues.
- Proper fix for shared children: put the account id in the calendar unique_id/device identifier, with a
  config-entry migration (so two parents can each add the same child).

## Follow-ups from the PM's live test of the AI coach (2026-11-15), for 1.7.1
- `list_homework`: the default overdue list can be very long (all open past items in the sync window, e.g. ~35
  for a child who never ticks). Default to the last 7 days, with the rest on request.
- `list_homework`: cancelled lessons are listed as overdue open items; exclude them.
- A user linked to a child whose coach is not enabled gets "not linked"; give a clearer message
  ("linked, but the AI coach is not enabled for this child").
- README, connecting Claude (verified by the PM with a remote connector):
  - the connector URL is `https://<ha>/api/mcp`;
  - "Use Claude's published identity" works once the reverse-proxy settings are right (before that: "couldn't
    register"); "Use your own OAuth client" with client ID `https://claude.ai/` also works, as a fallback;
  - behind the NGINX add-on, `use_x_forwarded_for` and `trusted_proxies` (172.30.33.0/24) are needed;
  - "Require an administrator account" off, saved with the last Submit;
  - "Local access only" must be off for the user;
  - with several Magister logins, enable and link the coach in each entry.
- Verified live: parent role, subtasks with minutes and `created_by: parent`, refused `set_progress`,
  `invalid_minutes`, cross-child refusal, over-maximum, labels and overrides, and their cleanup.

## Follow-ups after the 1.8.0 live test (2026-11-16)
- Verified live: subject notes appear in `list_homework` `context`; a parents-only note is stored as such; a circumstance
  lowers the day's maximum in `get_overview` and on the card (over-maximum warning); a medical note was refused; clearing
  removed every note and restored the normal maximum.
- `get_overview` tool description still says a circumstance can only lower the maximum (it can also raise it), and that
  `daily_max_period` always has text (not for a student and a parents-only period).
- README: after an update that adds tools, reload the connector's tools in Claude (Settings, Connectors); an AI session
  that started earlier may keep its old tool list until a new conversation is started.

## Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Magister changes the login flow / `authCode` | Integration stops working | Isolated `auth.py`, clear `MagisterAuthError` → reauth/repair message; quick-fix process |
| Login turns out infeasible for the PM's accounts (SSO, captcha) | Blocks v1 | M1 spike before any HA work; go/no-go |
| Developers cannot test against real Magister | Bugs only found at the PM | CLI harness, anonymized recorded fixtures, PM verification in M1/M2 |
| Rate limiting / account lockout by repeated failed logins | Account locked | No automatic retry after `invalid_auth`; go straight to reauth; backoff on 429 |
| Privacy (children's data in fixtures/logs) | Data leak | Anonymize fixtures, redaction in diagnostics, review checklist item |
