import re
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from .security import TargetBlocked, validate_request_target


class StepExecutionError(RuntimeError):
    pass


def _locator(page, definition):
    strategy = definition["strategy"]
    value = definition["value"]
    if strategy == "role":
        locator = page.get_by_role(value, name=definition["name"])
    elif strategy == "label":
        locator = page.get_by_label(value)
    elif strategy == "placeholder":
        locator = page.get_by_placeholder(value)
    elif strategy == "test_id":
        locator = page.get_by_test_id(value)
    elif strategy == "css":
        locator = page.locator(value)
    elif strategy == "text":
        locator = page.get_by_text(value)
    else:
        raise StepExecutionError(f"Unsupported locator strategy: {strategy}")
    count = locator.count()
    if count > 1:
        raise StepExecutionError(
            f"Locator matched {count} elements; exactly one match is required. "
            "Use a more specific accessible locator."
        )
    return locator


def _safe_filename(value, fallback):
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", value or fallback).strip("-")
    return (stem or fallback)[:70] + ".png"


def _execute_step(page, step, artifacts_dir, allowed_hosts):
    action = step["action"]
    timeout = step.get("timeout_ms", 30000)
    locator = None
    if action in {"click", "fill", "select", "check", "uncheck", "hover", "press",
                  "assert_visible", "assert_text", "assert_value"}:
        locator = _locator(page, step["locator"])
    if action == "navigate":
        validate_request_target(step["url"], allowed_hosts)
        page.goto(step["url"], wait_until=step.get("wait_until", "domcontentloaded"), timeout=timeout)
    elif action == "click":
        locator.click(button=step.get("button", "left"), click_count=step.get("click_count", 1), timeout=timeout)
    elif action == "fill":
        locator.fill(step["value"], timeout=timeout)
    elif action == "select":
        locator.select_option(step["value"], timeout=timeout)
    elif action == "check":
        locator.check(timeout=timeout)
    elif action == "uncheck":
        locator.uncheck(timeout=timeout)
    elif action == "hover":
        locator.hover(timeout=timeout)
    elif action == "press":
        locator.press(step["key"], timeout=timeout)
    elif action == "scroll":
        amount = step.get("amount", 600)
        x, y = step.get("x", 0), step.get("y", 0)
        delta_x = -amount if step.get("direction") == "left" else amount if step.get("direction") == "right" else 0
        delta_y = -amount if step.get("direction") == "up" else amount if step.get("direction", "down") == "down" else 0
        page.mouse.move(x, y)
        page.mouse.wheel(delta_x, delta_y)
    elif action == "wait":
        condition = step["condition"]
        if condition in {"visible", "hidden"}:
            target = _locator(page, step["locator"])
            target.wait_for(state=condition, timeout=timeout)
        elif condition == "url":
            page.wait_for_url(step.get("expected", "**/*"), timeout=timeout)
        elif condition == "load_state":
            page.wait_for_load_state(step.get("state", "load"), timeout=timeout)
        elif condition == "timeout":
            page.wait_for_timeout(timeout)
    elif action == "assert_visible":
        expect(locator).to_be_visible(timeout=timeout)
    elif action == "assert_text":
        expected = step["expected"]
        if step.get("exact", False):
            expect(locator).to_have_text(expected, timeout=timeout)
        else:
            expect(locator).to_contain_text(expected, timeout=timeout)
    elif action == "assert_url":
        if step["expected"] not in page.url:
            raise StepExecutionError(f"URL assertion failed. Expected {step['expected']!r}; received {page.url!r}.")
    elif action == "assert_value":
        expect(locator).to_have_value(step["expected"], timeout=timeout)
    elif action == "screenshot":
        filename = _safe_filename(step.get("name"), step["id"])
        page.screenshot(path=str(artifacts_dir / filename), full_page=True)
        return {"artifact": filename}
    else:
        raise StepExecutionError(f"Unsupported action: {action}")
    return {}


def execute_test(spec, allowed_hosts, artifacts_dir, start_url=None, headless=True):
    """Run one immutable test spec in a fresh isolated Chromium context."""
    artifacts_dir = Path(artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    steps = []
    security_errors = []
    started = time.monotonic()
    status = "passed"
    browser = None
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=headless)
            context = browser.new_context(
                viewport={"width": 1440, "height": 900},
                record_video_dir=str(artifacts_dir),
                record_video_size={"width": 1440, "height": 900},
            )
            page = context.new_page()
            video = page.video

            def guard_request(route):
                try:
                    validate_request_target(route.request.url, allowed_hosts)
                    route.continue_()
                except TargetBlocked as exc:
                    security_errors.append(str(exc))
                    route.abort("blockedbyclient")

            page.route("**/*", guard_request)
            if start_url:
                validate_request_target(start_url, allowed_hosts)
                page.goto(start_url, wait_until="domcontentloaded", timeout=30000)

            for index, step in enumerate(spec["steps"], start=1):
                step_started = time.monotonic()
                entry = {"step_id": step["id"], "action": step["action"], "status": "passed"}
                try:
                    details = _execute_step(page, step, artifacts_dir, allowed_hosts)
                    entry.update(details)
                    if security_errors:
                        raise StepExecutionError(security_errors[-1])
                except (Exception,) as exc:
                    entry["status"] = "failed"
                    entry["error"] = str(exc)[:1000]
                    status = "failed"
                entry["duration_ms"] = round((time.monotonic() - step_started) * 1000)
                entry["url"] = page.url if page.url else ""
                steps.append(entry)
                if entry["status"] == "failed":
                    try:
                        filename = f"failure-step-{index}.png"
                        page.screenshot(path=str(artifacts_dir / filename), full_page=True, timeout=5000)
                        entry["failure_screenshot"] = filename
                    except Exception:
                        pass
                    break
            context.close()
            if video:
                video_path = Path(video.path())
                if video_path.is_file():
                    final_video = artifacts_dir / "execution.webm"
                    if video_path != final_video:
                        video_path.replace(final_video)
            browser.close()
    except Exception as exc:
        status = "failed"
        if not steps or steps[-1]["status"] == "passed":
            steps.append({
                "step_id": "browser-launch",
                "action": "launch",
                "status": "failed",
                "error": str(exc)[:1000],
                "duration_ms": 0,
                "url": "",
            })
    finally:
        if browser:
            try:
                browser.close()
            except Exception:
                pass
    return {
        "status": status,
        "steps": steps,
        "security_warnings": list(dict.fromkeys(security_errors)),
        "duration_ms": round((time.monotonic() - started) * 1000),
        "artifact_names": sorted(path.name for path in artifacts_dir.iterdir() if path.is_file() and path.suffix.lower() in {".png", ".webm"}),
    }
