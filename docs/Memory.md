# Project Memory

## 1. Project Details

| Item | Details |
|---|---|
| Project | Distributor & Dealer Order Management Portal |
| Intern | Sakshi Burse |
| Organisation | Easy2IT |
| Local folder | `C:\Users\Admin\Desktop\Intership_Tasks\Distributor-Dealer-Order-Management-Portal` |
| GitHub | https://github.com/SakshiBurseHUB/Distributor-Dealer-Order-Management-Portal |

## 2. Current Status

- **Phase:** Phase 1, Project Setup and Planning
- **Day:** Day 2
- **Last updated:** 22 December 2026

## 3. Completed Tasks

### Day 1
- [x] Created the main project folder
- [x] Created `backend`, `frontend`, `docs`, `database`, `tests` and `assets`
- [x] Created seven Markdown files
- [x] Added `.gitignore`
- [x] Initialized Git and made the first commit (`bd37861`)
- [x] Pushed the project to GitHub

### Day 2
- [x] Prepared `PRD.md` (draft 1.0) with P1, P2 and P3 priorities
- [x] Prepared `Memory.md`

## 4. Pending Tasks

- [ ] Get mentor review of `PRD.md`
- [ ] Write `Phases.md`
- [ ] Write `Architecture.md`
- [ ] Write `Design.md`
- [ ] Write `Rules.md`
- [ ] Write `README.md`
- [ ] Design the database and ER diagram
- [ ] Set up the Django project

## 5. Project Structure

```text
Distributor-Dealer-Order-Management-Portal/
├── assets/
├── backend/
├── database/
├── docs/
│   ├── Architecture.md
│   ├── Design.md
│   ├── Memory.md
│   ├── Phases.md
│   ├── PRD.md
│   └── Rules.md
├── frontend/
├── tests/
├── .gitignore
└── README.md
```

## 6. Database Tables

No tables have been created yet.

## 7. Implemented Modules

No application modules have been implemented yet.

## 8. Technical Decisions

### Confirmed

- Use Django, PostgreSQL and Django ORM
- Use Django REST Framework where an API is required
- Follow the MVT architecture
- Use Bootstrap 5 with a blue and navy theme
- Keep passwords and secret keys in `.env`, which Git ignores
- Build core features before advanced AI features

### Proposed (waiting for mentor)

- The system serves one company
- The company approves and dispatches dealer orders
- The invoice is generated at dispatch
- Price rule: customer-specific price first, otherwise distributor or dealer price, then the best valid discount
- Run Celery and Redis using WSL or Docker

## 9. Errors and Solutions

| Error | Solution |
|---|---|
| Git user name was `SakshiHUP` | Changed it with `git config --global user.name "SakshiBurseHUB"` |

## 10. Questions for Mentor

1. Should the invoice be generated at dispatch?
2. Who approves and fulfils dealer orders: the company or the distributor?
3. Is the proposed price rule correct?
4. Until which order status can a dealer cancel an order?
5. Is one company enough for this internship version?
6. Should the GitHub repository remain Public?

## 11. Next Task

Write `Phases.md` with the project phases and daily tasks.
