"""
Tests: small programs that check our code still does what we expect.
Run them with:  pytest -v
GitHub Actions runs them on every push (see .github/workflows/ci.yml).
Tests here never touch the internet, so they are fast and never flaky.
"""
from pathlib import Path

import pytest
from PIL import Image

import folder_organizer
import insta_resizer
import link_checker
import qr_maker
import uptime_monitor

# ---------- uptime_monitor ----------

def test_merge_history_keeps_only_the_latest_checks():
    url = "https://example.com"
    # Pretend we already have 48 old checks (the limit).
    old = {"sites": {url: [{"up": True, "at": str(i)} for i in range(48)]}}
    new = {url: {"up": False, "status": 500, "ms": 120, "error": None}}

    merged = uptime_monitor.merge_history(old, new, "now")

    history = merged["sites"][url]
    assert len(history) == uptime_monitor.HISTORY_LIMIT  # still 48, oldest dropped
    assert history[-1]["at"] == "now"                     # newest is last
    assert history[0]["at"] == "1"                        # "0" fell off the front


def test_uptime_percent():
    history = [{"up": True}, {"up": True}, {"up": False}, {"up": True}]
    assert uptime_monitor.uptime_percent(history) == 75.0
    assert uptime_monitor.uptime_percent([]) == 0.0


def test_render_html_shows_site_name_and_state():
    data = {"updated": "2026-12-08 10:00",
            "sites": {"https://a.com": [{"up": True, "status": 200, "ms": 90, "error": None, "at": "x"}]}}
    page = uptime_monitor.render_html(data, {"https://a.com": "Site A"})
    assert "Site A" in page and "All systems operational" in page


def test_check_site_reports_errors_instead_of_crashing():
    class BrokenSession:                     # a fake session that always fails
        def get(self, *args, **kwargs):
            raise uptime_monitor.requests.ConnectionError()

    result = uptime_monitor.check_site("https://down.example", BrokenSession())
    assert result == {"up": False, "status": None, "ms": None, "error": "ConnectionError"}


# ---------- insta_resizer ----------

@pytest.mark.parametrize("size", insta_resizer.SIZES.values())
def test_fit_with_blur_returns_exact_instagram_size(size):
    wide = Image.new("RGB", (1600, 400), "red")   # a very wide image
    assert insta_resizer.fit_with_blur(wide, size).size == size


# ---------- qr_maker ----------

def test_hex_to_rgb():
    assert qr_maker.hex_to_rgb("#e8692e") == (232, 105, 46)
    with pytest.raises(ValueError):
        qr_maker.hex_to_rgb("#fff")


def test_make_qr_is_square():
    img = qr_maker.make_qr("https://techyzncode.com")
    assert img.width == img.height


# ---------- folder_organizer ----------

def test_plan_moves_sorts_by_type_without_moving(tmp_path: Path):
    # tmp_path is a temporary folder pytest creates (and deletes) for us.
    for name in ["a.jpg", "b.pdf", "c.py", "d.xyz", ".hidden"]:
        (tmp_path / name).write_text("x")

    moves = {src.name: dest.parent.name for src, dest in folder_organizer.plan_moves(tmp_path)}

    assert moves == {"a.jpg": "Images", "b.pdf": "Documents", "c.py": "Code", "d.xyz": "Other"}
    assert (tmp_path / "a.jpg").exists()     # preview mode moved nothing


def test_unique_destination_adds_a_number(tmp_path: Path):
    (tmp_path / "photo.jpg").write_text("x")
    assert folder_organizer.unique_destination(tmp_path / "photo.jpg").name == "photo (1).jpg"


# ---------- link_checker ----------

def test_extract_links_makes_urls_absolute_and_skips_junk():
    html = """
      <a href="/about">About</a>
      <a href="https://github.com/Techyzncode">GitHub</a>
      <a href="/about#team">Same page again</a>
      <a href="mailto:hi@x.com">Mail</a>
      <a href="#top">Top</a>
    """
    links = link_checker.extract_links(html, "https://techyzncode.com/")
    assert links == ["https://techyzncode.com/about", "https://github.com/Techyzncode"]
