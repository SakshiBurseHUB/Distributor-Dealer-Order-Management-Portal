# System Architecture

## 1. Overview

This portal is one Django web application divided into small apps. This is called a **modular monolith**: one project to run, with separate modules inside.

## 2. How the Parts Connect

```text
Browser (HTML, CSS, JS, Bootstrap)          Other applications
              |                                     |
           HTTP(S)                          REST API with JWT
              |                                     |
              +------------------+------------------+
                                 |
                   Django + Django REST Framework
                                 |
              +------------------+------------------+
              |                                     |
          Django ORM                          Redis (queue)
              |                                     |
          PostgreSQL                          Celery worker
                                                    |
                                                  Email
```

## 3. MVT Pattern

| Part | Job | Example |
|---|---|---|
| Model | Stores data | Order table |
| View | Handles the request | Fetch a dealer's orders |
| Template | Shows the page | Order list screen |

A URL connects a web address to a view.

## 4. Example: Dealer Places an Order

1. The dealer submits the order form.
2. The URL sends the request to a view.
3. The view checks login, role and input.
4. A service calculates price, discount and GST.
5. The service checks credit and available stock.
6. The order is saved with status **Pending Approval**.
7. Celery sends an email.
8. On approval, stock is reserved and the status becomes **Stock Allocated**.

## 5. Django Apps

| App | Responsibility |
|---|---|
| `accounts` | Login, users, roles and permissions |
| `network` | Distributors, dealers, territories and documents |
| `products` | Categories and products |
| `pricing` | Prices, discounts and tax rules |
| `inventory` | Warehouses, stock and stock movements |
| `orders` | Orders and status history |
| `dispatch` | Packing, shipments and delivery |
| `finance` | Invoices, payments and credit |
| `returns` | Returns and complaints |
| `notifications` | Email alerts |
| `analytics` | Dashboards and reports |
| `forecasting` | AI demand prediction |
| `core` | Shared code and audit logs |

## 6. Planned Folder Structure

```text
Distributor-Dealer-Order-Management-Portal/
├── assets/
├── backend/
│   ├── apps/             (Django apps)
│   ├── config/           (settings and main URLs)
│   ├── manage.py
│   └── requirements.txt
├── database/             (ER diagram and notes)
├── docs/
├── frontend/
│   ├── static/           (CSS, JavaScript and images)
│   └── templates/        (HTML pages)
└── tests/                (complete workflow tests)
```

Django settings will point to `frontend` for templates and static files.

Business rules will be kept in `services.py` inside each app, so web pages and APIs use the same logic.

## 7. Security

- Web pages use Django session login. APIs use JWT.
- Every view checks the user's role and data ownership.
- Django CSRF protection stays enabled to block forged form requests.
- Uploaded documents open only after a permission check.
- Passwords and secret keys stay in `.env`.

## 8. Data Rules

- Save the price and GST rate on each order item, so later changes do not affect old orders.
- Use `transaction.atomic()` so related changes succeed or fail together.
- Use `select_for_update()` to lock stock rows during reservation.
- Do not delete financial records. Cancel or correct them.

## 9. AI Flow

Past orders > Pandas cleaning > Scikit-learn model > forecast table > dashboard

## 10. Development and Deployment

- **Development:** Windows and VS Code, with Celery and Redis on WSL or Docker.
- **Deployment (proposed):** Linux server with Nginx, Gunicorn, Django, PostgreSQL, Redis and Celery.

## 11. Decisions Waiting for Mentor

- The company approves and fulfils dealer orders.
- Stock is reserved at order approval.
- The invoice is generated at dispatch.