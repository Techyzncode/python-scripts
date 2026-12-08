<div align="center">

# Python Scripts by Techyzncode

**Small, real-world Python scripts you'll actually use, with every line explained.**

[![CI](https://github.com/Techyzncode/python-scripts/actions/workflows/ci.yml/badge.svg)](https://github.com/Techyzncode/python-scripts/actions/workflows/ci.yml)
[![Uptime](https://github.com/Techyzncode/python-scripts/actions/workflows/uptime.yml/badge.svg)](https://techyzncode.github.io/python-scripts/)
![Python](https://img.shields.io/badge/python-3.10%2B-111111?logo=python&logoColor=white)

[**Live status page →**](https://techyzncode.github.io/python-scripts/) &nbsp;·&nbsp; [How it all works](docs/HOW-IT-WORKS.md) &nbsp;·&nbsp; [techyzncode.com](https://techyzncode.com)

</div>

---

## What's inside

| Script | What it solves | Try it |
|---|---|---|
| [`uptime_monitor.py`](scripts/uptime_monitor.py) | Is my site down? Checks it every hour and publishes a **free status page** | `python scripts/uptime_monitor.py` |
| [`insta_resizer.py`](scripts/insta_resizer.py) | Fits any photo into Instagram post / portrait / story **with no cropping**, using a blurred fill | `python scripts/insta_resizer.py photo.jpg` |
| [`qr_maker.py`](scripts/qr_maker.py) | **Branded QR codes** with rounded dots in your colours | `python scripts/qr_maker.py https://techyzncode.com` |
| [`folder_organizer.py`](scripts/folder_organizer.py) | Cleans a messy Downloads folder into Images / Videos / Docs… (**preview first**) | `python scripts/folder_organizer.py ~/Downloads` |
| [`link_checker.py`](scripts/link_checker.py) | Finds **broken links** on your website, every week, automatically | `python scripts/link_checker.py https://techyzncode.com` |

Each file starts with a plain-English header (what it does, how to run it), and there's a comment on nearly every line explaining *why*, not just *what*.

## Run it on your machine (2 minutes)

```bash
git clone https://github.com/Techyzncode/python-scripts.git
cd python-scripts

python -m venv .venv                 # a private box for this project's packages
source .venv/bin/activate            # Windows: .venv\Scripts\activate

pip install -r requirements-dev.txt  # requests, Pillow, qrcode + pytest, ruff
pytest -v                            # 12 tests, all should pass ✔
```

## What GitHub Actions does here

```
 you push code ──► CI workflow ──► 4 machines (Python 3.10–3.13) ──► lint + tests ──► ✔ / ✗
 every hour ────► Uptime workflow ──► check sites ──► build page ──► GitHub Pages (free hosting)
 every Monday ──► Link-check workflow ──► broken link? ──► run turns red ──► you get an email
```

| Workflow | Trigger | Does |
|---|---|---|
| [`ci.yml`](.github/workflows/ci.yml) | every push / PR | Ruff lint + pytest on 4 Python versions at once (a *matrix*) |
| [`uptime.yml`](.github/workflows/uptime.yml) | hourly cron | Runs the monitor, deploys `public/` to **GitHub Pages** |
| [`link-check.yml`](.github/workflows/link-check.yml) | weekly cron + manual | Fails loudly if techyzncode.com has a broken link |

Every workflow file is commented line by line. The full walkthrough, with the *why* behind cron, matrix, cache, permissions and Pages, is in **[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)**.

## Make it yours

- **Monitor your own sites:** edit [`sites.json`](sites.json) and push. The page updates within the hour.
- **Fork it:** click *Fork* → *Settings → Pages → Source: GitHub Actions* → *Actions → Uptime status page → Run workflow*. Your status page goes live at `https://<you>.github.io/python-scripts/`.

## Project layout

```
python-scripts/
├── scripts/              ← the 5 scripts (each one runs on its own)
├── tests/                ← pytest tests, no internet needed
├── sites.json            ← which websites the uptime monitor checks
├── .github/workflows/    ← automation: CI, hourly uptime, weekly links
├── docs/HOW-IT-WORKS.md  ← line-by-line explanation of the automation
├── requirements.txt      ← packages the scripts need
├── requirements-dev.txt  ← + tools for testing
└── pyproject.toml        ← settings for ruff and pytest
```

---

<div align="center">

Built by **[Techyzncode](https://techyzncode.com)**: full-stack, AI & system design, taught simply.<br/>
Learned something? ⭐ the repo, and follow along on Instagram.

</div>
