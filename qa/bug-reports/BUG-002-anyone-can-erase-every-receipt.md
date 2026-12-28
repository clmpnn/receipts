# BUG-002 Anyone can erase the receipts of everybody

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | Critical. One click deletes all data for all visitors, and there is no undo. |
| **How often** | Every time |
| **Where** | The button **Clear All**, and `DELETE /receipts` |
| **Environment** | Chromium 159, two separate browser sessions |
| **Fixed** | December 28, 2026. `test_visitors_delete_only_what_they_added` in `tests/test_api.py` |

## Steps

1. Add a receipt.
2. Open the page in another browser, as a second visitor. Press **Clear All** and confirm.
3. Reload the page in the first browser.

## Expected

A visitor can delete only what they added.

## Actual

The first visitor's receipt is gone. The page says "No receipts recorded yet." The API
does the same for anyone who sends one request:

```text
DELETE /receipts    200 OK
{"ok": true, "message": "All receipts cleared"}
```

## Cause

There was no idea of who is asking. Every visitor shared one list, and the route emptied
the whole table.

## The fix

Each browser now gets a random id in a cookie. A visitor sees the samples and their own
receipts, and the button deletes only their own. The samples cannot be deleted.

## Check after the fix

Repeat the steps. The first visitor's receipt is still there, and so are the samples.
