# Deploying LabLend on PythonAnywhere (free)

PythonAnywhere is a free host made for Django. LabLend keeps using **SQLite**, and the database file stays saved between visits.

Your site will be at: `https://YOUR-USERNAME.pythonanywhere.com`

In every command below, replace `YOUR-USERNAME` with your PythonAnywhere username.

---

## 1. Create a free account

1. Go to <https://www.pythonanywhere.com> and click **Pricing & signup**, then **Create a Beginner account**. It's free.
2. Pick your username carefully. It becomes part of the site address.

## 2. Get the code (Bash console)

Open the **Consoles** tab and click **Bash**, then run:

```bash
git clone https://github.com/redstar122/Project-Idea-LabLend.git
cd Project-Idea-LabLend
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

> If `python3.13` is not found, use `python3.12` instead. Django 6 needs Python 3.12 or newer.
> If the GitHub repo is **private**, `git clone` asks for a username and password. For the password, use a GitHub **personal access token**, not your GitHub password. The simpler option is to make the repo public.

## 3. Set up the database and the custodian account

Still in the same console, with `(venv)` showing:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py loaddata sample_equipment
python manage.py collectstatic --noinput
```

- `createsuperuser` creates the **custodian** account, which has Staff status automatically. Use a strong password, because this site is on the internet.
- `loaddata sample_equipment` is optional. It adds 6 sample equipment items.

Make a secret key and copy the line it prints. You need it in step 5:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

## 4. Create the web app

1. Open the **Web** tab and click **Add a new web app**, then **Next**.
2. Choose **Manual configuration**. Do **not** choose "Django": that option creates a new, empty project.
3. Choose the same Python version you used for the venv (3.13 or 3.12).
4. On the Web tab, fill in:

| Setting | Value |
|---|---|
| **Source code** | `/home/YOUR-USERNAME/Project-Idea-LabLend` |
| **Working directory** | `/home/YOUR-USERNAME/Project-Idea-LabLend` |
| **Virtualenv** | `/home/YOUR-USERNAME/Project-Idea-LabLend/venv` |

## 5. Edit the WSGI file (this is where the settings go)

On the Web tab, click the link next to **WSGI configuration file**. It looks like `/var/www/your-username_pythonanywhere_com_wsgi.py`. **Delete everything** in that file and paste:

```python
import os
import sys

path = '/home/YOUR-USERNAME/Project-Idea-LabLend'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ['DJANGO_SETTINGS_MODULE'] = 'lablend_project.settings'
os.environ['DJANGO_SECRET_KEY'] = 'PASTE-THE-SECRET-KEY-FROM-STEP-3'
os.environ['DJANGO_DEBUG'] = 'False'
os.environ['DJANGO_ALLOWED_HOSTS'] = 'YOUR-USERNAME.pythonanywhere.com'

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

Click **Save**.

> This file is stored only on PythonAnywhere. It is **not** part of the GitHub repo, so the secret key never ends up on GitHub. Never put the real key in `settings.py`.

## 6. Static files (CSS and JS)

On the Web tab, under **Static files**, add one entry:

| URL | Directory |
|---|---|
| `/static/` | `/home/YOUR-USERNAME/Project-Idea-LabLend/staticfiles` |

## 7. Go live

1. Under **Security**, turn on **Force HTTPS**.
2. Click the big green **Reload** button at the top of the Web tab.
3. Open `https://YOUR-USERNAME.pythonanywhere.com` and log in with the custodian account.

---

## Updating the site after pushing new code

In a Bash console:

```bash
cd ~/Project-Idea-LabLend
source venv/bin/activate
git pull
python manage.py migrate
python manage.py collectstatic --noinput
```

Then click **Reload** on the Web tab.

## Things to know about the free plan

- On the Web tab, click **"Run until 3 months from today"** at least once every 3 months, or the site gets switched off.
- If the site shows "Something went wrong", open the **Error log** link on the Web tab. The last lines show the actual Python error.
- **DisallowedHost error**: `DJANGO_ALLOWED_HOSTS` in the WSGI file doesn't exactly match your site address.
- **Page has no styling**: check the `/static/` mapping in step 6, run `collectstatic` again, then click **Reload**.
