# BUG-007 When the server refuses a receipt, the page says "[object Object]"

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | Medium. The visitor cannot find out what is wrong. |
| **How often** | Every time the server finds a mistake that the page did not |
| **Where** | The message under the form |
| **Environment** | Chromium 159 |
| **Fixed** | December 28, 2026. `test_a_refusal_by_the_server_reads_like_a_sentence` in `tests/test_page.py` |

## Steps

1. Enter a merchant of 300 letters and the total $25.00.
2. Press **Save Receipt**.

## Expected

A sentence that says the name is too long.

## Actual

```text
Error: [object Object]
```

## Cause

The server answers with a list of problems, one for each field. The page expected a
sentence, and turned the list into text as it was.

## Check after the fix

The field no longer takes more than 255 letters. If the server refuses something, the page
names the field and the reason.
