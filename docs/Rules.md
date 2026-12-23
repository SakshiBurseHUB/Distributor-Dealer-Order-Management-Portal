# Project Rules

## 1. Working Rules

- Complete one task at a time.
- Test a feature before starting the next one.
- Finish the current phase before moving to the next.
- Build P1 (must have) features first.
- Understand the code before committing it.
- Do not change the project structure or working code without a valid reason.

## 2. Coding Rules

- Follow PEP 8, the Python style guide.
- Follow the Django MVT architecture.
- Keep business logic in `services.py`.
- Validate user input and handle errors.
- Do not add unnecessary libraries.
- Do not leave incomplete or placeholder code without explaining it.

## 3. Naming Conventions

| Item | Style | Example |
|---|---|---|
| Variables and functions | snake_case | `get_dealer_price` |
| Classes and models | PascalCase | `OrderItem` |
| Constants | UPPER_CASE | `MAX_UPLOAD_SIZE` |
| Django apps | lowercase | `orders` |
| Templates and URL names | snake_case | `order_list` |
| CSS classes | lowercase with hyphens | `anim-rise` |

## 4. Security Rules

- Keep passwords and secret keys in `.env`.
- Never commit `.env`.
- Check login, role and data ownership in every protected view.
- Keep CSRF protection enabled.
- Check the type and size of uploaded files.
- Do not build SQL queries by joining user input into text.
- Turn off `DEBUG` on the live server.

## 5. Database Rules

- Use foreign keys and constraints.
- Use `DecimalField` for money, never `FloatField`.
- Use transactions for order and stock changes.
- Save the price and GST rate on each order item.
- Do not delete financial records.
- Commit migration files to Git.

## 6. UI Rules

- Follow `Design.md` for colours, layout and animation.
- Make every page responsive.
- Reuse templates and components.

## 7. Testing Rules

- Test correct input and wrong input.
- Test that each role can open only permitted pages.
- Run all tests before committing application code.

## 8. Git Rules

- Make one commit for each completed task.
- Start the message with a verb, for example `Add dealer registration`.
- Run `git status` before committing.
- Do not use `git push --force`.

## 9. Error Handling Steps

1. Read the full error message.
2. Find the file and line number.
3. Fix only the related code.
4. Run the project again to check.
5. Record important errors and solutions in `Memory.md`.

## 10. Documentation Rules

- Update `Memory.md` after each task.
- Update other documents when a major decision changes.
- Do not add the project duration to Markdown files.