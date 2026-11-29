# BrowserPilot commercial launch plan

**Launch decision:** Hybrid delivery (SaaS + BC Labs managed testing)  
**Market:** Africa-wide positioning, with Zimbabwe as the first operating base  
**Launch motion:** Private pilot with 2–3 design partners

## 1. Initial positioning

BrowserPilot by BC Labs helps software teams and businesses repeat important browser workflows, check whether the expected outcomes occurred, and retain video and step-level evidence.

The initial commercial promise is deliberately narrow:

> Turn an agreed business workflow into a repeatable browser test, run it against a staging application, and deliver a clear result with evidence.

Do not market BrowserPilot as a fully autonomous replacement for QA engineers. During the pilot, BC Labs configures the workflows, reviews generated plans, supervises execution and explains failures.

## 2. First customer segments

Prioritize customers with recurring browser-based workflows and someone accountable for software quality:

1. Odoo implementation partners and ERP consultants: regression checks after configuration changes, upgrades and client acceptance.
2. Web development agencies: repeatable smoke and regression checks for client Django, React and other web applications.
3. Businesses with internal ERP or operations software: sales, purchasing, inventory and approval workflow validation.

Start with a staging or test environment. Do not use production credentials or live business records in the first pilot.

## 3. Pilot offer

Recruit 2–3 design partners for a 30-day pilot. Each partner should nominate one application, one technical contact and 3–5 important workflows.

Pilot scope:
- One workspace and one project.
- One staging environment.
- 3–5 agreed workflows, each with explicit expected outcomes.
- Credential vault configured with test-only accounts.
- Browser video, screenshots, step outcomes and a weekly summary.
- Weekly review with the customer and a documented defect/false-positive log.

Pilot exit criteria:
- At least 80% of agreed runs complete without operator intervention after the workflow is stabilized.
- Every reported failure has a reproducible step or is clearly marked as inconclusive.
- No secrets appear in AI prompts, logs, screenshots or videos.
- Customer can understand the report without a developer explaining every step.
- At least one pilot customer agrees to a paid continuation or provides a specific reason they will not pay.

These are pilot targets, not current product claims.

## 4. Commercial packages (initial price hypotheses)

Prices below are USD planning assumptions. Validate by interviewing prospects and tracking delivery cost before publishing a public price list.

| Offer | Initial price | Scope |
|---|---:|---|
| Workflow assessment | $30–$50 once-off | Review one application and recommend initial test workflows |
| Setup and onboarding | $75–$150 once-off | Configure workspace/project/environment and initial workflows |
| Managed testing | $50–$150/month | Agreed recurring runs, evidence and monthly report |
| Starter SaaS | $19/month | One small team, limited projects and monthly execution allowance |
| Professional SaaS | $59/month | Multiple projects, reusable tests, AI planning and video evidence |
| Business SaaS | $149/month | Team collaboration, higher limits, environment management and advanced reports |
| Self-hosted | Quoted | Installation, configuration, upgrades and support |

Do not offer unlimited browser minutes, AI usage or artifact storage. Each plan must have explicit included limits and overage behavior.

### Pricing validation

For each pilot, record:
- Setup and workflow-authoring hours.
- Number and duration of browser runs.
- AI requests, tokens and actual provider cost.
- Video and screenshot storage growth.
- Support and investigation hours.
- Customer's stated value and acceptable monthly price.

Use these numbers to calculate contribution margin before finalizing SaaS limits.

## 5. Hybrid revenue model

Use two connected sales paths:

**Managed service:** BC Labs sells the outcome. We configure tests, maintain workflows and deliver evidence. This is the fastest path to first revenue while the product matures.

**SaaS:** Customers use BrowserPilot themselves with plan-based limits. Introduce this after onboarding, permissions, usage metering, billing and customer support are dependable.

**Self-hosted/enterprise:** Offer only after deployment hardening, backup/restore, upgrade procedure, audit controls and customer-side network isolation are documented and tested.

Keep consulting revenue separate from recurring product subscriptions in reporting.

## 6. Africa payments and billing strategy

Do not hard-code one payment provider into the MVP. Payment acceptance, recurring billing, settlement currencies and merchant eligibility differ by country and legal entity.

For the first pilot, use signed proposals and invoices with bank transfer or another payment method BC Labs can lawfully receive and reconcile. This avoids blocking pilot delivery on subscription automation.

Before SaaS checkout:
- Confirm merchant onboarding eligibility for the BC Labs legal entity and each target market.
- Test local and international cards, mobile money where available, settlement, refunds and chargebacks.
- Verify whether a method supports unattended recurring renewals; a one-time mobile-money payment is not automatically a subscription mandate.
- Implement provider webhooks idempotently and maintain BrowserPilot's own subscription/entitlement ledger.
- Provide invoice/manual renewal as a fallback where automatic recurring collection is unavailable.

Providers to evaluate—not assumed approvals—include Zimbabwe-focused options such as Yazi Pay and Paynow, and regional options such as Flutterwave. Verify country coverage, recurring methods, fees, settlement and merchant eligibility directly before selecting one.

## 7. Pilot acquisition process

Build a prospect list of 30 organizations:
- 10 Odoo implementers/ERP consultants.
- 10 software agencies.
- 10 businesses with internal web applications or ERP workflows.

Contact the technical lead, QA lead, operations manager or implementation director. Avoid mass generic outreach. Offer a 20-minute workflow discovery call and a demonstration using a safe sample application.

Discovery questions:
1. Which browser workflow breaks most often or takes the most time to verify?
2. How do you test it today?
3. What happens when it fails?
4. How often do releases, upgrades or configuration changes happen?
5. Can you provide a staging URL and test-only account for a controlled pilot?
6. Who approves a paid testing budget?

A prospect is pilot-qualified only if they have a repeatable workflow, a staging environment, an accountable contact and a plausible path to payment.

## 8. Customer onboarding and delivery

1. Agree scope, test data, authorized hosts and prohibited actions in writing.
2. Create a dedicated workspace and project.
3. Configure the staging environment and test-only credentials.
4. Inspect the application and draft each workflow.
5. Have the customer review expected outcomes and sensitive actions.
6. Run the workflow, inspect evidence and fix ambiguous selectors/assertions.
7. Establish a baseline and recurring test schedule (manual during MVP if scheduling is not implemented).
8. Deliver a weekly report: runs, pass/fail/blocked, confirmed defects, inconclusive results, evidence links and next actions.
9. Hold a monthly value review and agree renewal or exit.

## 9. Product gates before accepting paid external pilots

The current repository still needs verified CI, container builds and a real staging application test. Before external customer credentials are stored, complete:
- Backend and frontend CI green on the release candidate.
- Backend and frontend container image builds.
- Clean VPS deployment and restore test.
- End-to-end run on a controlled staging Django or Odoo instance.
- Secret masking verification in both screenshots and WebM recordings.
- Workspace isolation and authorization tests.
- Host-level outbound network restrictions for browser workers.
- Backup/restore and artifact retention policy.
- Clear support, incident and data deletion process.

Until these gates are met, use synthetic data and internal staging only.

## 10. Pilot scorecard

Review weekly:
- Qualified prospects contacted and discovery calls held.
- Pilots started and active workflows.
- Run success rate and inconclusive rate.
- Median time to author or repair a workflow.
- Confirmed defects found.
- Operator time per customer per week.
- AI, compute and storage cost per customer.
- Customer-reported time saved.
- Paid conversion and renewal intent.

A successful pilot is not just a high pass rate. It is a customer who trusts the evidence, gets measurable value and is willing to pay for the ongoing service.
