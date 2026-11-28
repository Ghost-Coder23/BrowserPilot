"""Trusted Playwright instrumentation for turning browser interactions into draft steps.

The recorder captures semantic actions only. It never evaluates user-supplied JavaScript,
and it deliberately replaces typed values with review placeholders so credentials and
personal data are not copied into test definitions.
"""
from .security import TargetBlocked, validate_request_target

CAPTURE_SCRIPT = r"""
(() => {
  if (window.__browserpilotRecorderInstalled) return;
  window.__browserpilotRecorderInstalled = true;
  window.__browserpilotEvents = [];
  window.__browserpilotDocumentId = String(Date.now()) + '-' + String(Math.random());
  const push = (event) => {
    if (window.__browserpilotEvents.length < 500) window.__browserpilotEvents.push({ ...event, at: Date.now(), url: location.href });
  };
  const clean = (value) => (value || '').replace(/\s+/g, ' ').trim().slice(0, 160);
  const locatorFor = (el) => {
    if (!el || el === document.body || el === document.documentElement) return null;
    const testId = el.getAttribute('data-testid') || el.getAttribute('data-test');
    if (testId) return { strategy: 'test_id', value: testId };
    const aria = clean(el.getAttribute('aria-label'));
    const role = clean(el.getAttribute('role')) || ({
      BUTTON: 'button', A: 'link', INPUT: el.type === 'checkbox' ? 'checkbox' : el.type === 'radio' ? 'radio' : 'textbox',
      TEXTAREA: 'textbox', SELECT: 'combobox'
    }[el.tagName] || '');
    const label = el.labels && el.labels.length ? clean(el.labels[0].innerText || el.labels[0].textContent) : '';
    const name = aria || label || clean(el.innerText || el.textContent);
    if (role && name) return { strategy: 'role', value: role, name };
    if (label) return { strategy: 'label', value: label };
    const placeholder = clean(el.getAttribute('placeholder'));
    if (placeholder) return { strategy: 'placeholder', value: placeholder };
    if (el.id && /^[A-Za-z][\w:.-]{0,80}$/.test(el.id)) return { strategy: 'css', value: '#' + CSS.escape(el.id) };
    return null;
  };
  const sensitive = (el) => {
    const type = (el.getAttribute('type') || '').toLowerCase();
    const autocomplete = (el.getAttribute('autocomplete') || '').toLowerCase();
    const marker = ((el.name || '') + ' ' + (el.id || '') + ' ' + (el.getAttribute('aria-label') || '')).toLowerCase();
    return ['password', 'email', 'tel', 'number', 'hidden'].includes(type) ||
      /password|secret|token|email|phone|card|cvv|otp|address/.test(autocomplete + ' ' + marker);
  };
  document.addEventListener('click', (event) => {
    const el = event.target && event.target.closest('button,a,[role="button"],input[type="submit"],input[type="button"]');
    const locator = locatorFor(el);
    if (locator) push({ action: 'click', locator });
  }, true);
  document.addEventListener('change', (event) => {
    const el = event.target;
    const locator = locatorFor(el);
    if (!locator) return;
    if (el.tagName === 'SELECT') push({ action: 'select', locator, value: '{{REPLACE_ME}}' });
    else if (el.type === 'checkbox' || el.type === 'radio') push({ action: el.checked ? 'check' : 'uncheck', locator });
    else if (['INPUT', 'TEXTAREA'].includes(el.tagName)) {
      push({ action: 'fill', locator, value: sensitive(el) ? '{{REDACTED}}' : '{{REPLACE_ME}}' });
    }
  }, true);
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter') return;
    const locator = locatorFor(event.target);
    if (locator) push({ action: 'press', locator, key: 'Enter' });
  }, true);
  let lastScroll = 0;
  window.addEventListener('scroll', () => {
    const now = Date.now();
    if (now - lastScroll < 500) return;
    lastScroll = now;
    push({ action: 'scroll', direction: 'down', amount: 600, x: 0, y: 0 });
  }, { passive: true });
  if (location.protocol === 'http:' || location.protocol === 'https:') push({ action: 'navigate', url: location.href });
})();
"""


class BrowserRecorder:
    """Attach to a Playwright Page and drain recorded actions incrementally."""

    def __init__(self, page, allowed_hosts, max_events=250):
        self.page = page
        self.allowed_hosts = {host.lower().rstrip(".") for host in allowed_hosts}
        self.max_events = min(max(int(max_events), 1), 250)
        self._seen = 0
        self._document_id = None
        self._emitted = 0
        self._security_errors = []
        page.route("**/*", self._guard_request)
        page.add_init_script(CAPTURE_SCRIPT)
        page.evaluate(CAPTURE_SCRIPT)

    def _guard_request(self, route):
        try:
            validate_request_target(route.request.url, self.allowed_hosts)
            route.continue_()
        except TargetBlocked as exc:
            self._security_errors.append(str(exc))
            route.abort("blockedbyclient")

    def drain(self):
        snapshot = self.page.evaluate("() => ({documentId: window.__browserpilotDocumentId || null, events: (window.__browserpilotEvents || []).slice(0, 500)})")
        events = snapshot['events']
        if snapshot['documentId'] != self._document_id:
            self._document_id = snapshot['documentId']
            self._seen = 0
        new_events = events[self._seen:]
        if self._security_errors:
            raise TargetBlocked(self._security_errors[-1])
        self._seen = len(events)
        steps = []
        for event in new_events:
            if self._emitted >= self.max_events:
                break
            step = self._to_step(event)
            if step:
                self._emitted += 1
                step['id'] = f'recorded-{self._emitted:03d}'
                steps.append(step)
        return steps

    def _to_step(self, event):
        action = event.get("action")
        step_id = f"recorded-{self._seen:03d}-{len(event.get('url', '')):02d}"
        if action == "navigate":
            url = event.get("url", "")
            validate_request_target(url, self.allowed_hosts)
            return {"id": step_id, "action": "navigate", "url": url, "wait_until": "domcontentloaded"}
        if action not in {"click", "fill", "select", "check", "uncheck", "press", "scroll"}:
            return None
        if action == "scroll":
            return {"id": step_id, "action": "scroll", "direction": event.get("direction", "down"), "amount": 600, "x": 0, "y": 0}
        locator = event.get("locator")
        if not isinstance(locator, dict) or locator.get("strategy") not in {"role", "label", "placeholder", "test_id", "css"}:
            return None
        if not locator.get("value") or (locator.get("strategy") == "role" and not locator.get("name")):
            return None
        step = {"id": step_id, "action": action, "locator": locator}
        if action in {"fill", "select"}:
            step["value"] = event.get("value", "{{REPLACE_ME}}")
        if action == "press":
            step["key"] = event.get("key", "Enter")
        return step
