# Product Requirements Document (PRD)

## Distributor & Dealer Order Management Portal

| Item | Details |
|---|---|
| Version | 1.0 (Draft) |
| Date | 22 December 2026 |
| Prepared by | Sakshi Burse, MCA Internship Trainee |
| Organisation | Easy2IT |
| Status | Waiting for mentor review |

## 1. Problem Statement

Many businesses manage dealer orders, prices, stock and payments using Excel, phone calls and email. This causes wrong prices, stock mistakes, late deliveries and unclear outstanding balances.

## 2. Goal

Build one web portal where a company, its distributors and its dealers can manage the full order process, from placing an order to delivery and payment.

## 3. Users and Data Access

| Role | Main work | Data they can see |
|---|---|---|
| Super Admin | Configure the whole platform | Everything |
| Company Admin | Manage products, prices, distributors and orders | All business data |
| Sales Manager | Track sales and targets | Their assigned region |
| Distributor | Manage dealers, stock and orders | Own data and own dealers |
| Dealer | Order products, track delivery and payments | Own data only |
| Warehouse Manager | Manage stock, packing and dispatch | Assigned warehouse |
| Finance Manager | Manage invoices, payments and credit | Financial data |

## 4. Priority Levels

- **P1 (Must have):** Needed for the main business flow and internship deliverables. Build first.
- **P2 (Should have):** Important. Build after P1 works.
- **P3 (Could have):** Build only if time remains.

## 5. Functional Requirements

A functional requirement says what the system must do.

### 5.1 User and Network Management

| ID | Requirement | Priority |
|---|---|---|
| UN-01 | Admin can create, approve, reject, suspend and deactivate distributors | P1 |
| UN-02 | Distributor can register dealers in their own network | P1 |
| UN-03 | Store company, contact, GST number, address and location | P1 |
| UN-04 | Create unique Distributor and Dealer IDs; detect duplicate GST numbers | P1 |
| UN-05 | Upload and verify business documents | P1 |
| UN-06 | Territories, multiple branches, approval history, territory conflict detection | P2 |
| UN-07 | Performance scoring | P3 |

### 5.2 Products and Catalogue

| ID | Requirement | Priority |
|---|---|---|
| PR-01 | Add, edit and remove products, categories and subcategories | P1 |
| PR-02 | Unique SKU with validation, images, specifications, unit and availability | P1 |
| PR-03 | Minimum order quantity (MOQ) and GST rate for each product | P1 |
| PR-04 | Search and filter products | P1 |
| PR-05 | Variants, barcode, Excel/CSV import, discontinued and replacement products, version history | P2 |
| PR-06 | Bundles, territory visibility, catalogues by distributor category | P3 |

### 5.3 Pricing and Discounts

| ID | Requirement | Priority |
|---|---|---|
| PC-01 | Standard, distributor, dealer and customer-specific prices | P1 |
| PC-02 | Quantity discounts and price validity dates | P1 |
| PC-03 | Automatically select the correct price for each order item | P1 |
| PC-04 | Seasonal, category and bulk offers, price history, price comparison | P2 |
| PC-05 | Multi-level discount approval and unauthorised discount detection | P3 |

Proposed price rule: use the customer-specific price if it exists; otherwise use the distributor or dealer price. Then apply the best valid discount.

### 5.4 Orders

| ID | Requirement | Priority |
|---|---|---|
| OR-01 | Place orders with multiple products and save drafts | P1 |
| OR-02 | Calculate subtotal, discount, GST and final amount | P1 |
| OR-03 | Unique order number, order history, edit before approval, cancel by rule | P1 |
| OR-04 | Admin can approve, reject or hold orders | P1 |
| OR-05 | Check MOQ, credit limit and stock before confirmation | P1 |
| OR-06 | Prevent overselling when orders arrive at the same time | P1 |
| OR-07 | Order summary download, duplicate detection, partial approval, backorders, change history | P2 |
| OR-08 | Order splitting, priority processing, automatic escalation | P3 |

### 5.5 Inventory and Warehouses

| ID | Requirement | Priority |
|---|---|---|
| IN-01 | Track warehouse stock, stock in, stock out and adjustments | P1 |
| IN-02 | Reserve stock for orders and deduct it after dispatch | P1 |
| IN-03 | Reorder levels, low-stock alerts, stock reports and movement history | P1 |
| IN-04 | Replenishment: request, approval, stock receipt and stock update | P1 |
| IN-05 | Distributor and dealer stock, transfers, batches, damaged and expired stock, fast and slow products | P2 |
| IN-06 | Reconciliation, ageing analysis, advanced multi-warehouse synchronisation | P3 |

### 5.6 Fulfilment and Dispatch

| ID | Requirement | Priority |
|---|---|---|
| FD-01 | Assign warehouse, pick, pack and create packing lists | P1 |
| FD-02 | Dispatch record, transporter, tracking number and delivery status | P1 |
| FD-03 | Upload delivery challan and proof of delivery | P1 |
| FD-04 | Partial shipments, expected and actual dates, delay detection | P2 |
| FD-05 | Automatic warehouse allocation, delivery estimate, logistics API, delivery analytics, return to origin | P3 |

### 5.7 Invoices, Payments and Credit

| ID | Requirement | Priority |
|---|---|---|
| FN-01 | Generate GST invoices and download them as PDF | P1 |
| FN-02 | Apply CGST + SGST/UTGST or IGST based on place of supply | P1 |
| FN-03 | Record full and partial payments; show outstanding balance and due date | P1 |
| FN-04 | Set credit limits and block orders that exceed them | P1 |
| FN-05 | Create credit notes | P1 |
| FN-06 | Debit notes, reminders, overdue and ageing reports, financial audit log | P2 |
| FN-07 | Payment gateway (test mode), reconciliation, credit-risk indicators | P3 |

### 5.8 Returns and Complaints

| ID | Requirement | Priority |
|---|---|---|
| RT-01 | Dealer selects products, quantity and reason, and uploads proof | P1 |
| RT-02 | Admin approves or rejects; returned goods are inspected | P1 |
| RT-03 | Give a replacement or credit note and close the request | P1 |
| RT-04 | Complaint history, return tracking and eligibility rules | P2 |
| RT-05 | Defect classification, return analysis and reports | P3 |

### 5.9 Notifications

| ID | Requirement | Priority |
|---|---|---|
| NT-01 | Email alerts for orders, dispatch, delivery, payments, low stock, credit and returns | P1 |
| NT-02 | Send emails in the background using Celery and Redis | P1 |
| NT-03 | Templates, history, retry, scheduled reminders, user preferences | P2 |
| NT-04 | WhatsApp Business API | P3 |

### 5.10 Dashboards and Reports

| ID | Requirement | Priority |
|---|---|---|
| AN-01 | Separate dashboards for user roles | P1 |
| AN-02 | Sales, orders, monthly and yearly trends, top and low products, outstanding payments | P1 |
| AN-03 | Date filters and Excel/PDF reports | P1 |
| AN-04 | Dealer, distributor and region reports, return and cancellation rates, average order value, fulfilment time, inventory turnover, inactive dealers, period comparison | P2 |
| AN-05 | Drill-down, unusual patterns, seasonal trends, purchase frequency | P3 |

### 5.11 AI and Machine Learning

| ID | Requirement | Priority |
|---|---|---|
| AI-01 | Train and evaluate a product demand forecasting model | P1 |
| AI-02 | Show predictions as estimates, never as guarantees | P1 |
| AI-03 | Replenishment suggestions and products frequently bought together | P2 |
| AI-04 | Distributor prediction, anomaly detection, personalised recommendations | P3 |

### 5.12 Security and Administration

| ID | Requirement | Priority |
|---|---|---|
| SA-01 | Secure login and logout with hashed passwords | P1 |
| SA-02 | Role-based and data-level access; JWT for APIs | P1 |
| SA-03 | Input validation, secure uploads, audit logs, error logs | P1 |
| SA-04 | Database backup and recovery | P1 |
| SA-05 | Session management, login and activity history, API rate limiting, export permissions | P2 |
| SA-06 | Multi-factor login, suspicious activity alerts, sensitive financial approvals, admin reports | P3 |

## 6. Main Workflows

- **A. Distributor onboarding:** Register > Submit documents > Verify > Approve > Activate > Add dealers
- **B. Dealer order:** Login > Select products > Apply price > Check credit and stock > Place order > Approve > Pack > Dispatch (with invoice) > Deliver
- **C. Replenishment:** Low stock > Recommendation > Request > Approval > Receive > Update stock
- **D. Return:** Request > Upload proof > Review > Approve > Inspect > Replace or credit note > Close

**Order statuses:** Order Placed, Pending Approval, Approved, Stock Allocated, Picking & Packing, Dispatched, In Transit, Delivered, Completed.

**Other statuses:** Draft, On Hold, Rejected, Cancelled, Partially Fulfilled, Delivery Failed.

## 7. Non-Functional Requirements

A non-functional requirement says how well the system must work.

| Area | Requirement |
|---|---|
| Security | No passwords or secret keys in code |
| Reliability | Use database transactions for orders and stock |
| Performance | Target: normal pages load within 3 seconds with sample data |
| Usability | Responsive pages with a blue and navy theme |
| Maintainability | Modular Django apps, MVT architecture, PEP 8 |
| API | REST APIs with pagination, search, filtering, sorting and documentation |
| Testing | Feature, API and integration tests |
| Database | Proper keys, constraints and indexes |
| Deployment | Cloud or Linux server |

## 8. Technology

Python 3.11+, Django, Django REST Framework, PostgreSQL, HTML, CSS, JavaScript, Bootstrap 5, Pandas, NumPy, Scikit-learn, Chart.js, Celery, Redis, ReportLab, OpenPyXL, Git and GitHub.

## 9. Out of Scope

- Native Android or iOS application
- Many separate companies on one installation
- Full accounting software
- Real money transactions
- Direct GST government portal integration

## 10. Assumptions

- The system serves one manufacturer or supplier.
- Currency is INR and tax follows Indian GST.
- The company approves dealer orders and dispatches them from its warehouse.
- Documented synthetic (artificially created) data is used if real data is unavailable.

## 11. Risks

| Risk | Solution |
|---|---|
| Too many features | Complete P1 first and review each phase |
| Celery and Redis do not officially support Windows | Run them using WSL or Docker |
| Not enough sales data | Use documented synthetic data |
| Two users order the same stock | Use transactions and row locking |

## 12. Sample Acceptance Tests

An acceptance test shows when a requirement is complete.

1. A dealer has a ₹50,000 credit limit and ₹45,000 outstanding. A ₹10,000 order is blocked.
2. Stock is 10 units. Two dealers order 8 units at the same time. Both orders cannot be confirmed for 8 units.
3. Dealer A cannot view Dealer B's orders, even by changing the URL.

## 13. Questions for Mentor

1. Should the invoice be generated at dispatch? The project brief places it after delivery.
2. Who approves and fulfils dealer orders: the company or the distributor?
3. Is the proposed price rule correct?
4. Until which order status can a dealer cancel an order?
5. Is one company enough for this internship version?
