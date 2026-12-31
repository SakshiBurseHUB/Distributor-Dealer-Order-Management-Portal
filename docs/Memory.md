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

- **Phase:** Phase 2, Django Setup and Security
- **Day:** Day 3 (counted from 22 December 2026)
- **Last completed task:** 6.7
- **Last updated:** 24 December 2026

## 3. Completed Tasks

### Phase 1: Planning
- [x] Project folders, Git and GitHub
- [x] PRD, Phases, Architecture, Design, Rules, README and Memory files
- [x] Design previews of Login, Dashboard, Orders and Products screens

### Phase 2: Development
- [x] 2.1 Virtual environment and Django project
- [x] 2.2 PostgreSQL connection using `.env`
- [x] 2.3 Custom user model, seven roles, migration, admin and tests

## 4. Pending Tasks

- [ ] 2.4 Login and logout
- [ ] 2.5 Role-based permissions
- [ ] 2.6 Base template and role dashboards
- [ ] 2.7 Audit and error logging
- [ ] Phases 3 to 13 (see `Phases.md`)

## 5. Project Structure

```text
Distributor-Dealer-Order-Management-Portal/
├── assets/
├── backend/
│   ├── apps/accounts/
│   ├── config/
│   ├── manage.py
│   └── requirements.txt
├── database/
├── docs/
├── frontend/
├── tests/
├── venv/            (not in Git)
├── .env             (not in Git)
├── .env.example
├── .gitignore
└── README.md
```

## 6. Database Tables

- `accounts_user` (custom user with role)
- Django's built-in permission, admin, content type and session tables

## 7. Implemented Modules

- `accounts`: email login setup, seven roles, admin screens and 5 tests

## 8. Technical Decisions

- Django 5.2 LTS with PostgreSQL 17 on port 5432
- Secrets are read from `.env` using python-dotenv
- Users log in with email
- Django apps are kept in `backend/apps/`
- As the mentor directed, there is no separate database design file
- Use the approved theme and animations in `Design.md`

## 9. Errors and Solutions

| Error | Solution |
|---|---|
| Wrong Git user name | Updated it with `git config` |
| PostgreSQL 13 and 17 both installed | Used version 17 |
| Forgot `postgres` password | Reset it, then turned password protection back on |
| `.env` could not be parsed at line 10 | Removed the invalid line |
| Database did not exist | Created `order_portal_db` |
| Password failed for `order_portal_user` | Set the same password in PostgreSQL and `.env` |

## 10. Questions for Mentor

1. Should the invoice be generated at dispatch?
2. Who approves and fulfils dealer orders: the company or the distributor?
3. Can distributors and dealers share one table?
4. Should the GitHub repository remain Public?

## 11. Next Task

Task 2.4: build login and logout pages.

## Decision log

- Phase 6.1 (mentor): no order can be cancelled after approval, by anyone. Before approval, a buyer may cancel.
- Phase 6.4: stock is checked when the order is placed and reserved when the company approves it.
