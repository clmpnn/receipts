# BUG-006 A huge total answers with an error message from the database

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | Medium. Nothing wrong is saved, but the visitor sees how the inside of the app works, and the log fills with errors that are none. |
| **How often** | Every time the total is $21,474,836.48 or more |
| **Where** | `POST /receipts` |
| **Environment** | curl 8 |
| **Fixed** | December 28, 2026. `test_bad_input_is_refused_by_name_and_nothing_is_saved` and `test_the_reason_goes_to_the_log_and_not_to_the_visitor` in `tests/test_api.py` |

## Steps

1. Send a receipt with `"amount_cents": 2147483648`.

## Expected

A 422 that says the amount is too large. The visitor made a mistake, not the server.

## Actual

```text
500 Internal Server Error
{"detail": "Database insert error: integer out of range\n"}
```

## Cause

The column holds whole numbers up to 2,147,483,647, and nothing checked that before the
database did. Every database error was then passed on to the visitor word for word. When
the database cannot be reached, that text can include the address of the server.

## Check after the fix

2147483647 is saved. 2147483648 gets a 422. With the database stopped, the answer is a 503
with one plain sentence, and the reason is only in the log.
