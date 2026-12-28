"""Optional Playwright import so pure-Python tests can run without the browser extra."""

from __future__ import annotations

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover - exercised on machines without Playwright
    sync_playwright = None
    HAS_PLAYWRIGHT = False
else:
    HAS_PLAYWRIGHT = True
