"""The API and the database behind it."""

import datetime as dt
import logging

import psycopg2
import pytest

import main

LUNCH = {"merchant": "Maxwell Food Centre", "date": "2026-12-24", "amount_cents": 2500}


def add(visitor, **changes):
    response = visitor.post("/receipts", json=LUNCH | changes)
    assert response.status_code == 201, response.text
    return response.json()


def own(visitor):
    """The receipts this visitor added, without the samples."""
    data = visitor.get("/receipts").json()["data"]
    return [receipt for receipt in data if not receipt["is_sample"]]


# --- Saving ---


def test_a_receipt_is_saved_with_its_tax(visitor):
    receipt = add(visitor)

    assert receipt == LUNCH | {
        "id": receipt["id"],
        "gst_cents": 206,
        "gst_rate": 9,
        "is_sample": False,
    }
    assert own(visitor) == [receipt]


@pytest.mark.parametrize(
    ("day", "rate", "gst"),
    [("2022-12-31", 7, 164), ("2023-12-31", 8, 185), ("2024-01-01", 9, 206)],
)
def test_the_day_on_the_receipt_decides_the_rate(visitor, day, rate, gst):
    receipt = add(visitor, date=day)

    assert (receipt["gst_rate"], receipt["gst_cents"]) == (rate, gst)


def test_a_zero_rated_receipt_holds_no_tax(visitor):
    receipt = add(visitor, is_zero_rated=True)

    assert (receipt["gst_rate"], receipt["gst_cents"]) == (0, 0)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("merchant", ""),
        ("merchant", "   "),
        ("merchant", "x" * 256),
        ("merchant", "two\nlines"),
        ("merchant", "\x00"),
        ("merchant", None),
        ("amount_cents", 0),
        ("amount_cents", -1),
        ("amount_cents", 2_147_483_648),
        ("amount_cents", 25.5),
        ("amount_cents", "a lot"),
        ("date", "1994-03-31"),
        ("date", "2026-02-30"),
        ("date", "yesterday"),
        ("date", (dt.date.today() + dt.timedelta(days=3)).isoformat()),
    ],
)
def test_bad_input_is_refused_by_name_and_nothing_is_saved(visitor, field, value):
    response = visitor.post("/receipts", json=LUNCH | {field: value})

    assert response.status_code == 422
    assert [problem["loc"][-1] for problem in response.json()["detail"]] == [field]
    assert own(visitor) == []


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("merchant", "x" * 255),
        ("merchant", "老巴刹 Lau Pa Sat"),
        ("amount_cents", 1),
        ("amount_cents", 2_147_483_647),
        ("date", "1994-04-01"),
        ("date", dt.date.today().isoformat()),
    ],
)
def test_the_last_values_that_are_still_fine(visitor, field, value):
    assert add(visitor, **{field: value})[field] == value


def test_spaces_around_the_merchant_are_dropped(visitor):
    assert add(visitor, merchant="  Grab ")["merchant"] == "Grab"


def test_sql_in_a_name_is_only_text(visitor):
    attack = "'); DROP TABLE receipts; --"

    assert add(visitor, merchant=attack)["merchant"] == attack
    assert len(own(visitor)) == 1


# --- Reading ---


def test_the_totals_add_up_to_the_cent(visitor):
    add(visitor, amount_cents=1090)
    ledger = visitor.get("/receipts").json()

    assert ledger["count"] == len(ledger["data"]) == len(main.SAMPLES) + 1
    for total, part in [
        ("total_amount_cents", "amount_cents"),
        ("total_gst_cents", "gst_cents"),
    ]:
        assert ledger[total] == sum(receipt[part] for receipt in ledger["data"])


def test_the_list_comes_in_pages_and_the_totals_count_everything(visitor):
    everything = visitor.get("/receipts").json()
    page = visitor.get("/receipts?limit=2&offset=1").json()

    assert page["data"] == everything["data"][1:3]
    assert page["count"] == everything["count"]
    assert page["total_gst_cents"] == everything["total_gst_cents"]


@pytest.mark.parametrize("query", ["limit=0", "limit=501", "offset=-1", "limit=all"])
def test_a_page_that_cannot_exist_is_refused(visitor, query):
    assert visitor.get(f"/receipts?{query}").status_code == 422


# --- Visitors ---


def test_visitors_see_the_samples_but_not_each_other(new_visitor):
    ana, ben = new_visitor(), new_visitor()
    add(ana)

    assert len(own(ana)) == 1
    assert own(ben) == []
    assert ben.get("/receipts").json()["count"] == len(main.SAMPLES)


def test_visitors_delete_only_what_they_added(new_visitor):
    ana, ben = new_visitor(), new_visitor()
    add(ana)
    add(ben)

    assert ben.delete("/receipts").json() == {"deleted": 1}
    assert own(ben) == []
    assert len(own(ana)) == 1
    assert ben.get("/receipts").json()["count"] == len(main.SAMPLES)


def test_nobody_can_pose_as_the_owner_of_the_samples(new_visitor):
    thief = new_visitor()
    thief.cookies.set("ledger_visitor", main.SAMPLE)

    assert thief.delete("/receipts").json() == {"deleted": 0}
    assert thief.get("/receipts").json()["count"] == len(main.SAMPLES)


def test_the_answer_does_not_give_away_the_id_of_the_visitor(visitor):
    assert "visitor" not in add(visitor)


# --- The database ---


def test_the_samples_are_added_once(visitor):
    visitor.get("/receipts")
    main.prepare_database.cache_clear()  # as after a restart

    assert visitor.get("/receipts").json()["count"] == len(main.SAMPLES)


def test_receipts_of_visitors_are_gone_after_a_week(visitor):
    old, new = add(visitor), add(visitor)
    with main.connect() as cursor:
        cursor.execute(
            "UPDATE receipts SET created_at = now() - interval '8 days'"
            " WHERE id = %s OR visitor = 'sample'",
            (old["id"],),
        )
    main.prepare_database.cache_clear()

    assert own(visitor) == [new]
    assert visitor.get("/receipts").json()["count"] == len(main.SAMPLES) + 1


def test_a_table_from_the_first_version_is_brought_up_to_date(visitor):
    """The live table is older than the columns gst_rate and visitor."""
    with main.connect() as cursor:
        cursor.execute(main.SCHEMA.split("ALTER TABLE")[0])
        cursor.execute(
            "INSERT INTO receipts (merchant, date, amount_cents, gst_cents)"
            " VALUES ('An old receipt', '2026-09-24', 1090, 90)"
        )

    assert visitor.get("/receipts").json()["count"] == len(main.SAMPLES)


@pytest.mark.parametrize(
    ("column", "value"), [("amount_cents", 0), ("gst_cents", -1), ("gst_rate", 10)]
)
def test_the_database_refuses_what_the_app_would_never_send(visitor, column, value):
    row = {"amount_cents": 1090, "gst_cents": 90, "gst_rate": 9} | {column: value}
    visitor.get("/receipts")  # creates the table

    with pytest.raises(psycopg2.errors.CheckViolation), main.connect() as cursor:
        cursor.execute(
            "INSERT INTO receipts (merchant, date, amount_cents, gst_cents, gst_rate)"
            " VALUES ('Test', '2026-12-24', %(amount_cents)s, %(gst_cents)s,"
            " %(gst_rate)s)",
            row,
        )


# --- When the database is gone ---


@pytest.fixture
def broken(visitor, monkeypatch):
    """A visitor who comes while the database cannot be reached."""
    monkeypatch.setattr(main, "DATABASE_URL", "postgresql://me:secret@127.0.0.1:1/db")
    return visitor


def test_health_asks_the_database(visitor):
    response = visitor.get("/health")

    assert response.status_code == 200
    assert response.json() == {"ok": True, "database_connected": True}


def test_health_admits_that_the_database_is_gone(broken):
    response = broken.get("/health")

    assert response.status_code == 503
    assert response.json() == {"ok": False, "database_connected": False}


def test_the_reason_goes_to_the_log_and_not_to_the_visitor(broken, caplog):
    with caplog.at_level(logging.ERROR):
        response = broken.post("/receipts", json=LUNCH)

    assert response.status_code == 503
    assert response.json() == {
        "detail": "The database does not answer. Please try again in a minute."
    }
    assert "127.0.0.1" in caplog.text
