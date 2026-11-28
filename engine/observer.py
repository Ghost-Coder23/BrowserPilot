"""Live application observation for the BrowserPilot AI planner.

Only fixed, read-only DOM inspection code runs in the page. Model output is never
executed as JavaScript.
"""
import re
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from .security import TargetBlocked, validate_request_target


class ObservationError(RuntimeError):
    pass


EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
TOKEN_RE = re.compile(r"(?i)\b(?:bearer\s+)[A-Za-z0-9._~+/=-]{12,}")
LONG_SECRET_RE = re.compile(r"\b[A-Za-z0-9_-]{32,}\b")


def _redact(text):
    text = EMAIL_RE.sub("[redacted-email]", text or "")
    text = TOKEN_RE.sub("[redacted-token]", text)
    return LONG_SECRET_RE.sub("[redacted-value]", text)


def summarize_page(page):
    """Extract a small visible UI summary without reading field values."""
    title = page.title()
    current_url = page.url
    body_text = page.locator("body").inner_text(timeout=10000)
    controls = page.locator(
        "button, a, input, select, textarea, [role='button'], "
        "[role='link'], [role='menuitem'], [role='tab']"
    ).evaluate_all(r"""elements => elements.slice(0, 60).map((element, index) => {
        const style = window.getComputedStyle(element);
        const rect = element.getBoundingClientRect();
        const visible = style.display !== "none" && style.visibility !== "hidden" &&
            rect.width > 0 && rect.height > 0;
        if (!visible) return null;
        const tag = element.tagName.toLowerCase();
        const role = element.getAttribute("role") ||
            (tag === "a" ? "link" : tag === "button" ? "button" :
            tag === "textarea" ? "textbox" :
            tag === "select" ? "combobox" :
            tag === "input" ? (element.type === "checkbox" ? "checkbox" :
            element.type === "radio" ? "radio" : "textbox") : "control");
        const labels = element.labels ? Array.from(element.labels).map(label => label.innerText).join(" ") : "";
        const name = element.getAttribute("aria-label") || labels ||
            element.innerText || element.getAttribute("title") ||
            element.getAttribute("placeholder") || "";
        return {
            index,
            tag,
            role,
            name: String(name).replace(/\s+/g, " ").trim().slice(0, 160),
            placeholder: (element.getAttribute("placeholder") || "").slice(0, 120),
            input_type: tag === "input" ? (element.type || "text") : "",
            disabled: Boolean(element.disabled || element.getAttribute("aria-disabled") === "true")
        };
    }).filter(Boolean)""")

    parsed = urlsplit(current_url)
    safe_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    clean_controls = []
    for item in controls:
        if item.get("input_type") == "hidden":
            item["name"] = "[hidden field]"
            item["placeholder"] = ""
        item["name"] = _redact(item.get("name", ""))
        item["placeholder"] = _redact(item.get("placeholder", ""))
        clean_controls.append(item)
    return {
        "title": _redact(title)[:200],
        "url": safe_url,
        "text": _redact(body_text)[:6000],
        "controls": clean_controls,
        "control_count": len(clean_controls),
        "observation": "Read-only visible page inspection. Form values and credentials were not collected.",
    }


def authenticate_page(page, credentials, timeout_ms=8000):
    """Fill a visible login form with environment credentials without returning their values."""
    credentials = credentials or {}
    password_alias = next((key for key in credentials if key == "password" or key.endswith("_password")), None)
    username_alias = next((key for key in credentials if key in {"username", "login", "email"} or key.endswith(("_username", "_login", "_email"))), None)
    password_input = page.locator('input[type="password"]:visible').first
    aliases_used = []
    if not password_alias or not username_alias or not password_input.count():
        return aliases_used
    page_hint = (page.title() + " " + page.locator("body").inner_text(timeout=3000)[:2000]).lower()
    if not re.search(r"\b(log[\s-]?in|sign[\s-]?in|login)\b", page_hint):
        return aliases_used
    username_input = page.locator(
        'input[type="email"]:visible, input[autocomplete="username"]:visible, '
        'input[name*="login" i]:visible, input[name*="user" i]:visible, '
        'input[type="text"]:visible'
    ).first
    if not username_input.count():
        return aliases_used
    username_input.fill(credentials[username_alias], timeout=timeout_ms)
    aliases_used.append(username_alias)
    password_input.fill(credentials[password_alias], timeout=timeout_ms)
    aliases_used.append(password_alias)
    form = password_input.locator("xpath=ancestor::form[1]")
    submit = form.locator('button[type="submit"], input[type="submit"]') if form.count() else page.locator('button[type="submit"], input[type="submit"]')
    if submit.count():
        submit.first.click(timeout=timeout_ms)
    else:
        password_input.press("Enter", timeout=timeout_ms)
    try:
        page.wait_for_load_state("domcontentloaded", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(1200)
    return aliases_used


def observe_page(start_url, allowed_hosts, timeout_ms=25000, credentials=None):
    """Open a project URL, optionally authenticate with server-side credentials, and inspect the visible UI."""
    allowed_hosts = {host.lower().rstrip(".") for host in allowed_hosts if host}
    browser = None
    context = None
    try:
        validate_request_target(start_url, allowed_hosts)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 900})
            page = context.new_page()

            def guard_request(route):
                try:
                    validate_request_target(route.request.url, allowed_hosts)
                    route.continue_()
                except TargetBlocked:
                    route.abort("blockedbyclient")

            page.route("**/*", guard_request)
            page.goto(start_url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.locator("body").wait_for(state="visible", timeout=timeout_ms)
            login_summary = summarize_page(page)
            aliases_used = authenticate_page(page, credentials)
            authentication_attempted = bool(aliases_used)
            result = summarize_page(page)
            if authentication_attempted:
                result["login_page"] = login_summary
                result["authentication_attempted"] = True
                result["credential_aliases_used"] = aliases_used
            context.close()
            context = None
            browser.close()
            browser = None
            return result
    except Exception as exc:
        if credentials:
            raise ObservationError("Authenticated browser observation failed; details redacted.") from None
        raise ObservationError(str(exc)[:600]) from exc
    finally:
        if context:
            try:
                context.close()
            except Exception:
                pass
        if browser:
            try:
                browser.close()
            except Exception:
                pass
