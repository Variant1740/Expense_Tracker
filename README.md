# 💸 Expense Tracker API

A fully authenticated REST API for tracking personal expenses, built with **FastAPI** and **Python**.
Users can register, log in, add expenses, view spending summaries, and generate a visual pie chart — all secured with JWT authentication.

---

## 🚀 Features

- **JWT Authentication** — Register and login to receive a secure Bearer token. All expense routes are protected.
- **Add & View Expenses** — Log expenses with category, amount, date, and description.
- **Total Spending Summary** — Get the sum of all your expenses instantly.
- **Pie Chart Visualization** — Generate a PNG pie chart breaking down spending by category.
- **Data Validation** — All inputs are strictly validated using Pydantic before touching the database.
- **Persistent Storage** — User accounts stored in SQLite via SQLModel. Expenses persisted in JSON.
- **Structured Logging** — Rotating log files and colorful terminal output via Loguru.
- **Auto-generated API Docs** — Interactive Swagger UI available at `/docs` out of the box.

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| FastAPI | Web framework and API routing |
| SQLModel | User database (SQLite ORM) |
| Pydantic | Request/response validation |
| python-jose | JWT token creation and verification |
| passlib + bcrypt | Secure password hashing |
| Matplotlib | Pie chart generation |
| Loguru | Logging with rotation and compression |
| Uvicorn | ASGI server |

---

## 📁 Project Structure

```
expense_tracker/
├── app/
│   ├── api/
│   │   └── auth_routes.py     # POST /auth/register and POST /auth/login
│   ├── db/
│   │   └── database.py        # SQLite engine and session dependency
│   ├── models/
│   │   ├── expense.py         # Pydantic expense model
│   │   ├── user.py            # SQLModel user table
│   │   └── schemas.py         # Request/response schemas
│   ├── services/
│   │   └── tracker.py         # Core expense business logic
│   └── utils/
│       ├── auth.py            # JWT and password utilities + route guard
│       └── logger.py          # Loguru logger configuration
├── data/                      # Auto-created: SQLite DB + expenses JSON
├── logs/                      # Auto-created: rotating log files
├── main.py                    # FastAPI app entry point
├── requirements.txt
└── README.md
```

---

## ⚙️ Setup & Installation

### Requirements
- Python 3.10+

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/YOUR_USERNAME/expense_tracker.git
cd expense_tracker

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
uvicorn main:app --reload
```

Then open your browser at:
**http://127.0.0.1:8000/docs**

---

## 🔐 How Authentication Works

This API uses **JWT Bearer tokens** following the OAuth2 standard.

1. **Register** — `POST /auth/register` with your email and password
2. **Login** — `POST /auth/login` to receive your access token
3. **Authorize** — Click the 🔒 button in Swagger UI and paste your token
4. **Use the API** — All expense endpoints are now unlocked

Passwords are hashed with **bcrypt** and never stored in plain text.
Tokens expire after **30 minutes** for security.

---

## 📌 API Endpoints

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| POST | `/auth/register` | ❌ | Create a new account |
| POST | `/auth/login` | ❌ | Login and get JWT token |
| POST | `/expenses` | ✅ | Add a new expense |
| GET | `/expenses` | ✅ | List all expenses |
| GET | `/expenses/total` | ✅ | Get total amount spent |
| GET | `/expenses/chart` | ✅ | Download spending pie chart (PNG) |

---

## 📊 Example: Pie Chart Output

The `/expenses/chart` endpoint streams a PNG image directly — no file saved to disk.
Spending is grouped by category and rendered using Matplotlib.

---

## 🔒 Security Notes

- Passwords are hashed with **bcrypt** (industry standard, intentionally slow to resist brute force)
- JWT tokens are signed with **HS256** (HMAC-SHA256)
- Invalid login attempts return a generic error — email enumeration is prevented by design
- Deactivated accounts are rejected at both login and token validation

---

## 📝 Environment Note

Before deploying to production, replace the `SECRET_KEY` in `app/utils/auth.py`:

```bash
# Generate a secure key
openssl rand -hex 32
```

```python
SECRET_KEY = "paste-your-generated-key-here"
```

---

## 👤 Author

Built by **Variant1740** — Python & FastAPI developer.
