# BrowserPilot private pilot playbook

## Pilot format

- Duration: 30 days.
- Cohort: 2–3 organizations.
- Workflows per organization: 3–5.
- Environment: customer-approved staging/test system only.
- Data: synthetic or specifically approved test data.
- Delivery owner: BC Labs.
- Product owner: BrowserPilot workspace owner.

## Pilot boundaries

The pilot is supervised. A BC Labs operator reviews each generated plan before the first run and checks the evidence after execution. Trusted execution does not mean unrestricted execution.

Do not automate real payments, external emails/messages, irreversible deletion, production changes or any action outside the written scope. High-impact actions remain blocked unless the product's authorization system explicitly supports them and the customer has approved them.

## Weekly cadence

**Week 0 — Qualification and setup**
- Confirm business problem, owner, staging URL and test account.
- Agree target hosts, allowed workflows, prohibited actions and retention.
- Configure workspace, project, environment and credentials.
- Select 3–5 workflows and define pass criteria.

**Week 1 — Baseline**
- Observe the application.
- Draft and review each workflow.
- Run initial tests with an operator present.
- Record baseline duration, failure points and selector repairs.

**Week 2 — Stabilization**
- Fix test definitions and ambiguous assertions.
- Repeat runs against known test data.
- Separate application defects from test instability and environment failures.

**Week 3 — Value measurement**
- Run the stable workflows after agreed application changes.
- Track defects found, time saved and operator intervention.
- Ask users to review video and step-level evidence.

**Week 4 — Conversion**
- Present a results report and cost-to-serve summary.
- Offer managed testing, SaaS or a scoped extension.
- Record objections and missing product capabilities.
- Obtain permission before using any customer name, logo, screenshot or result publicly.

## Customer-facing weekly report

Include:
- Reporting period and environment.
- Workflows attempted.
- Passed, failed, blocked and inconclusive runs.
- Confirmed defects with evidence.
- Test-definition or environment issues.
- Video and screenshot references.
- Recommended owner and next action.
- Time spent and agreed next week's scope.

Never label every failed browser step as a confirmed software defect. Use:
- **Confirmed defect:** reproducible application behavior violates an agreed expected result.
- **Test issue:** locator, test data or assertion needs repair.
- **Environment issue:** application, network or account unavailable.
- **Inconclusive:** insufficient evidence to classify.

## Pilot completion decision

Continue to paid service if the customer:
- trusts the evidence,
- has recurring workflows worth testing,
- can provide a stable staging environment,
- identifies measurable value,
- and agrees to a paid scope.

If not, document the reason and close access safely: revoke test credentials, remove customer data according to the agreed retention period and preserve only anonymized product metrics with permission.
