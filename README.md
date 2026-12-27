# Singapore GST Ledger

[![Tests](https://github.com/clmpnn/receipts/actions/workflows/test.yml/badge.svg)](https://github.com/clmpnn/receipts/actions/workflows/test.yml)

A small web app that records receipts and works out the 9% Singapore GST
inside each total, exact to the cent.

- Live app: https://receipts-sigma-five.vercel.app
- Test plan: [TESTPLAN.md](TESTPLAN.md)

## What it does

- Saves a receipt: merchant, date, total, and whether it is zero-rated.
- Finds the GST inside a tax-inclusive total: total x 9 / 109, rounded half up.
- Shows the number of receipts, total spend and total GST on one page.

## How it is built

- Python and FastAPI for the API and the page
- PostgreSQL on Neon, with CHECK constraints on every amount
- 11 pytest unit tests, run by GitHub Actions on every push
- Hosted on Vercel, with a Dockerfile to run it anywhere

## Run it on your machine

You need Python 3.11 or newer and a PostgreSQL database.

    git clone https://github.com/clmpnn/receipts.git
    cd receipts
    pip install -r requirements.txt
    export DATABASE_URL=postgresql://user:password@localhost:5432/receipts
    uvicorn main:app --reload

Open http://localhost:8000. In PowerShell, set the address with
$env:DATABASE_URL = "postgresql://..." instead of export.

Run the tests with: pytest

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | /receipts | Lists receipts and totals (limit, offset) |
| POST | /receipts | Adds a receipt |
| DELETE | /receipts | Deletes every receipt |
| GET | /health | Says whether a database address is set |

## Known limits

- There is no login. This is a demo, so do not enter real receipts.
- The page shows the newest 100 receipts. The totals count all of them.
