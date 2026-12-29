"""Records receipts and finds the Singapore GST inside each total.

Money is kept in whole cents. Every amount is checked four times: by the form, by the
API, by calculate_gst_cents and by the database.
"""

import datetime as dt
import logging
import os
import re
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import ROUND_HALF_UP, Decimal
from functools import cache
from pathlib import Path
from typing import Annotated, Any

import psycopg2
from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel, Field, StringConstraints, field_validator

DATABASE_URL = os.getenv("DATABASE_URL", "")
PAGE = Path(__file__).with_name("page.html").read_text(encoding="utf-8")
PREVIEW = Path(__file__).with_name("preview.png")

log = logging.getLogger(__name__)


# --- The tax ---

# The first day of each GST rate, newest first. From "GST rates over the years" by IRAS,
# Singapore's tax office. TESTPLAN.md has the link.
GST_RATES = (
    (dt.date(2024, 1, 1), 9),
    (dt.date(2023, 1, 1), 8),
    (dt.date(2007, 7, 1), 7),
    (dt.date(2004, 1, 1), 5),
    (dt.date(2003, 1, 1), 4),
    (dt.date(1994, 4, 1), 3),
)


def gst_rate_on(day: dt.date) -> int:
    """Return the GST rate of this day, in percent."""
    for first_day, rate in GST_RATES:
        if day >= first_day:
            return rate
    raise ValueError("There was no GST before April 1, 1994")


def calculate_gst_cents(
    amount_cents: int, is_zero_rated: bool = False, rate: int = 9
) -> int:
    """Return the GST inside a total that already includes it.

    At 9% that is 9/109 of the total, not 9% of it. Half a cent rounds up.
    """
    if amount_cents < 0:
        raise ValueError("Amount cannot be negative")
    if is_zero_rated:
        return 0
    gst = Decimal(amount_cents) * rate / (100 + rate)
    return int(gst.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


# --- What comes in and goes out ---

MAX_CENTS = 2_147_483_647  # the largest whole number that the column can hold


class ReceiptIn(BaseModel):
    merchant: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=255,
            pattern=r"^[^\x00-\x1f\x7f]*$",  # no control characters
        ),
    ]
    date: dt.date
    amount_cents: int = Field(gt=0, le=MAX_CENTS, description="The total, GST included")
    is_zero_rated: bool = Field(
        default=False, description="Taxed at 0%, as exports are (GST Act, section 21)"
    )

    @field_validator("date")
    @classmethod
    def check_the_day(cls, day: dt.date) -> dt.date:
        gst_rate_on(day)  # refuses a day before there was any GST
        # Where the reader is, it can already be tomorrow.
        if day > dt.datetime.now(dt.UTC).date() + dt.timedelta(days=1):
            raise ValueError("This day is in the future")
        return day


class ReceiptOut(BaseModel):
    id: int
    merchant: str
    date: dt.date
    amount_cents: int
    gst_cents: int
    gst_rate: int
    is_sample: bool


class ReceiptList(BaseModel):
    count: int
    total_amount_cents: int
    total_gst_cents: int
    data: list[ReceiptOut]


# --- The database ---

SCHEMA = """
    CREATE TABLE IF NOT EXISTS receipts (
        id SERIAL PRIMARY KEY,
        merchant VARCHAR(255) NOT NULL,
        date DATE NOT NULL,
        amount_cents INTEGER NOT NULL CHECK (amount_cents > 0),
        gst_cents INTEGER NOT NULL DEFAULT 0 CHECK (gst_cents >= 0),
        created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
    );
    ALTER TABLE receipts ADD COLUMN IF NOT EXISTS
        gst_rate INTEGER NOT NULL DEFAULT 9 CHECK (gst_rate BETWEEN 0 AND 9);
    ALTER TABLE receipts ADD COLUMN IF NOT EXISTS visitor VARCHAR(32);
    CREATE INDEX IF NOT EXISTS ix_receipts_visitor ON receipts (visitor);
"""

SAMPLE = "sample"  # the "visitor" that owns the receipts everyone can see
SAMPLES = [
    # The same total on both sides of a change of rate: 8% and 9%
    ReceiptIn(merchant="Kopitiam", date="2023-12-31", amount_cents=2500),
    ReceiptIn(merchant="Kopitiam", date="2024-01-01", amount_cents=2500),
    ReceiptIn(merchant="FairPrice", date="2026-12-01", amount_cents=5450),
    ReceiptIn(merchant="7-Eleven", date="2026-12-04", amount_cents=380),
    ReceiptIn(
        merchant="Air ticket to Jakarta",
        date="2026-12-12",
        amount_cents=21840,
        is_zero_rated=True,
    ),
    ReceiptIn(merchant="Grab", date="2026-12-20", amount_cents=2180),
]


@contextmanager
def connect() -> Iterator[RealDictCursor]:
    """Save everything at the end, or nothing at all if something fails."""
    connection = psycopg2.connect(
        DATABASE_URL, cursor_factory=RealDictCursor, connect_timeout=10
    )
    try:
        with connection, connection.cursor() as cursor:
            yield cursor
    finally:
        connection.close()


@cache  # once for each start of the app
def prepare_database() -> None:
    """Bring the table up to date, add the samples, and drop what is a week old."""
    with connect() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(9109)")  # one at a time
        cursor.execute(SCHEMA)
        cursor.execute(
            "DELETE FROM receipts WHERE visitor IS DISTINCT FROM %s"
            " AND created_at < now() - interval '7 days'",
            (SAMPLE,),
        )
        cursor.execute("SELECT 1 FROM receipts WHERE visitor = %s LIMIT 1", (SAMPLE,))
        if cursor.fetchone() is None:
            for receipt in SAMPLES:
                save(cursor, receipt, SAMPLE)


@contextmanager
def database() -> Iterator[RealDictCursor]:
    prepare_database()
    with connect() as cursor:
        yield cursor


def save(cursor: RealDictCursor, receipt: ReceiptIn, visitor: str) -> dict[str, Any]:
    rate = 0 if receipt.is_zero_rated else gst_rate_on(receipt.date)
    gst = calculate_gst_cents(receipt.amount_cents, receipt.is_zero_rated, rate)
    # The values travel apart from the SQL, so nothing in them can run as a command.
    cursor.execute(
        """
        INSERT INTO receipts
            (merchant, date, amount_cents, gst_cents, gst_rate, visitor)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING *, visitor = %s AS is_sample
        """,
        (
            receipt.merchant,
            receipt.date,
            receipt.amount_cents,
            gst,
            rate,
            visitor,
            SAMPLE,
        ),
    )
    return cursor.fetchone()


# --- Who is asking ---


def find_visitor(request: Request, response: Response) -> str:
    """Return the random id of this browser, and give it one on its first visit.

    There is no sign-in. The id keeps visitors apart: each one sees the samples and
    their own receipts, and can delete only their own.
    """
    visitor = request.cookies.get("ledger_visitor", "")
    if not re.fullmatch("[0-9a-f]{32}", visitor):
        visitor = secrets.token_hex(16)
        response.set_cookie(
            "ledger_visitor",
            visitor,
            max_age=7 * 24 * 60 * 60,
            httponly=True,
            samesite="lax",
            secure="VERCEL" in os.environ,  # the live site has https
        )
    return visitor


Visitor = Annotated[str, Depends(find_visitor)]


# --- The API ---

app = FastAPI(title="Singapore GST Ledger")


@app.exception_handler(psycopg2.Error)
def answer_database_error(request: Request, error: psycopg2.Error) -> JSONResponse:
    """The log gets the reason. The visitor does not, because it can name the server."""
    log.error("The database failed", exc_info=error)
    detail = "The database does not answer. Please try again in a minute."
    return JSONResponse({"detail": detail}, 503)


@app.post("/receipts", status_code=201, response_model=ReceiptOut)
def add_receipt(receipt: ReceiptIn, visitor: Visitor) -> dict[str, Any]:
    """Save a receipt, with the GST rate of its day."""
    with database() as cursor:
        return save(cursor, receipt, visitor)


@app.get("/receipts", response_model=ReceiptList)
def list_receipts(
    visitor: Visitor,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, Any]:
    """The samples and your own receipts, newest first. The totals count all of them."""
    mine = (visitor, SAMPLE)
    with database() as cursor:
        cursor.execute(
            """
            SELECT COUNT(*) AS count,
                   COALESCE(SUM(amount_cents), 0) AS total_amount_cents,
                   COALESCE(SUM(gst_cents), 0) AS total_gst_cents
            FROM receipts WHERE visitor IN %s
            """,
            (mine,),
        )
        totals = cursor.fetchone()
        cursor.execute(
            """
            SELECT *, visitor = %s AS is_sample FROM receipts WHERE visitor IN %s
            ORDER BY id DESC LIMIT %s OFFSET %s
            """,
            (SAMPLE, mine, limit, offset),
        )
        return totals | {"data": cursor.fetchall()}


@app.delete("/receipts")
def delete_my_receipts(visitor: Visitor) -> dict[str, int]:
    """Delete the receipts that you added. The samples stay."""
    with database() as cursor:
        cursor.execute("DELETE FROM receipts WHERE visitor = %s", (visitor,))
        return {"deleted": cursor.rowcount}


@app.get("/health")
def health(response: Response) -> dict[str, bool]:
    """Ask the database something, so that the answer is true."""
    try:
        with database() as cursor:
            cursor.execute("SELECT 1")
        is_up = True
    except psycopg2.Error:
        is_up = False
        response.status_code = 503
    return {"ok": is_up, "database_connected": is_up}


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def show_page() -> str:
    return PAGE


@app.get("/preview.png", include_in_schema=False)
def show_preview() -> FileResponse:
    """The picture that LinkedIn, Slack and others show next to a link to the page."""
    return FileResponse(PREVIEW)
