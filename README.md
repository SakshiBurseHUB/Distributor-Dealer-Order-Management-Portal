# Distributor & Dealer Order Management Portal

A web portal that helps a company, its distributors and its dealers manage orders, stock, delivery and payments in one place.

## Project Status

Development has started. The Django project, PostgreSQL connection and custom user model with seven roles are ready.

## Planned Features

- Distributor and dealer registration
- Product catalogue and flexible pricing
- Order placement and approval
- Inventory and warehouse management
- Dispatch and delivery tracking
- Invoices, payments and credit limits
- Returns and complaints
- Email notifications
- Sales dashboards and reports
- AI-based demand forecasting

## User Roles

Super Admin, Company Admin, Sales Manager, Distributor, Dealer, Warehouse Manager and Finance Manager.

## Technology

| Area | Tools |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Database | PostgreSQL, Django ORM |
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| AI/ML | Pandas, Scikit-learn |
| Background tasks | Celery, Redis |
| Version control | Git, GitHub |

## Project Structure

```text
assets/      Logos, images and screenshots
backend/     Django application
database/    ER diagram and database notes
docs/        Project documents
frontend/    Templates, CSS and JavaScript
tests/       Complete workflow tests
```

## Documentation

- [Product Requirements](docs/PRD.md)
- [Architecture](docs/Architecture.md)
- [Design Guide](docs/Design.md)
- [Project Rules](docs/Rules.md)
- [Phases and Tasks](docs/Phases.md)
- [Project Memory](docs/Memory.md)

## Run the Project

First create a PostgreSQL database and user. Then run:

```powershell
git clone https://github.com/SakshiBurseHUB/Distributor-Dealer-Order-Management-Portal.git
cd Distributor-Dealer-Order-Management-Portal
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

Add your own values to `.env`, then run:

```powershell
cd backend
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Author

Sakshi Burse, MCA Internship Trainee, Easy2IT
