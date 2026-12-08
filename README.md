# LabLend: IT Laboratory Equipment Borrowing System

LabLend is a simple Django web application for one IT laboratory custodian. It replaces paper borrowing logs: the custodian records which student borrowed which equipment, when it is due, and when it comes back. The system shows which equipment is **Available**, **Borrowed**, **Under Repair**, or **Overdue**.

Students do **not** have accounts. Only the custodian (a staff account) can log in, and records transactions for them.

---

## Main Features

- **Login and logout** using Django's built-in authentication (no registration page). Only custodian (staff) accounts are allowed in.
- **Dashboard** with four live counts: Total, Available, Borrowed, and Overdue equipment, plus the five most recent borrowing records.
- **Equipment management (CRUD):** add, view, edit, and delete equipment. Each item has a colored status badge.
- **Live search** on the Equipment page. It uses the JavaScript Fetch API and the JSON API, so the table updates without reloading the page.
- **Borrowing records (CRUD):** add, view, edit, and delete records, and **mark them as returned**.
- **Automatic status updates:** borrowing an item sets it to *Borrowed*; returning it sets it back to *Available*.
- **Overdue detection:** a record is *Overdue* when it is not returned and its due date has passed.
- **JSON API** at `GET /api/equipment/` with an optional status filter.
- **Validation:** required fields, no due date before the borrow date, no borrowing of items that are already borrowed or under repair.

## Technologies Used

| Technology | Used for |
|---|---|
| Python 3 and Django | Backend, routing, forms, authentication |
| SQLite | Database (`db.sqlite3`) |
| HTML and Django templates | Pages |
| CSS and Bootstrap 5 (CDN) | Layout and styling |
| JavaScript and the Fetch API | Live equipment search |
| Git and GitHub | Version control |
| Selenium IDE | Browser testing |
| Postman | API testing |

No extra Python packages are needed besides Django.

## Database Models

**Equipment** (`equipment/models.py`)

| Field | Type | Notes |
|---|---|---|
| `name` | CharField | Equipment name |
| `category` | CharField | e.g. Electronics, Cables |
| `serial_number` | CharField | Serial/tag number, must be unique |
| `status` | CharField with choices | `available`, `borrowed`, `under_repair` |

**BorrowRecord** (`equipment/models.py`)

| Field | Type | Notes |
|---|---|---|
| `equipment` | ForeignKey → Equipment | One equipment item can have many borrow records over time |
| `borrower_name` | CharField | Student's full name |
| `student_id` | CharField | Letters, numbers, and dashes only |
| `date_borrowed` | DateField | Defaults to today; cannot be in the future |
| `due_date` | DateField | Cannot be earlier than `date_borrowed` |
| `returned` | BooleanField | `False` until the custodian clicks **Return** |

**Business rules** (in `equipment/forms.py` and `equipment/views.py`)

1. Only *Available* equipment appears in the borrowing form. The form also rejects any equipment that already has an active (not returned) record.
2. Saving a new borrowing record sets the equipment status to *Borrowed*.
3. Clicking **Return** marks the record as returned and sets the equipment to *Available*.
4. Equipment that is *Under Repair* cannot be borrowed.
5. The due date cannot be earlier than the borrowing date.
6. The custodian cannot set *Borrowed* by hand on the equipment form, and cannot change the status of an item while a student still has it.
7. Equipment that is currently borrowed cannot be deleted until it is returned.
8. Deleting a record that was not yet returned sets that equipment back to *Available*.

---

## Installation

You need **Python 3.10 or newer**. Check with `python --version` (on macOS/Linux you may need `python3`).

1. Clone the repository and open the folder:

   ```bash
   git clone <your-github-repo-url>
   cd LabLend
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv venv
   ```

   Windows:
   ```bash
   venv\Scripts\activate
   ```

   macOS/Linux:
   ```bash
   source venv/bin/activate
   ```

3. Install Django:

   ```bash
   pip install -r requirements.txt
   ```

4. Create the database tables:

   ```bash
   python manage.py migrate
   ```

5. Optional: load six sample equipment items (projector, HDMI cable, etc.). Do this only on a new, empty database:

   ```bash
   python manage.py loaddata sample_equipment
   ```

## Creating the Custodian Account

LabLend has no sign-up page. Create the custodian (administrator) account from the terminal:

```bash
python manage.py createsuperuser
```

Enter a username, an optional email, and a password. Use these to log in.

### Who can use LabLend (custodian only)

Only **custodian accounts** can log in and use LabLend. A custodian is any account with **Staff status** turned on. Accounts made with `createsuperuser` are staff automatically.

| Account type | LabLend pages | JSON API | Django admin (`/admin/`) |
|---|---|---|---|
| Superuser (from `createsuperuser`) | Full access | Full access | Full access |
| Staff account | Full access | Full access | Only what its admin permissions allow |
| Regular account (Staff status off) | Login refused; any page shows "Access Denied" (403) | `403 Forbidden` | No access |
| Not logged in | Redirected to the login page | `401 Unauthorized` | Login page |

To make an existing account a custodian, open `/admin/` → **Users** → pick the user → tick **Staff status** → **Save**.

## Running the Application

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000/ in your browser and log in.

| Page | URL |
|---|---|
| Login | `/login/` |
| Dashboard | `/` |
| Equipment | `/equipment/` |
| Borrowing Records | `/borrowing/` |
| JSON API | `/api/equipment/` |
| Django Admin (optional) | `/admin/` |

> Bootstrap and Bootstrap Icons load from a CDN, so you need an internet connection for the styling to appear.

> Use the LabLend pages, not the Django admin, to borrow and return equipment. Only the LabLend pages update the equipment status automatically.

---

## JSON API

**`GET /api/equipment/`** returns every equipment record.

```json
{
  "equipment": [
    {
      "id": 1,
      "name": "Epson Projector",
      "category": "Electronics",
      "serial_number": "PRJ-001",
      "status": "Available"
    }
  ]
}
```

**Status filter:** `GET /api/equipment/?status=available`

Allowed values: `available`, `borrowed`, `under_repair`.

| Situation | HTTP status | Response |
|---|---|---|
| Logged in as the custodian | `200 OK` | `{"equipment": [...]}` |
| Logged out | `401 Unauthorized` | `{"error": "Authentication required. Please log in first."}` |
| Logged in, but not a custodian (Staff status off) | `403 Forbidden` | `{"error": "Access denied. Only the laboratory custodian can use this API."}` |
| Unknown status value | `400 Bad Request` | `{"error": "Invalid status. Use one of: ..."}` |
| POST from outside the site, e.g. Postman (no CSRF token) | `403 Forbidden` (CSRF check) | HTML error page. The API is GET-only. |

The API returns JSON `401`/`403` errors instead of redirecting to the login page. That way Postman and the Fetch API get a clear JSON answer.

---

## Testing

### Automated Django tests

```bash
python manage.py test
```

These tests cover login/logout, page protection, equipment CRUD, the borrowing rules, overdue detection, and the API.

### Selenium IDE and Postman

Step-by-step instructions are in [docs/TESTING_GUIDE.md](docs/TESTING_GUIDE.md):

- Five Selenium IDE scenarios: Login/Logout, Add, View, Edit, and Delete Equipment.
- Five Postman tests: GET request, JSON fields, status 200, status filter, and logged-out access.

---

## Project Structure

```
LabLend/
├── manage.py
├── requirements.txt
├── README.md
├── docs/
│   ├── TESTING_GUIDE.md          Selenium IDE + Postman steps
│   └── DOCUMENTATION_NOTES.md    Notes for the project documentation template
├── lablend_project/              Django project settings and main urls.py
├── equipment/                    The LabLend app
│   ├── models.py                 Equipment and BorrowRecord
│   ├── forms.py                  ModelForms with validation rules + custodian login form
│   ├── decorators.py             @custodian_required (staff accounts only)
│   ├── views.py                  Dashboard, CRUD, return, logout, JSON API
│   ├── urls.py                   All page and API routes
│   ├── admin.py
│   ├── tests.py                  Automated tests
│   └── fixtures/sample_equipment.json
├── templates/
│   ├── base.html                 Sidebar + top bar layout
│   ├── login.html
│   ├── 403.html                  "Access Denied" page for non-custodian accounts
│   ├── dashboard.html
│   ├── partials/form_fields.html
│   ├── equipment/                list, form, confirm delete
│   └── borrowing/                list, form, confirm delete
└── static/
    ├── css/style.css
    └── js/equipment_search.js    Fetch API live search
```

## Security Notes

- Every page requires a custodian account: the `@custodian_required` decorator in `equipment/decorators.py` sends logged-out visitors to the login page and shows non-staff accounts a 403 "Access Denied" page. The login form itself (`CustodianLoginForm` in `equipment/forms.py`) refuses non-staff accounts. The API answers 401 (logged out) or 403 (not a custodian).
- Every POST form includes `{% csrf_token %}`. Logout and Return are POST-only.
- `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` can be set with the environment variables `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, and `DJANGO_ALLOWED_HOSTS`. The default key in `settings.py` is for local development only. Set a real secret key through the environment when deploying.
- `db.sqlite3` and `.env` are listed in `.gitignore`, so the database and secrets are not committed.
- The time zone is set to `Asia/Manila` in `settings.py`. It decides what "today" means for overdue checks. Change it if your school is in another time zone.

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for step-by-step instructions for hosting LabLend for free on PythonAnywhere (keeps SQLite, data stays saved).
