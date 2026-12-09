# Notes for the Project Documentation Template

This file maps each section of the professor's documentation template to where the information is in this project. Parts marked **TO DO (group)** need your own real evidence. Do not fill them with made-up content.

## 1. Project Information

- **Project name:** LabLend: IT Laboratory Equipment Borrowing System
- **Type:** Dynamic web application (Django + SQLite)
- **Intended user:** One authorized IT laboratory custodian (a Django staff account). Regular accounts are refused. Students do not have accounts.
- **Problem:** Paper borrowing logs make it hard to track who borrowed what and which items are not yet returned.
- **Solution:** A web system where the custodian records borrowing transactions and sees each item's status (Available, Borrowed, Under Repair, Overdue).
- **TO DO (group):** group name, member names, roles, course/section, instructor, date.

## 2. Main Features and Scope

See "Main Features" in the [README](../README.md).

**In scope:** custodian login/logout, dashboard counts, equipment CRUD, borrowing record CRUD, mark as returned, overdue detection, JSON API with status filter, Fetch API live search, form validation.

**Out of scope (on purpose):** student accounts and registration, email notifications, fines and payments, barcode/QR scanning, advanced analytics.

## 3. Technologies Used

Python, Django, SQLite, HTML, CSS, Bootstrap 5, JavaScript (Fetch API), Git and GitHub, Selenium IDE, Postman. See the README table.

## 4. Application Implementation

Each part of the app and where its code lives:

| Part | Where to look |
|---|---|
| Models and relationship (Equipment 1 → many BorrowRecord) | `equipment/models.py` |
| Validation rules (dates, availability, under repair) | `equipment/forms.py` |
| Borrow/return status updates | `borrow_add`, `borrow_edit`, `borrow_return` in `equipment/views.py` |
| Authentication and access control | `LoginView` + `CustodianLoginForm` in `equipment/urls.py` and `equipment/forms.py`, `@custodian_required` in `equipment/decorators.py`, `logout_view` in `equipment/views.py`, `templates/403.html`, `LOGIN_URL` in `settings.py` |
| Dashboard statistics | `dashboard` in `equipment/views.py`, `templates/dashboard.html` |
| JSON API | `api_equipment` in `equipment/views.py` |
| Fetch API live search | `static/js/equipment_search.js` |
| Layout and design | `templates/base.html`, `static/css/style.css` |

**TO DO (group):** screenshots of the login page, dashboard, equipment list, equipment form, borrowing list, borrowing form, and validation errors, all taken from your own running copy.

## 5. Application Testing

- Selenium IDE: 5 scenarios in [TESTING_GUIDE.md](TESTING_GUIDE.md), Part 1
- Postman: 5 tests in [TESTING_GUIDE.md](TESTING_GUIDE.md), Part 2
- Optional: automated Django tests (`python manage.py test`)
- **TO DO (group):** the actual results (pass/fail), screenshots of Selenium IDE runs and Postman responses, and the `.side` file and Postman collection export.

## 6. Issues Encountered and Solutions

**TO DO (group):** write down the real problems your group ran into and how you fixed them. Some design decisions in this code that you may want to explain:

- **Keeping status consistent:** the equipment form does not allow *Borrowed* to be set by hand, and does not allow a status change while an item is borrowed. Only borrow and return actions change it.
- **The API answers 401/403 instead of redirecting:** a login redirect sends back an HTML page, which is not useful for Postman or `fetch()`. The API returns a JSON 401 error when logged out and 403 for non-custodian accounts.
- **Regular accounts had the same access as the admin:** at first every logged-in account could use every page, because `@login_required` only checks that someone is logged in. Access is now limited to custodian (staff) accounts with a `@custodian_required` decorator, and the login form refuses non-staff accounts.
- **Logout uses POST:** Django 5 and newer require POST for logout, for CSRF safety, so logout is a small form with a button.
- **Borrowing records are permanent:** they cannot be deleted (no Delete button or page, and no delete in the admin), so there is always a full history of which items were borrowed, by whom, and when. Mistakes can still be corrected with Edit.
- **Equipment with borrowing records cannot be deleted** (`on_delete=models.PROTECT`), so deleting an item never erases its borrowing history. Equipment that was never borrowed can still be deleted.
- **Delete confirmation** is a separate confirmation page with a "Yes, Delete" button. It works without JavaScript and is easy to test with Selenium IDE.

## 7. GitHub Repository

**TO DO (group):** repository link, branch strategy, and a summary of each member's real commits and contributions. `.gitignore` already excludes `db.sqlite3`, `venv/`, and `.env`.

## 8. Conclusion

**TO DO (group):** write your own conclusion: what you learned about Django models, CRUD, authentication, APIs, Fetch, and testing, plus possible future improvements.
