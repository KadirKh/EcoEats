# EcoEats Project Overview

**Assessment date:** 2026-12-13  
**Scope:** Initial, read-only review of the Django source, settings, templates, dependency manifest, repository files, and local Django checks. This is a prioritized engineering assessment, not a penetration test or a third-party dependency vulnerability scan.

## Executive summary

EcoEats is a server-rendered Django application for food donors and receivers, with account/profile management, donations and requests, feedback, messaging, and an admin dashboard. SQLite is the configured database. The README describes local development, but the repository does not currently provide a production deployment configuration or an automated CI workflow.

**Overall readiness: suitable for local development; not ready to deploy publicly without security and operational work.**

The most urgent issues identified in the initial review were:

1. Authenticated users could change their own profile role to `admin`; this is now mitigated in the current working tree by making roles immutable through profile editing and restricting profile creation to donor/receiver roles.
2. Chat allows open messaging between authenticated community members (as advertised in the UI); relationship-based controls are undecided. Dynamic message rendering has been changed to safe text insertion.
3. Multiple state-changing operations are triggered by GET links.
4. Production settings use a hardcoded insecure Django key and `DEBUG=True`; Django's deployment check reports six security warnings.
5. Uploaded license documents have no server-side PDF or size validation, and uploaded files are stored in the project media directory.
6. Automated coverage now includes role/authentication and chat regression tests; other app test modules remain placeholders, and no CI workflow was found.

## System at a glance

| Area | Current implementation |
|---|---|
| Application | Django project with `accounts`, `donor`, `receiver`, `adminpanel`, and `chat` apps; server-rendered templates |
| Authentication | Django's built-in `User`, session authentication, password validators, and a one-to-one `Profile` |
| Authorization | Role checks in views plus middleware enforcing explicit account blocks; admin-panel access accepts a profile role of `admin` |
| Database | SQLite file at the project root |
| Files | Local `media/` uploads and Django static files; development URL configuration serves media when `DEBUG=True` |
| Background work | A management command marks expired food and rejects pending requests; no scheduler configuration was found |
| Dependencies | Pinned `requirements.txt`; includes Django and a broad set of packages whose need by this application has not been established |
| Build and release | README documents manual setup and `runserver`; no GitHub Actions workflow, Dockerfile, or deployment manifest was found |
| Tests | Role, login, and block-state regression tests exist in `accounts/tests.py`, with chat tests in `chat/tests.py`; other app-level test files remain placeholders |

Primary entry points: [README.md](README.md), [settings.py](food_waste_redistribution/settings.py), [root URLs](food_waste_redistribution/urls.py), [accounts](accounts), [donor](donor), [receiver](receiver), [adminpanel](adminpanel), and [chat](chat).

## Findings and recommendations

### Critical priority — resolve before public exposure

#### 1. User-controlled role assignment enables admin access

The initial review found that the profile-edit view read `role` directly from submitted form data and saved it without validation. The admin panel considers a user an admin when their profile role is `admin`, so the registration form's omission of that choice did not protect the privilege boundary. The edit path now updates only phone and location; see [accounts/views.py:114](accounts/views.py#L114) and [adminpanel/views.py:38](adminpanel/views.py#L38).

**Recommendation:** Make role assignment server-controlled. Do not let profile-edit requests modify roles; enforce privileged roles using server-side Django permissions/groups or a tightly controlled admin-only action. Validate authorization in every admin view. Add tests proving a normal user cannot grant themselves an elevated role.

**Follow-up status:** Mitigated in the current working tree. Profile edits no longer accept or save a role; profile creation now requires authentication and accepts only donor/receiver roles. The existing admin-only promotion path remains guarded, with a regression test confirming a non-admin cannot use it. The focused `accounts.tests` suite passes.

#### 2. Chat rendering and messaging controls

The chat directory explicitly advertises starting a conversation with other community users, and the message queries are scoped to the logged-in user and the selected other account. The initial review overstated this as access to other users' threads: this pair filter does not return conversations between two other accounts. However, the product currently allows any authenticated user to initiate a chat with any other account, with no relationship-based eligibility or abuse controls. The polling UI previously interpolated stored message content into `innerHTML`, creating a stored script-injection risk. The polling renderer now inserts message content and timestamps using DOM `textContent`. See [chat/views.py:23](chat/views.py#L23), [chat/views.py:50](chat/views.py#L50), and [chat/chat.html:387](templates/chat/chat.html#L387).

**Recommendation:** Keep open messaging if that is the intended product behavior; otherwise, define the allowed relationship (for example, an existing donation request) before introducing conversation membership checks. Add abuse controls and tests for the selected policy. Continue rendering untrusted message content as text, and consider pagination, message-size limits, and a slower or event-driven polling strategy as usage grows.

**Follow-up status:** Dynamic polling now uses text nodes instead of `innerHTML`; tests cover escaped initial history and ensure polling responses contain only the selected user pair's messages.

#### 3. Mutations are exposed as GET actions

Donor actions such as deleting a listing, marking it expired, and approving/rejecting/completing requests are linked as GET requests in templates, and their views do not require POST. GETs can be triggered unintentionally by crawlers, prefetching, or third-party page content. The profile/logout flows also include state changes that should use explicit methods. See [donor/urls.py](donor/urls.py), [donor/manage_food.html:379](templates/donor/manage_food.html#L379), [donor/view_requests.html:331](templates/donor/view_requests.html#L331), [donor/views.py:135](donor/views.py#L135), and [accounts/views.py:82](accounts/views.py#L82).

**Recommendation:** Require POST for every mutation, preserve CSRF middleware, and render mutations as POST forms with CSRF tokens. Return an explicit 405 for unsupported methods. Add tests for GET rejection and authorized POST behavior.

### High priority — before production launch

#### 4. Production security settings are not configured

The project has a hardcoded `django-insecure-` secret key and `DEBUG=True`; `ALLOWED_HOSTS` only lists local/test hosts. `python manage.py check --deploy` reported six warnings: missing HSTS duration, no HTTPS redirect, insecure/absent secure session and CSRF cookies, insecure/predictable secret key, and `DEBUG=True`. Evidence: [settings.py:23](food_waste_redistribution/settings.py#L23), [settings.py:27](food_waste_redistribution/settings.py#L27), [settings.py:29](food_waste_redistribution/settings.py#L29).

**Recommendation:** Separate development and production configuration; load secrets and hostnames from deployment environment/secrets management; fail startup when required production values are missing. Configure HTTPS redirects and secure cookies at the application/proxy boundary. Enable HSTS only after HTTPS is fully enforced and validated. Rotate the key if it has ever been used in a real deployment.

#### 5. License upload validation and privacy controls are insufficient

The license field says “PDF only”, but it is a generic `FileField`/`FileField` form with no server-side file-type or size validator. Files are stored under `media/licenses/`; the project does not define private object storage or authenticated download controls. See [accounts/forms.py:17](accounts/forms.py#L17), [accounts/models.py:15](accounts/models.py#L15), and [settings.py:138](food_waste_redistribution/settings.py#L138).

**Recommendation:** Validate file size and content server-side (extension alone is not sufficient); consider malware scanning. Store sensitive uploads outside the public web root and serve them only after authorization. Define retention/deletion rules and access auditing.

#### 6. Repository contains tracked uploaded documents and generated static output

The initial review found that `.gitignore` already excludes `media/` and `staticfiles/`, but Git was tracking files in both paths. It also tracks Python bytecode despite the existing `*.pyc`, `*.pyo`, and `__pycache__/` rules. The tracked media includes license-directory documents; their contents were not inspected. See [.gitignore](.gitignore).

**Recommendation:** Determine whether the tracked documents contain personal or confidential information. Remove sensitive uploads from version control and follow the hosting provider's history-cleanup and credential/data response process if exposure is confirmed. Stop tracking generated `staticfiles/`; verify ignore rules apply. Avoid committing user data and build products.

**Follow-up status:** The ignore patterns already covered the tracked artifacts, but `.gitignore` has now been replaced with a broader Python/Django policy covering local secrets, generated databases/logs, caches, build outputs, and test tooling. The source `static/` directory remains trackable, and `.env.example` is explicitly allowed. Staged removal from Git tracking for 345 ignored files (78 bytecode files, 265 collected static files, and 2 media uploads) is pending; local copies were preserved, and no ignored-but-tracked files remain. No `.log` files were tracked. A commit applies the cleanup to the current repository tree but does not remove files from earlier Git history.

#### 7. Request and feedback invariants are not enforced robustly

Food requests are created before the listing status is updated, with no transaction or database-level uniqueness constraint shown. The receiver page calculates whether a request already exists after the POST flow, but the POST flow does not use that result to prevent duplicate requests. Concurrent requests can therefore race, and feedback creation is handled through raw request fields rather than the defined `FeedbackForm`. See [receiver/views.py:79](receiver/views.py#L79), [receiver/views.py:86](receiver/views.py#L86), and [receiver/views.py:102](receiver/views.py#L102).

**Recommendation:** Validate allowed state transitions and ownership on the server. Use database constraints for invariants (such as one request per receiver/listing, if that is the intended business rule) and atomic transactions for status/request updates. Bind and validate the existing form or a dedicated form for feedback. Add duplicate/concurrency and state-transition tests.

#### 8. Profile updates bypass form/model validation

Profile edits still accept raw `POST` values for phone and location rather than using a bound form, which bypasses consistent field validation. Role edits are no longer accepted, and the profile-creation view now requires authentication. See [accounts/views.py:114](accounts/views.py#L114) and [accounts/views.py:176](accounts/views.py#L176).

**Recommendation:** Use a dedicated `ModelForm` with an explicit editable-field allowlist for the remaining editable fields, and keep privileged fields out of user-editable forms.

#### 9. Sign-in approval and account blocking were conflated

Previously, `is_verified=False` prevented login and caused middleware to log out the user on later requests. The admin toggle changed that same field to both “verify” and “block” accounts. This meant a newly registered or previously unverified user could not sign in until an administrator approved them.

**Follow-up status:** Login no longer requires admin verification. A separate `is_blocked` flag now defaults to false, is enforced by login and request middleware, and is the field controlled by the admin block/unblock action. Existing verification values are preserved as separate information; existing accounts default to unblocked because the prior field cannot distinguish pending approval from an intentional block. Ten account-role/authentication regression tests and two chat tests pass in the current worktree.

### Medium priority — reliability and maintainability

#### 10. No automated test or CI gate

The discovered `tests.py` modules now include focused role/authentication and chat tests, but coverage remains narrow and the other app test modules contain placeholders. No CI workflow was found under `.github/workflows/`; the `.github` content found is modernization tooling rather than an application build pipeline.

**Recommendation:** Add a minimal CI workflow that installs the supported Python/Django versions, runs `manage.py check`, migration drift checks, and tests. Start tests with the highest-risk boundaries above, then cover registration, role verification, donor/receiver ownership, food-request transitions, feedback, and chat access. Keep test data isolated from the local SQLite database.

#### 11. SQLite and local file storage constrain deployment resilience

SQLite is suitable for local/small-scale use, but concurrent writes, operational failover, and horizontal scaling are limited. Local media storage also requires explicit persistent volumes and coordinated backups. See [settings.py:82](food_waste_redistribution/settings.py#L82) and [settings.py:139](food_waste_redistribution/settings.py#L139).

**Recommendation:** Before scaling or operating a production service, select a managed relational database and durable private file storage. Document backup frequency, retention, encryption, restore testing, and recovery objectives. Do not treat copying a live SQLite file as a verified backup.

#### 12. Expiry handling is not scheduled by the repository

The project has a `check_expiry` management command, but no scheduler or deployment hook was found. Expired listings therefore depend on an operator or an external, undocumented scheduler running the command. The command performs per-record saves and log inserts. See [check_expiry.py](donor/management/commands/check_expiry.py).

**Recommendation:** Schedule the command through the chosen platform's managed scheduler, monitor success/failure, and make retries safe. Add tests for expiry boundaries and pending-request handling.

#### 13. Dependency set and upgrade process need ownership

`requirements.txt` pins Django and many packages, including packages that appear unrelated to the inspected web app (for example Flask and TensorFlow). Their actual use has not been fully established, and no dependency vulnerability scan was run.

**Recommendation:** Confirm direct imports/use, remove genuinely unused dependencies, separate runtime from development/test dependencies, and use an automated dependency advisory/update process. Run a Python dependency vulnerability scan before launch and after dependency changes; review advisories rather than assuming exact pins are safe.

#### 14. Migration history is unusually fragmented

The donor app has 21 sequential migration files, many of which alter the food expiry field. A dry-run migration check reported **“No changes detected”**, so models and migration state currently agree.

**Recommendation:** Keep migrations as the schema-change source of truth. Test a fresh database migration and an upgrade from a representative backup. Consider migration cleanup only as a separate, carefully tested maintenance task; do not casually rewrite applied migrations.

#### 15. Operational visibility and external resources are incomplete

The app records business activity, but the reviewed project has no documented production logging, error alerting, health/readiness checks, or backup/restore runbook. Templates load scripts/styles from CDNs and call the public Nominatim geocoding service; reliability, privacy, and rate-limit behavior are not documented. The footer displays “ISO 27001 Secure” and “System: Operational,” for which no evidence or live status integration was found.

**Recommendation:** Add structured server logs with request correlation, error monitoring, health/readiness endpoints, and an operator runbook. Document external-service dependencies and failure behavior; apply appropriate CSP/SRI controls to third-party assets where supported. Remove or substantiate compliance and availability claims.

## Suggested improvement sequence

1. **Contain privilege and data-exposure risks:** remove self-service role changes; restrict chat participants; render message content safely; change mutations to POST; validate and privatize uploads; review tracked user documents.
2. **Make production configuration explicit:** split development/production settings, secure secret management, hosts, HTTPS, cookies, static/media serving, and database configuration. Re-run `check --deploy` in the actual deployment environment.
3. **Prove critical behavior:** add tests for authorization, request state transitions, uploads, chat, and CSRF/method handling; add CI to run checks, migrations, and tests.
4. **Establish operations:** choose production database/storage, backups and restore drills, scheduled expiry processing, health checks, logs/alerts, and deployment/rollback instructions.
5. **Reduce ongoing risk:** audit/prune dependencies, automate advisory monitoring, document external services, and review migration/retention policies.

## Validation and limitations

- `python manage.py check --deploy`: completed; Django reported six deployment-security warnings listed above.
- `python manage.py makemigrations --check --dry-run`: completed; no model/migration drift detected.
- `accounts.tests`: four focused role-security regression tests passed. The other discovered test modules still contain placeholders rather than substantive coverage.
- No dependency advisory scan, penetration test, production deployment review, or upload-content inspection was performed.
- Review was read-only apart from this report. Existing modified bytecode files in the worktree were present before the review and were left untouched. No application source, configuration, uploaded file, or migration was changed, and no commit was made.
