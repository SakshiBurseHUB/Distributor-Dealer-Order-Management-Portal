# Project Phases and Tasks

## How We Work

- Complete one task at a time.
- Test each feature before starting the next one.
- A phase is complete when its features are tested, committed and documented.
- Build P1 (must have) features before P2 and P3 features. See `PRD.md`.

## Phase 1: Planning and Documentation

- [x] 1.1 Create folders, set up Git and push to GitHub
- [x] 1.2 Prepare `PRD.md` and `Memory.md`
- [x] 1.3 Prepare `Phases.md`
- [x] 1.4 Write `Architecture.md`
- [x] 1.5 Write `Design.md`, `Rules.md` and `README.md`
- [x] 1.6 Plan tables inside each Django module (mentor's direction)

**Done when:** Documents are ready.

## Phase 2: Django Setup and Security

- [x] 2.1 Create the virtual environment and Django project
- [x] 2.2 Connect PostgreSQL using `.env`
- [x] 2.3 Create the custom user model and seven roles, then run the first migration
- [ ] 2.4 Build login and logout
- [ ] 2.5 Add role-based permissions
- [ ] 2.6 Create the base template and role dashboards
- [ ] 2.7 Add audit and error logging

**Done when:** Each role can log in and open only permitted pages.

## Phase 3: Distributor and Dealer Network

- [ ] 3.1 Distributor registration, unique ID and duplicate GST check
- [ ] 3.2 Approve, reject, suspend and deactivate distributors
- [ ] 3.3 Register dealers and map them to distributors
- [ ] 3.4 Upload and verify documents securely
- [x] 3.5 Set credit limits
- [x] 3.6 Test data-level access

**Done when:** The distributor onboarding workflow works.

## Phase 4: Products and Pricing

- [x] 4.1 Categories and products
- [x] 4.2 SKU, images, unit, MOQ and GST rate
- [x] 4.3 Catalogue with search, filters and pagination
- [x] 4.4 Standard, distributor, dealer and customer prices
- [x] 4.5 Quantity discounts and price validity
- [x] 4.6 Automatic price selection and tests

**Done when:** Each customer sees the correct price.

## Phase 5: Inventory and Warehouses

- [x] 5.1 Warehouse and stock models
- [x] 5.2 Stock in, stock out and adjustment
- [x] 5.3 Stock reservation with row locking
- [x] 5.4 Reorder levels, alerts and stock reports
- [x] 5.5 Replenishment workflow

**Done when:** Stock never becomes negative and every movement is recorded.

## Phase 6: Order Management

- [x] 6.1 Order models and status history
- [x] 6.2 Product selection and draft orders
- [x] 6.3 Totals, discounts and GST
- [x] 6.4 MOQ, stock and credit checks
- [x] 6.5 Place, edit and cancel orders
- [x] 6.6 Approve, reject and hold orders
- [x] 6.7 Test orders placed at the same time

**Done when:** A dealer can place an order and the company can approve it.

## Phase 7: Fulfilment and Dispatch

- [x] 7.1 Assign warehouse, pick, pack and create packing list
- [x] 7.2 Dispatch, transporter and tracking number
- [x] 7.3 Delivery status, challan and proof of delivery
- [x] 7.4 Deduct stock after dispatch and test
- [x] 7.5 Expected delivery dates and delay alerts

**Done when:** An approved order can be delivered.

## Phase 8: Invoices, Payments and Credit

- [ ] 8.1 Generate GST invoices
- [ ] 8.2 Download invoice PDF
- [ ] 8.3 Full and partial payments and due dates
- [ ] 8.4 Outstanding balance and credit blocking
- [ ] 8.5 Credit notes and finance tests

**Done when:** Invoice, payment and balance values match.

## Phase 9: Returns and Complaints

- [ ] 9.1 Return request with proof
- [ ] 9.2 Review, approval and product inspection
- [ ] 9.3 Replacement or credit note and tests

**Done when:** The return workflow works.

## Phase 10: Notifications, Reports and APIs

- [ ] 10.1 Set up Celery and Redis
- [ ] 10.2 Email notifications
- [ ] 10.3 Dashboard figures and charts
- [ ] 10.4 Sales reports with date filters and Excel/PDF export
- [ ] 10.5 JWT login, product APIs and order APIs
- [ ] 10.6 Inventory and invoice APIs
- [ ] 10.7 API documentation and tests

**Done when:** Emails, reports and APIs work with correct permissions.

## Phase 11: AI and Machine Learning

- [ ] 11.1 Prepare, document and explore sales data
- [ ] 11.2 Train the demand forecasting model
- [ ] 11.3 Evaluate and improve the model
- [ ] 11.4 Show forecasts as estimates on the dashboard
- [ ] 11.5 Add replenishment suggestions

**Done when:** The model has measured results and works in the portal.

## Phase 12: Important Improvements (P2)

- [ ] 12.1 Bulk product import, variants and barcodes
- [ ] 12.2 Partial approval, backorders and partial shipments
- [ ] 12.3 Territories, region reports, payment reminders and ageing report

**Done when:** Selected improvements work without breaking P1 features.

Other P2 and P3 features are added only if time remains.

## Phase 13: Testing, Deployment and Delivery

- [ ] 13.1 Test all main workflows from start to end
- [ ] 13.2 Check security, database indexes and slow queries
- [ ] 13.3 Deploy to a Linux or cloud server
- [ ] 13.4 Test database backup and recovery
- [ ] 13.5 Prepare the testing report, ER diagram and deployment guide
- [ ] 13.6 Finish the user manual, `README.md` and presentation

**Done when:** The project is deployed, documented and ready for demonstration.
