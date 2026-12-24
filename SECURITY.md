# Security Policy

## Reporting a Vulnerability
Please report security issues privately through GitHub (@Martialzii) rather than opening a public issue containing exploit details or credentials.

## Security Design Notes
- All secrets (`SECRET_KEY`, Daraja credentials, `MPESA_CALLBACK_TOKEN`) are read from environment variables and never committed.
- Subscription price (`MPESA_PRICE_KES`) is fixed server-side and never accepted from client requests.
- `subscribe/success/` is display-only; premium access is granted only after a callback matching `MPESA_CALLBACK_TOKEN` is independently confirmed via Safaricom STK Push Query and amount matching.
- Never commit `.env` or `db.sqlite3`.
