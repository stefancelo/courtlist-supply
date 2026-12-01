# CourtList

CourtList is a Django web app for the Euroleague community. Fans predict the results of each round and talk about the games in a live round chat. CourtList staff also get two work tools: **Tasks** (a task list and Kanban board for game-day jobs) and **CourtList Supply** (a staff-only shop for match-day equipment, with orders, ratings and recommendations). Admins manage everything from an in-site admin panel.

Final project for ITC 4214 Internet Programming.

**Live site:** https://stefancelo.pythonanywhere.com

## Who can do what

| Role | How you get it | What you can do |

| Visitor | Not logged in | Home, About, Contact, and the Gameweek page (read the predictions and the chat) |

| Fan | Register on the site | Vote on each game, post in the round chat, personal dashboard and profile |

| CourtList staff | An admin adds the account to the "CourtList staff" group | Adds Tasks and the Supply shop (search, filters, cart, orders, reorder, ratings, recommendations) |

| Admin | Superuser | Everything, plus the admin panel: items, categories, brands, users and roles, chat moderation, and analytics |

Staff can buy from the shop but can't change products or prices - only admins can.

## Features

**Public site and Gameweek**
- Responsive pages with light and dark mode (remembered per browser)
- Contact form saved to the database
- Gameweek: the round's games grouped by day, a countdown to the next tip-off, and a vote split bar for each game
- Predictions saved with fetch, so the vote bar updates without a reload
- Live round chat: messages tagged with a game or "General", new messages fetched every 5 seconds, Enter to send, and a chat rules pop-up before a fan's first message

**Accounts**
- Registration, login and logout, with a password show/hide button
- Profile with a favourite Euroleague club and a phone number with country code
- A personal dashboard per role (predictions and chat messages for everyone; tasks, recommendations, recently viewed items, orders and ratings for staff)
- Deactivated accounts see a clear message when they try to log in

**Tasks (staff)**
- The midterm task manager rebuilt in Django: add, edit, delete and complete tasks, each staff member seeing only their own
- Search, status and priority filters, and sorting, all updating the list without a reload
- Edit a task inside the list, with errors shown in place
- Kanban board with drag and drop between To do, In progress and Completed, saved with fetch; each card also has a "Move to" dropdown for phones
- Summary counters, overdue badges, and a tasks card on the dashboard

**CourtList Supply shop (staff)**
- Catalogue with categories and sub-categories, brands, sizes and photos
- Category sidebar, search, filters (price range, brand, colour, size) and sorting
- Session cart with instant quantity updates, checkout that checks stock inside a database transaction, order history and one-click reorder
- Star ratings and reviews, only from staff who have bought the item
- "Recommended for you", based on each user's views, orders and ratings

**Admin panel**
- Add, edit and delete items, categories and brands
- Users list: make staff, make fan, deactivate and reactivate
- Delete chat messages that breach the rules
- Analytics dashboard with Chart.js: orders and revenue per day, best sellers, top-rated items, most viewed categories and most searched terms, filtered by date range and category

**Everywhere**
- Every page works without JavaScript; JavaScript only makes it faster (progressive enhancement)
- No horizontal scrolling on phones
- Lighthouse (mobile): Accessibility, Best Practices and SEO 100, Performance 95 to 97

## Tech stack

- Python 3.12+, Django 5.2
- SQLite
- Bootstrap 5.3 and Bootstrap Icons (CDN), Chart.js 4.4 (CDN)
- Vanilla JavaScript (`querySelector`, `addEventListener`, `fetch`)
- python-dotenv for settings, Pillow for the product photos
- Hosted on PythonAnywhere

## Project structure

| Folder | What's in it |

| `config/` | Settings, the main URL list, WSGI |

| `core/` | Home, About and Contact pages, and the shared form helpers |

| `accounts/` | Custom user model, registration, login, profile, dashboard, and the role checks (`roles.py`) |

| `gameweek/` | Teams, fixtures, predictions and the round chat |

| `tasks/` | Staff tasks: list, inline editing, filters and the Kanban board |

| `catalogue/` | Shop: categories, brands, items, search, ratings and the recommender |

| `orders/` | Cart, checkout, orders and reorder |

| `panel/` | The admin panel and analytics |

| `templates/` | `base.html`, shared partials (navbar, footer, form fields, messages) and each app's pages |

| `static/` | `css/style.css`, one JavaScript file per feature in `js/`, and the logos in `img/` |

Each app has its own `urls.py` with an `app_name`, and every link is written with `{% url 'app:name' %}`.

## Running it

Python 3.12 or newer.

**1. Get the code and create a virtual environment** (Windows, PowerShell):
```
git clone https://github.com/<your-username>/courtlist-supply.git
cd courtlist-supply
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

```
On macOS or Linux, activate it with `source .venv/bin/activate`.

**2. Create the settings file.** Copy `.env.example` to `.env` and fill it in:

| Setting | Meaning |

| `SECRET_KEY` | A long random string. Made with `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"` |

| `DEBUG` | `True` on your computer, `False` on a live server |

| `ALLOWED_HOSTS` | `127.0.0.1,localhost` on your computer |

| `DEMO_PASSWORD` | The password the demo accounts get |

| `CSRF_TRUSTED_ORIGINS` | Empty on your computer; the site's https address on a live server |

| `SECURE_SITE` | `False` on your computer; `True` on a live HTTPS server (turns on the secure cookie, HTTPS redirect and HSTS settings) |

**3. Create the database and the demo data.** Run these in this order, because each one uses data from the one before:
```powershell
python manage.py migrate
python manage.py seed_teams       # the 20 Euroleague clubs
python manage.py seed_demo        # shop categories, brands, sizes and 24 items with photos
python manage.py seed_users       # the staff group and the 3 demo accounts
python manage.py seed_activity    # 30 days of demo orders, ratings, views and searches
python manage.py seed_fixtures    # one round of games with demo predictions and chat messages
python manage.py seed_tasks       # demo tasks for demo_staff and demo_admin
```
Every seed command can be run again safely: it updates or replaces its own data instead of duplicating it. `seed_activity`, `seed_fixtures` and `seed_tasks` use dates relative to today, so rerun them before a demo.

**4. Start the server:**
```powershell
python manage.py runserver
```
Then open http://127.0.0.1:8000.

## Demo accounts

All three use the password set in `DEMO_PASSWORD`.

| Username | Role |
|---|---|
| `demo_admin` | Admin |
| `demo_staff` | CourtList staff |
| `demo_fan` | Fan |

## Tests

```powershell
python manage.py test
```
51 tests cover the role rules (who can open which page), the forms' validation, the cart and checkout, ratings, predictions, the chat, the admin panel, tasks and the Kanban moves.

## Deployment (PythonAnywhere)

The live site runs on PythonAnywhere with `DEBUG=False` and `SECURE_SITE=True`. To deploy a new version, in a Bash console:
```bash
cd ~/courtlist-supply
source .venv/bin/activate
git pull
python manage.py migrate
python manage.py collectstatic --noinput
```
Then, **Reload** on the Web tab. `python manage.py check --deploy` reports only `security.W021` (HSTS preload), which can't be enabled because the `pythonanywhere.com` domain doesn't allow to submit to the browsers' preload list.