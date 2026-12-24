# NOTICE & Provenance

- **Project:** Xinocks Marketplace (`xinocks`)
- **Author / Copyright Holder:** Cyrus Sifa (`@Martialzii`)
- **License:** Proprietary — All Rights Reserved (see `LICENSE`)

## Third-Party Dependencies
Declared in `requirements.txt`:
- **Django** — BSD-3-Clause License
- **django-environ** — MIT License

Standard library modules (`urllib`, `hmac`, `base64`, `json`, `re`, `datetime`, `logging`) are used for the Safaricom Daraja M-Pesa client.

## Data & Privacy Declaration
- Contains no production user records, real payment credentials, or scraped third-party datasets.
- All runtime secrets are loaded from environment variables (`.env`, gitignored; template in `.env.example`).
- Local SQLite databases (`*.sqlite3`) are excluded from version control via `.gitignore`.
