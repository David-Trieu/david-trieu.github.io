"""Browser-Test: Die Website lädt ohne Fehler und alle Bereiche haben Inhalt."""
import functools, http.server, os, shutil, threading
import pytest
from playwright.sync_api import sync_playwright, expect

DOCS = os.path.join(os.path.dirname(__file__), "..")


@pytest.fixture(scope="session")
def url():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=DOCS)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture()
def page(url):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        fehler = []
        pg.on("pageerror", lambda e: fehler.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and fehler.append(m.text))
        pg.goto(url)
        pg.wait_for_load_state("networkidle")
        yield pg
        assert not fehler, f"JavaScript-Fehler: {fehler}"
        b.close()


def test_bereiche_gefuellt(page):
    assert page.locator("#jobs .job").count() >= 5
    assert page.locator("#projs .proj").count() >= 4
    assert page.locator("#skills dt").count() >= 5


def test_links_auf_dashboards(page):
    for ziel in ["formel-1-analyse", "wirtschaft-und-wahlen"]:
        expect(page.locator(f"#projs a[href*='{ziel}']").first).to_be_visible()


def test_navigation_springt(page):
    page.click("nav a[href='#projekte']")
    page.wait_for_timeout(800)
    assert page.evaluate("document.querySelector('#projekte').getBoundingClientRect().top") < 200
