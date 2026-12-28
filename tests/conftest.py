"""What the tests share.

The tests of the API and of the page need a real PostgreSQL, because part of the rules
lives there. They use the server from DATABASE_URL, but never the app's own data: they
drop and create a second database called <name>_test.
"""

import os
import socket
import threading
import time
from collections.abc import Callable, Iterator
from urllib.parse import urlsplit, urlunsplit

import psycopg2
import pytest

LOCAL = "postgresql://receipts:receipts@localhost:5434/receipts"  # docker-compose.yml
app_database = urlsplit(os.environ.get("DATABASE_URL") or LOCAL)
name = f"{app_database.path.lstrip('/')}_test"
TEST_DATABASE = urlunsplit(app_database._replace(path=f"/{name}"))

# The app reads the address when it is imported, so this line comes first.
os.environ["DATABASE_URL"] = TEST_DATABASE

import uvicorn  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402


@pytest.fixture(scope="session")
def fresh_database() -> None:
    try:
        server = psycopg2.connect(urlunsplit(app_database))
    except psycopg2.OperationalError as error:
        pytest.exit(
            "These tests need PostgreSQL. Start it with: docker compose up -d --wait\n"
            f"Without it, you can run: pytest tests/test_gst.py\n\n{error}",
            returncode=1,
        )
    server.autocommit = True
    with server.cursor() as cursor:
        cursor.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        cursor.execute(f'CREATE DATABASE "{name}"')
    server.close()


@pytest.fixture
def ledger(fresh_database: None) -> None:
    """An empty table, so that every test starts with the samples and nothing else."""
    with main.connect() as cursor:
        cursor.execute("DROP TABLE IF EXISTS receipts")
    main.prepare_database.cache_clear()


@pytest.fixture
def new_visitor(ledger: None) -> Callable[[], TestClient]:
    """Every client has its own cookies, like a browser of its own."""
    return lambda: TestClient(main.app)


@pytest.fixture
def visitor(new_visitor: Callable[[], TestClient]) -> TestClient:
    return new_visitor()


@pytest.fixture(scope="session")
def site(fresh_database: None) -> Iterator[str]:
    """The app on a real port, for a real browser."""
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(main.app, port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.should_exit = True
    thread.join()
