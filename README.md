# Xinocks Marketplace

Xinocks Marketplace is a Django subscription marketplace with product browsing, user authentication, and server-verified M-Pesa (Safaricom Daraja STK Push) payments.

## Features
- Product listing and detail pages
- User signup, login, and logout
- Server-priced **Go Premium** checkout (`/subscribe/`) using M-Pesa STK Push
- Verified callback flow (`/mpesa/callback/<token>/`) that confirms payment status via Daraja STK Push Query and exact amount before activating `is_premium`
- Display-only success page (`/subscribe/success/`) — never grants premium on its own
- Polling endpoint (`/mpesa/status/<payment_id>/`) scoped strictly to the owning user
- Admin management for categories, products, subscription plans, and payments

## Tech Stack
- Python 3.13+
- Django 6.x + `django-environ`
- SQLite (default development database)
- Safaricom Daraja API (M-Pesa Express / STK Push)

## Local Setup
1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your local values (never commit `.env`):
   ```bash
   cp .env.example .env
   ```
   For sandbox callback testing on localhost, expose port `8000` with HTTPS (e.g. `ngrok http 8000`) and set `MPESA_CALLBACK_BASE_URL` to the HTTPS tunnel URL.
4. Apply migrations and create an admin user:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
5. Run the development server:
   ```bash
   python manage.py runserver
   ```

## Tests & Checks
```bash
python manage.py check
python manage.py test market
```

## License & Security
- Proprietary — All Rights Reserved. See [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [SECURITY.md](SECURITY.md).
- Keep `.env` and `db.sqlite3` out of version control.
