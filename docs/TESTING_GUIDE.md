# LabLend Testing Guide

This guide explains how to run the required **Selenium IDE** and **Postman** tests. Record your real results, with screenshots, in your project documentation. Do not mark a test as passed until you have run it.

## Ready-made test files (fastest way)

You don't have to type the tests by hand. The repository includes both, ready to import:

| File | Open it in | What's inside |
|---|---|---|
| `docs/selenium/LabLend.side` | Selenium IDE → **Open an existing project** | A `Login` helper test + the suite **LabLend Tests** with Tests 1–5 below. Each test starts by running the `Login` test and ends by logging out. |
| `docs/postman/LabLend.postman_collection.json` | Postman → **Import** | The collection **LabLend API**: 6 requests with test scripts (GET, JSON fields, status filter, 400, 401, POST blocked with 403). |

**Selenium IDE:** open the `Login` test and replace `YOUR_USERNAME` / `YOUR_PASSWORD` in its 3rd and 4th commands. Log out of LabLend in that browser, choose the suite **LabLend Tests**, and click **Run all tests in suite**. Don't commit the file with your real password in it.

**Postman:** after importing, open the collection's **Variables** tab and paste your `sessionid` cookie into the **Current value** of `sessionid` (see "Get your session cookie" below). `base_url` is already `http://127.0.0.1:8000`. Send each request, or click **Run** on the collection.

The sections below explain the same tests step by step, if you prefer to build them yourself or need to explain each command.

## Before You Start

1. Start the server: `python manage.py runserver`
2. Make sure a custodian account exists (`python manage.py createsuperuser`). Only custodian (staff) accounts can log in; regular accounts are refused.
3. Optional: load sample data on a new database with `python manage.py loaddata sample_equipment`.

In the steps below, replace `YOUR_USERNAME` and `YOUR_PASSWORD` with your custodian account.

### Stable element IDs

| Page | Element | Locator |
|---|---|---|
| Login | Username field | `id=id_username` |
| Login | Password field | `id=id_password` |
| Login | Login button | `id=login-button` |
| Login | Error message | `id=login-error` |
| All pages | Page heading | `id=page-title` |
| All pages | Success/error messages | `id=messages` |
| All pages | Logout button (top bar) | `id=logout-button` |
| All pages | Sidebar links | `id=nav-dashboard`, `id=nav-equipment`, `id=nav-borrowing`, `id=nav-logout` |
| Equipment list | Add button | `id=add-equipment-button` |
| Equipment list | Search box | `id=equipment-search` |
| Equipment list | Table | `id=equipment-table` |
| Equipment list | Row edit/delete | `id=edit-equipment-<id>`, `id=delete-equipment-<id>` |
| Equipment form | Fields | `id=id_name`, `id=id_category`, `id=id_serial_number`, `id=id_status` |
| Equipment form | Save button | `id=save-button` |
| Delete page | Confirm button | `id=confirm-delete-button` |
| Dashboard | Counts | `id=stat-total`, `id=stat-available`, `id=stat-borrowed`, `id=stat-overdue` |

The row IDs contain the database ID, which changes between computers. To find a row, use an XPath based on the serial number, for example:
`xpath=//tr[td[contains(.,'SEL-001')]]//a[contains(.,'Edit')]`

---

## Part 1: Selenium IDE (5 scenarios)

1. Install the **Selenium IDE** extension in Chrome or Firefox.
2. Create a new project named `LabLend` with the base URL `http://127.0.0.1:8000`.
3. Add one test per scenario below. You can record the steps by clicking, or type the commands into the table.

Each test (except Test 1) starts with the same login steps:

| Command | Target | Value |
|---|---|---|
| open | /login/ | |
| type | id=id_username | YOUR_USERNAME |
| type | id=id_password | YOUR_PASSWORD |
| click | id=login-button | |

> If you are already logged in, `/login/` sends you straight to the dashboard and the `type` steps will fail. Run each test starting from a logged-out state, or end each test with `click | id=logout-button`.

### Test 1: Login and Logout

| Command | Target | Value |
|---|---|---|
| open | /login/ | |
| type | id=id_username | YOUR_USERNAME |
| type | id=id_password | YOUR_PASSWORD |
| click | id=login-button | |
| assert text | id=page-title | Dashboard |
| click | id=logout-button | |
| assert element present | id=login-form | |
| assert text | css=.alert | You have been logged out. |

Optional negative checks:
- Type a wrong password, click Login, then `assert element present | id=login-error`.
- Log in with a regular account (Staff status off), then `assert text | id=login-error | This account is not authorized. Only the laboratory custodian can log in to LabLend.`

### Test 2: Add Equipment

| Command | Target | Value |
|---|---|---|
| *(login steps)* | | |
| click | id=nav-equipment | |
| click | id=add-equipment-button | |
| type | id=id_name | Selenium Test Projector |
| type | id=id_category | Electronics |
| type | id=id_serial_number | SEL-001 |
| select | id=id_status | label=Available |
| click | id=save-button | |
| assert text | css=#messages .alert | Equipment "Selenium Test Projector" was added successfully. |
| assert text | xpath=//tr[td[contains(.,'SEL-001')]]/td[1] | Selenium Test Projector |

> Serial numbers must be unique. If you run this test a second time, first delete `SEL-001` (Test 5) or use a new serial number.

### Test 3: View Equipment

| Command | Target | Value |
|---|---|---|
| *(login steps)* | | |
| click | id=nav-equipment | |
| assert text | id=page-title | Equipment |
| assert element present | id=equipment-table | |
| assert element present | xpath=//tr[td[contains(.,'SEL-001')]] | |

Optional, live search check:

| Command | Target | Value |
|---|---|---|
| type | id=equipment-search | Selenium |
| pause | 1000 | |
| assert element present | xpath=//tr[td[contains(.,'SEL-001')]] | |

(`type` sets the value and fires the input event, which starts the Fetch search. If your Selenium IDE version does not trigger the search, use `send keys` with the same target and value.)

### Test 4: Edit Equipment

| Command | Target | Value |
|---|---|---|
| *(login steps)* | | |
| click | id=nav-equipment | |
| click | xpath=//tr[td[contains(.,'SEL-001')]]//a[contains(.,'Edit')] | |
| assert text | id=page-title | Edit Equipment |
| type | id=id_name | Selenium Test Projector (Edited) |
| select | id=id_status | label=Under Repair |
| click | id=save-button | |
| assert text | css=#messages .alert | Equipment "Selenium Test Projector (Edited)" was updated successfully. |
| assert text | xpath=//tr[td[contains(.,'SEL-001')]]/td[1] | Selenium Test Projector (Edited) |
| assert text | xpath=//tr[td[contains(.,'SEL-001')]]/td[4] | Under Repair |

### Test 5: Delete Equipment

| Command | Target | Value |
|---|---|---|
| *(login steps)* | | |
| click | id=nav-equipment | |
| click | xpath=//tr[td[contains(.,'SEL-001')]]//a[contains(.,'Delete')] | |
| assert text | id=page-title | Delete Equipment |
| click | id=confirm-delete-button | |
| assert text | css=#messages .alert | Equipment "Selenium Test Projector (Edited)" was deleted. |
| assert element not present | xpath=//tr[td[contains(.,'SEL-001')]] | |

Run the tests in order (1 → 5) with **Run all tests**. Save the project as a `.side` file and commit it to your repository as evidence.

---

## Part 2: Postman (5 tests)

The API uses Django's normal login session. To call it from Postman, copy the `sessionid` cookie from a browser where you are logged in.

### Get your session cookie

1. Log in to LabLend in Chrome at `http://127.0.0.1:8000/login/`.
2. Open Developer Tools (F12), go to **Application → Cookies → http://127.0.0.1:8000**, and copy the value of `sessionid`.
3. In Postman, open the request's **Headers** tab and add:
   - Key: `Cookie`
   - Value: `sessionid=PASTE_VALUE_HERE`

> Treat the `sessionid` value like a password. Do not put it in screenshots or commit it to GitHub. Logging out of LabLend makes it invalid.

### Test 1: GET all equipment

- Method: `GET`
- URL: `http://127.0.0.1:8000/api/equipment/`
- Header: `Cookie: sessionid=...`
- Expected: status **200** and a JSON body with an `equipment` list.

### Test 2: Check the JSON fields

Add this in the request's **Tests** (or **Scripts → Post-response**) tab:

```javascript
pm.test("Response has an equipment list", function () {
    const data = pm.response.json();
    pm.expect(data).to.have.property("equipment");
    pm.expect(data.equipment).to.be.an("array");
});

pm.test("Each item has the expected fields", function () {
    const data = pm.response.json();
    data.equipment.forEach(function (item) {
        pm.expect(item).to.have.all.keys("id", "name", "category", "serial_number", "status");
    });
});
```

(Add at least one equipment item first, otherwise the list is empty.)

### Test 3: Status code 200 when logged in

```javascript
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});
```

### Test 4: Status filter

- URL: `http://127.0.0.1:8000/api/equipment/?status=available`
- Header: `Cookie: sessionid=...`

```javascript
pm.test("Only Available equipment is returned", function () {
    const data = pm.response.json();
    data.equipment.forEach(function (item) {
        pm.expect(item.status).to.eql("Available");
    });
});
```

Repeat with `?status=borrowed` and `?status=under_repair`. Optionally try `?status=lost` and check for status **400**.

### Test 5: Access is blocked when logged out

- URL: `http://127.0.0.1:8000/api/equipment/`
- **Remove** the `Cookie` header. If Postman saved the cookie in its cookie jar, delete it under **Cookies** below the Send button.

```javascript
pm.test("Logged-out request is blocked with 401", function () {
    pm.response.to.have.status(401);
    pm.expect(pm.response.json()).to.have.property("error");
});
```

Optional extra: a regular (non-staff) account cannot log in through the login page, so it never gets a valid `sessionid`. If one does have a session, the API answers **403** with an `error` message. The automated test `test_api_blocks_regular_accounts` covers this case.

Save all five requests in a Postman collection named **LabLend API**. You can export it (without the cookie value) as evidence.

### Filling in the documentation's Postman table (section 5.2)

The professor's template has five rows. Here is what each one maps to:

| Template row | LabLend test |
|---|---|
| 1. GET | Test 1: GET all equipment |
| 2. POST (if supported) | **Not supported.** The LabLend API is read-only (GET only). New records are created through the web forms, which are tested with Selenium IDE. Write "Not supported: the API is read-only" instead of a result. |
| 3. JSON response check | Test 2: Check the JSON fields |
| 4. Status code check | Tests 3 and 4: status 200, and 400 for an invalid status filter |
| 5. Authentication / unauthorized access | Test 5: 401 when logged out |

Optional extra for row 2: send a `POST` to `http://127.0.0.1:8000/api/equipment/` from Postman. Django's CSRF protection blocks it with **403 Forbidden** before it reaches the API, which shows that outside sites can't send data to LabLend. Only record this if you actually run it.

---

## Part 3: Automated Django tests (optional extra)

```bash
python manage.py test
```

These tests check the business rules: status changes on borrow and return, no double borrowing, due date validation, overdue detection, API filtering, and login protection.
