# Operational feature integration

## December 2026 update

Applied selected application changes from [Baangs 86388298 through dbc1f928](https://github.com/baangs6/baangs/compare/86388298...dbc1f928) to FieldNexa. The earlier import notes below describe the previous release.

- Jobs now support small-job filters, technician reports, site materials, visit notes, customer calls, labour costing and profitability. Billing supports dated payments and invoice history.
- Inventory adds stock receipts, supplier PDF extraction, reconciliation, quarantine, valuation and warranty service. Customers can have multiple branches.
- The employer login and complaint pages use FieldNexa branding. For multiple active companies, use a link such as `/#/complaint?company_code=acme`. Tracking requires the ticket ID and matching phone number.
- Same-host HTTPS web login uses an HttpOnly cookie and CSRF header. Other hosts and native clients retain bearer authentication. Logout increments the account token version, invalidating other sessions. New passwords use Argon2id. Existing bcrypt hashes remain valid.
- Install the updated backend requirements before restarting the API. Set `GOOGLE_MAPS_ROUTES_API_KEY` on the server to enable routed travel. Photo uploads require configured Cloudinary storage. Transactional writes require a MongoDB replica set or sharded cluster.
- The database readiness endpoints `/ready` and `/health` expect a working MongoDB connection. Use `/live` for process liveness.
- Backend tests now isolate the mock database for every test. Run the mobile regression suite with `node --test tests/*.cjs` in the mobile directory.

## Previous import

Reference: https://github.com/baangs6/baangs, commit `8638829843d64e9c50e89e64d0b853cb7dd424b0`.

## Features brought into FieldNexa

| Area | Added or updated |
| --- | --- |
| Quotations | Estimates, tax and discounts, customer history, revisions, follow-ups, conversion to customer/job, PDF download and expiring share links |
| AMC | Customer/site contracts, coverage indicators, visit allowance, renewal dates and billing benefits |
| Customers | Internal nicknames, notification preference, product serial numbers and warranty history |
| Jobs | Richer filters, dispatch views, multiple technicians, material/pricing editor, work timeline, invoice download/sharing and customer feedback |
| Inventory | Redesigned catalogue, CSV import, stock/sales summaries and recent purchase/selling price history |
| Staff | Learning notes, doubts, manager replies, team SOPs, site-visit escalation, staff/login editing and user session revocation |
| Attendance | Separate attendance, daily allowance, leave history and payroll views |
| Notifications | Search, filters, read/unread actions, selected clearing, preferences and mobile alerts |
| Reports and tasks | Updated dashboards, financial/performance reports, task views and date-range controls |
| Mobile | Updated job, finance, learning, notification and admin screens; theme preferences and secure native storage |

## FieldNexa adaptations

- Kept Super Admin, company registration/settings, impersonation, subscription checks and technician limits.
- Kept the existing red, white and neutral palette, logo, app identity and API connection configuration.
- Added company isolation for quotations, AMC contracts and user audit records, including replacement writes and aggregation queries.
- Encrypted staff/customer fields remain encrypted at rest. The shared company data adapter decrypts reads and maintains lookup hashes for the imported workflows.
- Invoice and quotation PDFs use the owning company's details and FieldNexa colours. Reference-business bank information, signatures, stamps and contact details were not imported.
- Existing HashRouter links and company-aware public complaint registration remain available. Customer feedback links work with hash routing.
- Regression tests use temporary or in-memory data. They do not reset the local mock database or use production MongoDB records.

## Validation

- Backend: 111 regression tests pass, including AMC, warranties, quotations, inventory, notifications, permissions, session revocation and new company-isolation/encryption checks.
- Web: production build and ESLint pass. Four non-blocking React warnings remain: three existing Super Admin hook dependencies and one table-library compatibility warning.
- Browser: checked 14 company pages, login, red primary colour, mobile navigation and horizontal overflow using an isolated backend on port 8001.
- PDFs: created, extracted and visually inspected a sample quotation with the expected tax-inclusive total.
- Mobile: Expo web export passes. Android/iOS device builds were not run; the bundled notification sound requires a new native build.
- Live MongoDB supports transactions. Live Super Admin login, dashboard, companies and audit-log endpoints return HTTP 200.

The working app remains at http://localhost:5173 with its API at http://localhost:8000. No deployment or Git push was performed.

Before-import code backup and QA previews: `C:/Users/ragit/Downloads/fieldnexa-before-baangs-integration`.

## Local commands

From `backend/`: `../.venv/Scripts/python.exe -m pytest tests -q`.

From `web/`: `npm run build` and `npx eslint src`.

From `mobile/`: `npx expo export --platform web --output-dir dist-integration`.
