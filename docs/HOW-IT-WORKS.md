# How it all works

This page explains the automation in this repo from zero. No prior DevOps knowledge needed.

---

## 1. What is GitHub Actions?

GitHub gives every repository free computers (called **runners**) that can run commands for you. You describe *when* and *what* in a YAML file inside `.github/workflows/`. GitHub reads every file in that folder automatically.

```
.github/workflows/ci.yml        → "when code is pushed, run the tests"
.github/workflows/uptime.yml    → "every hour, check the websites and publish a page"
```

Three words to know:

| Word | Meaning | In this repo |
|---|---|---|
| **Workflow** | One YAML file = one automation | `ci.yml`, `uptime.yml`, `link-check.yml` |
| **Job** | A group of steps that runs on one machine | `test`, `build`, `deploy` |
| **Step** | One command, or one reusable *action* | `pip install …`, `actions/checkout@v4` |

---

## 2. `on:` decides WHEN

```yaml
on:
  push:                 # someone pushed commits
  pull_request:         # someone opened/updated a PR
  workflow_dispatch:    # adds a "Run workflow" button in the Actions tab
  schedule:
    - cron: "7 * * * *" # a timer (see below)
```

### Reading a cron expression

```
 ┌──── minute (0-59)
 │ ┌── hour (0-23)          all times are UTC (India = UTC + 5:30)
 │ │ ┌ day of month
 │ │ │ ┌ month
 │ │ │ │ ┌ day of week (0 = Sunday, 1 = Monday…)
 7 * * * *     → minute 7 of every hour
30 3 * * 1     → 03:30 UTC every Monday = 09:00 IST
```

> Why minute 7 and not 0? Thousands of repos schedule at :00, so GitHub is busiest then and runs start late. An odd minute starts on time.

---

## 3. `runs-on` and `steps` decide WHAT

```yaml
jobs:
  test:
    runs-on: ubuntu-latest           # a fresh Linux VM every single time
    steps:
      - uses: actions/checkout@v4    # 1. the VM is empty → download our code
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"     # 2. install Python
          cache: pip                 #    keep pip downloads between runs (faster)
      - run: pip install -r requirements-dev.txt   # 3. a normal shell command
      - run: pytest -v               # 4. if this fails, the job fails → red ✗
```

**Important:** every run starts on a *brand-new* machine. Nothing from the last run is there. Keep that in mind; section 6 shows the trick this causes.

---

## 4. Matrix: test on 4 Python versions at once

```yaml
strategy:
  matrix:
    python-version: ["3.10", "3.11", "3.12", "3.13"]
```

GitHub copies the job 4 times and runs them **in parallel**, each with a different value in `${{ matrix.python-version }}`. If your code uses a feature that only exists in 3.12, the 3.10 job catches it.

---

## 5. Permissions: the token is read-only by default

Each run gets a temporary key called `GITHUB_TOKEN`. To publish a website, we have to ask for more:

```yaml
permissions:
  contents: read     # read the code
  pages: write       # upload a site
  id-token: write    # prove the upload came from THIS repo (OIDC)
```

Ask for the minimum you need. If a third-party action is ever compromised, it can only do what your token allows.

---

## 6. Hosting on GitHub Pages (and keeping history without a database)

`uptime.yml` has **two jobs**:

```
build ──(needs)──► deploy
  │                  │
  ├ run the script   └ actions/deploy-pages → live at
  └ upload public/     techyzncode.github.io/python-scripts/
```

`needs: build` means *deploy* only starts if *build* succeeded.

**The history problem:** the page shows the last 48 checks, but every run starts on an empty machine, so where does the old data come from?

**The trick:** the live website already serves last hour's `status.json`. So the script simply downloads it first:

```bash
python scripts/uptime_monitor.py --previous-url https://techyzncode.github.io/python-scripts/status.json
```

It appends the new check, keeps the last 48, and publishes again. The website becomes its own database. No server, no commits every hour, no cost.

---

## 7. Exit codes: how a script makes a run fail

```python
sys.exit(1 if broken else 0)
```

Every program ends with a number. `0` = success, anything else = failure. GitHub Actions watches that number: non-zero turns the step red, stops the job, and emails you. That's how `link_checker.py` becomes an alarm with one line of code.

---

## 8. Security tip: never paste user input into `run:`

```yaml
# ❌ dangerous: someone could type  "; rm -rf / #  as the URL
run: python scripts/link_checker.py "${{ inputs.url }}"

# ✅ safe: pass it as an environment variable
env:
  TARGET_URL: ${{ inputs.url }}
run: python scripts/link_checker.py "$TARGET_URL"
```

`${{ }}` is pasted into the script *before* the shell runs it. Environment variables are treated as plain data.

---

## 9. Try it yourself

1. Fork this repo.
2. *Settings → Pages → Build and deployment → Source:* **GitHub Actions**.
3. Edit `sites.json` with your own websites and commit.
4. *Actions → Uptime status page → Run workflow.*
5. Open `https://<your-username>.github.io/python-scripts/` 🎉
