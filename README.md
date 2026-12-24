# Nova Dev Card

Dynamic Neofetch-style GitHub profile card SaaS. Converts a GitHub avatar into ASCII art, pulls live profile stats, and generates a self-updating SVG card.

Part of Nova Labs: https://novanest-group.vercel.app (Services -> Tech -> Projects)

## Features
- ASCII avatar + live GitHub stats in an SVG card
- Themes: Dark, Light, Tokyo Night, Matrix
- Free tier with watermark; Pro removes watermark and unlocks themes
- One-click Install Auto-Update to My GitHub:
  - creates/updates README.md block
  - adds .github/workflows/devcard.yml
  - commits initial devcard.svg
  - daily GitHub Actions job refreshes the card
- Manual PostBank deposit flow with screenshot upload and admin approval
- Admin panel at /admin/login with rate limiting

## Tech stack
- FastAPI + Uvicorn
- SQLAlchemy + SQLite/Postgres
- Pillow + custom SVG generator
- GitHub OAuth + GitHub REST API
- Vanilla HTML/CSS/JS frontend

## Local setup (Termux)
pkg install python python-pillow python-cryptography git -y
pip install -r requirements.txt
cp .env.example .env
# fill real values in .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000

## Environment variables
See .env.example. Never commit .env.

## Payment
Manual PostBank deposit. Users upload a bank slip and transaction reference; admin approves and activates Pro for 1 year.

## Security notes
- Rotate any GitHub token or OAuth secret that has been exposed.
- Generate SECRET_KEY and TOKEN_ENCRYPTION_KEY with strong random values.
- Keep .env, nova.db, and uploads/ out of Git.
