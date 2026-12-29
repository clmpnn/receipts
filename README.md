# Singapore GST Ledger

[![Tests](https://github.com/clmpnn/receipts/actions/workflows/test.yml/badge.svg)](https://github.com/clmpnn/receipts/actions/workflows/test.yml)

Shop prices in Singapore already include a sales tax, called GST. This small web app
takes the total of a receipt and finds the tax inside it, exact to the cent.

**Live app:** https://receipts-sigma-five.vercel.app (no sign-up, and only you see what
you add)

<img src="screenshots/ledger.png" width="800" alt="The ledger: a form for a receipt on the left. On the right, seven receipts with their total, the GST rate and the tax inside. A receipt of $25.00 holds $1.85 of tax on December 31, 2023, and $2.06 a day later.">

I built it to practice testing, so the most interesting parts are around the app:

- [The test plan](TESTPLAN.md) links 15 requirements to the tests that prove them.
- [Seven bug reports](qa/bug-reports) describe real bugs of the first version, from code
  that ran in a visitor's browser to a wrong tax for 2023.
- [A script breaks the tax formula on purpose](qa/mutation_check.py), to see if the tests
  notice. They do, eight times out of eight.

## The calculation

At 9%, a price of $109 is $100 plus $9 of tax. So the tax is 9/109 of the total, not 9% of
it. For $25.00:

    2500 cents × 9 ÷ 109 = 206.42 cents, so $2.06

The date on the receipt decides the rate, because GST was 8% in 2023 and 9% from 2024 on.

## Decisions

- **Money is kept in whole cents.** Computers store most decimals only roughly, and small
  errors add up.
- **Every amount is checked four times:** in the form, in the API, in the calculation and
  in the database. Each check covers a different way in.
- **There is no sign-in, but there are borders.** Each browser gets a random id in a
  cookie. It sees the samples and its own receipts, and can delete only its own.
- **An error tells the visitor what to do, and the log why it happened.** The two are kept
  apart, because the reason can include the address of the database.

## Run it on your machine

You need Python 3.11 or newer, and Docker for PostgreSQL.

```bash
git clone https://github.com/clmpnn/receipts.git
cd receipts
docker compose up -d --wait        # start PostgreSQL
python3 -m venv .venv              # Windows: python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql://receipts:receipts@localhost:5434/receipts
uvicorn main:app --reload
```

In PowerShell, set the address with
`$env:DATABASE_URL = "postgresql://receipts:receipts@localhost:5434/receipts"`.
Then open <http://localhost:8000>.

## Run the tests

```bash
playwright install chromium        # once, for the tests of the page
pytest
python qa/mutation_check.py
```

`pytest tests/test_gst.py` checks the tax alone and needs no database. The others drop
and create their own one, `receipts_test`, and never touch your data.

## API

| Method | Path | What it does |
| --- | --- | --- |
| GET | `/receipts` | Lists the samples and your own receipts, with the totals (`limit`, `offset`) |
| POST | `/receipts` | Saves a receipt, with the GST rate of its day |
| DELETE | `/receipts` | Deletes the receipts that you added |
| GET | `/health` | Asks the database whether it answers |

The live app describes them in detail at [/docs](https://receipts-sigma-five.vercel.app/docs).

## What is where

| Path | What it holds |
| --- | --- |
| `main.py` | The app: the tax, the database and the API |
| `page.html` | The page |
| `preview.png` | The picture next to a link to the page, for example on LinkedIn |
| `tests/` | The tests of the tax, the API and the page |
| `qa/` | The bug reports and the script that breaks the formula |
| `Dockerfile` | Packs the app, so that it runs anywhere. The live app does not need it. |
| `terraform/` | An exercise: it creates an empty schema in the same database |

## Known limits

- It is a demo. Receipts are deleted after a week, so do not enter real ones.
- The page shows the newest 100 receipts. The totals count all of them.
- A sale that started before a change of rate and ended after it follows special rules.
  The app does not know them.
