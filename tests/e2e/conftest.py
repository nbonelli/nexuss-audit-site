"""
Suite E2E exhaustive de nexussaudit.fr (Playwright + pytest, Chromium headless).

REGLE ABSOLUE DE NATHAN (25 decembre 2026) :
A chaque mise a jour du site, on rejoue les tests E2E. Si un test echoue,
interdiction de modifier le test automatiquement : diagnostiquer d'abord si le
probleme vient du code ou du test ; corriger le code si c'est un bug applicatif ;
si c'est le test, expliquer le probleme a Nathan et attendre sa validation avant
de modifier le test.

Les pages sont decouvertes automatiquement (tout fichier .html hors assets/,
tests/, scripts/), donc les nouvelles pages (guides, barometre, etc.) sont
testees sans modifier la suite.
"""
import functools
import http.server
import os
import socket
import socketserver
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SITE_ORIGIN = "https://nexussaudit.fr"
FORBIDDEN_PORTS = {4187, 4189}
EXCLUDED_DIRS = {"assets", "tests", "scripts", "node_modules"}


def discover_pages():
    """Retourne [(chemin_relatif, url_locale)] pour chaque page HTML publique."""
    pages = []
    for p in sorted(ROOT.rglob("*.html")):
        rel = p.relative_to(ROOT)
        if rel.parts[0] in EXCLUDED_DIRS or rel.parts[0].startswith("."):
            continue
        if rel.name == "index.html":
            parent = "/".join(rel.parts[:-1])
            url = "/" + (parent + "/" if parent else "")
        else:
            url = "/" + rel.as_posix()
        pages.append((rel.as_posix(), url))
    return pages


PAGES = discover_pages()
PAGE_IDS = [u for _, u in PAGES]


def public_url(local_url):
    return SITE_ORIGIN + local_url


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".txt": "text/plain; charset=utf-8",
        ".xml": "application/xml",
        ".svg": "image/svg+xml",
        ".ttf": "font/ttf",
        ".js": "text/javascript",
    }

    def log_message(self, *args):
        pass


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def _pick_port():
    env = os.environ.get("E2E_PORT")
    candidates = [int(env)] if env else list(range(8850, 8900))
    for port in candidates:
        if port in FORBIDDEN_PORTS:
            raise RuntimeError(f"Port {port} interdit pour les tests E2E")
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Aucun port libre entre 8850 et 8899")


@pytest.fixture(scope="session")
def base_url():
    port = _pick_port()
    handler = functools.partial(_QuietHandler, directory=str(ROOT))
    server = _Server(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _chrome_path():
    env = os.environ.get("E2E_CHROME")
    if env:
        return env
    for c in ("/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser"):
        if Path(c).exists():
            return c
    return None


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        kwargs = {"headless": True}
        chrome = _chrome_path()
        try:
            b = p.chromium.launch(**kwargs)
        except Exception:
            if not chrome:
                raise
            b = p.chromium.launch(executable_path=chrome, **kwargs)
        try:
            yield b
        finally:
            b.close()


class PageErrors:
    def __init__(self):
        self.console_errors = []
        self.page_errors = []
        self.bad_responses = []
        self.failed_requests = []
        self.mailto_requests = []

    def attach(self, page):
        page.on("console", lambda m: self.console_errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: self.page_errors.append(str(e)))
        page.on("response", lambda r: self.bad_responses.append((r.status, r.url)) if r.status >= 400 else None)

        def on_failed(req):
            if req.url.startswith("mailto:"):
                self.mailto_requests.append(req.url)
            elif req.failure == "net::ERR_ABORTED":
                # Requete annulee par la navigation suivante (ex. favicon), pas une ressource cassee.
                # Une vraie ressource absente est detectee par son statut HTTP >= 400.
                pass
            else:
                self.failed_requests.append((req.url, req.failure))

        page.on("requestfailed", on_failed)
        return self

    def assert_clean(self, where):
        problems = []
        if self.console_errors:
            problems.append(f"console.error : {self.console_errors}")
        if self.page_errors:
            problems.append(f"pageerror : {self.page_errors}")
        if self.bad_responses:
            problems.append(f"reponses >= 400 : {self.bad_responses}")
        if self.failed_requests:
            problems.append(f"requetes echouees : {self.failed_requests}")
        assert not problems, f"{where} : " + " | ".join(problems)


@pytest.fixture
def new_page(browser):
    contexts = []

    def factory(width=1280, height=900, **kwargs):
        ctx = browser.new_context(viewport={"width": width, "height": height}, locale="fr-FR", **kwargs)
        contexts.append(ctx)
        page = ctx.new_page()
        errors = PageErrors().attach(page)
        page.errors = errors
        return page

    try:
        yield factory
    finally:
        for c in contexts:
            c.close()


@pytest.fixture
def page(new_page):
    return new_page()
