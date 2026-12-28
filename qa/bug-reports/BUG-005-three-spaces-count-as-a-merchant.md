# BUG-005 Three spaces are accepted as a merchant

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | Low. The page itself stops this. Only the API lets it through. |
| **How often** | Every time |
| **Where** | `POST /receipts` |
| **Environment** | curl 8 |
| **Fixed** | December 28, 2026. `test_bad_input_is_refused_by_name_and_nothing_is_saved` in `tests/test_api.py` |

## Steps

1. Send this request:

   ```bash
   curl -X POST http://localhost:8000/receipts -H "Content-Type: application/json" \
     -d '{"merchant": "   ", "date": "2026-12-28", "amount_cents": 2500}'
   ```

## Expected

A 422 that names the merchant, as for an empty text.

## Actual

```text
201 Created    {"id": 2, "merchant": "", "date": "2026-12-28", ...}
```

The receipt is saved without a name.

## Cause

The length was checked first, and the spaces were removed after that. So three characters
passed the check, and none were left.

## Check after the fix

Send the request again. The answer is a 422, and the list has no new receipt. A name with
a space on each side is still accepted, and saved without them.
