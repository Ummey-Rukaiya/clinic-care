# Git and GitHub workflow guide (do this yourself, it is your evidence)

The marking scheme says **"Git history must show your own contributions."** The code I gave you is the
baseline. The steps below create real history that only you can make: feature branches, TDD cycles,
a reviewed-and-revised pull request, a rejected pull request, and a merge conflict. Budget about 2 hours.

## 0. One-time setup

```bash
cd clinic-care
git init -b main
git config user.name  "Ummey Rukaiya"
git config user.email "your-github-email"
```

Create an empty repository on GitHub named `clinic-care` (no README), then:

```bash
git remote add origin https://github.com/<your-username>/clinic-care.git
```

## 1. Baseline commits on `main` (several small commits, not one)

Commit in this order so the history reads like a project, not a dump:

```bash
git add .gitignore requirements.txt pytest.ini
git commit -m "chore: add project config and dependencies"

git add app/errors.py app/db.py app/models.py
git commit -m "feat: add domain errors, SQLite schema and data models"

git add tests/conftest.py tests/unit/test_patients.py tests/unit/test_doctors.py
git commit -m "test: add patient and doctor validation tests"
git add app/patients.py app/doctors.py
git commit -m "feat: implement patient and doctor services"

git add tests/unit/test_events.py tests/unit/test_appointments.py
git commit -m "test: add appointment booking rules and event tests"
git add app/events.py app/appointments.py
git commit -m "feat: implement appointment service with Observer event bus"

git add tests/unit/test_notifications.py tests/unit/test_billing.py tests/unit/test_reports.py
git commit -m "test: add notification, billing and report tests with mocks"
git add app/clients.py app/notifications.py app/billing.py app/reports.py
git commit -m "feat: add Factory notifiers, Strategy fees, Adapter payments, reports"

git add app/web.py app/__init__.py app/templates run.py tests/unit/test_api.py
git commit -m "feat: add Flask JSON API and booking page"

git add docs/openapi.yaml tests/unit/test_openapi_contract.py
git commit -m "docs: add OpenAPI spec and contract test that keeps it in sync"

git add tests/e2e tools docs/coverage_summary.txt .github README.md docs/GIT_GUIDE.md
git commit -m "ci: add GitHub Actions, Selenium test, README"

git push -u origin main
```

Open the **Actions** tab and take a screenshot of the first green run (the report needs it). If the
Selenium test fails in CI, read the log; Chrome is preinstalled on `ubuntu-latest`.

## 2. Your own features, written test-first (red, green, refactor)

Do each feature on its own branch. For every one: **write the test, run it and watch it fail (red)
and commit it, then write the smallest code that passes (green), then clean up (refactor).**
Screenshot the red and the green terminal output for the report.

### Feature A: `feature/patient-search` (this one gets merged normally)

```bash
git switch -c feature/patient-search
```

1. Add to `tests/unit/test_patients.py`:
   ```python
   def test_search_finds_partial_name_ignoring_case(patients):
       patients.add("Rahim Uddin", "01712345678", 30, preferred_channel="sms")
       patients.add("Karim Ali", "01812345678", 40, preferred_channel="sms")
       assert [p.name for p in patients.search("rah")] == ["Rahim Uddin"]

   def test_search_with_no_match_returns_empty_list(patients):
       assert patients.search("zzz") == []
   ```
2. `pytest` shows red. `git commit -am "test: add failing tests for patient search"`
3. Add `search(self, text)` to `PatientService` (hint: `WHERE lower(name) LIKE ?`). Green.
   `git commit -am "feat: implement patient search"`
4. Optional: add `GET /api/patients?name=...`, **and** document it in `docs/openapi.yaml`.
   Your contract test will fail until you do, which is the new tool doing its job. Commit that too.
5. Push, open a PR, let CI go green, merge.

### Feature B: `feature/student-discount` (this PR is rejected, then revised)

Goal: students (age under 25 with a new `student` flag, or simplify to age under 18) pay 10% less.

**First attempt (deliberately naive):** put `if patient.age < 18: amount *= 0.9` directly inside
`BillingService.create_invoice`. Push and open a PR.

**Review:** ask a classmate or friend to review it. In the PR, they choose **Request changes** and write
something like: *"This bypasses the Strategy pattern. Add a `ChildDiscountFee` strategy instead."*
(GitHub does not let you approve or request changes on your own PR, so use a friend, a second GitHub
account, or leave a review comment yourself and say so in the report.)

**Revision:** on the same branch, write the test first (`ChildDiscountFee().compute(1000) == 900`),
add the strategy class, add one line to `select_strategy`, and delete the hard-coded `if`.
Push. The PR updates, the reviewer **Approves**, you merge.

### Feature C: `feature/auto-cancel-all` (this PR is rejected and closed)

Idea: an endpoint that cancels every booked appointment in one call, written with no tests.
Open a PR. The reviewer comments *"No tests and no OpenAPI entry; CI fails"* and you **close it without
merging** (use the "Close pull request" button). Screenshot the closed PR. That is your rejected PR.

## 3. The merge conflict (do this on purpose, it takes 10 minutes)

Two branches change the same line of `select_strategy` in `app/billing.py`.

```bash
git switch main && git pull
git switch -c feature/staff-discount
# edit select_strategy: add a line near the top, e.g. a comment "# staff rule goes here"
git commit -am "feat: start staff discount rule"

git switch main
git switch -c feature/vip-discount
# edit the SAME line differently, e.g. "# vip rule goes here"
git commit -am "feat: start VIP discount rule"

git switch main
git merge feature/staff-discount          # fast-forward, fine
git merge feature/vip-discount            # CONFLICT
```

Git marks the file with `<<<<<<<`, `=======`, `>>>>>>>`. Open it, keep what you really want from both
sides, delete the markers, then:

```bash
pytest                                     # make sure nothing broke
git add app/billing.py
git commit -m "merge: resolve conflict between staff and VIP discount branches"
```

Screenshot the conflict markers and the resolved commit. In the report write 3 to 4 sentences: which
file, why both branches touched it, how you decided what to keep, and how you checked (tests).
(If you would rather not leave half-finished rules in your code, resolve it and then replace the
comment lines with a real `ChildDiscount`-style strategy, or `git revert` afterwards.)

## 4. Screenshots to collect for the report

1. Branch list (`git branch -a`) showing the naming convention
2. `git log --oneline --graph --all`
3. Red test run and green test run for one feature
4. PR with "Changes requested" then "Approved"
5. Closed (rejected) PR
6. Merge-conflict markers and the resolved merge commit
7. Green GitHub Actions run
8. Swagger UI page at `/docs`
9. Coverage output

## 5. Honesty about AI use

The assignment allows AI help only if you can explain every part in the viva and declare it in the
report. The report and README already contain a declaration. Before the viva, read each file once and
be able to say what it does and why. The "Viva cheat sheet" in the report lists the likely questions.
