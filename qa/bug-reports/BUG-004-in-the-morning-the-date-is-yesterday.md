# BUG-004 Until 8 in the morning, the form suggests yesterday

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | Medium. The date is easy to overlook, and a wrong one is saved. On January 1, 2024 it would also have led to the wrong rate. |
| **How often** | Every day from midnight to 8:00 in Singapore |
| **Where** | The date field of the form |
| **Environment** | Chromium 159, time zone Asia/Singapore, clock set to 7:00 on December 28, 2026 |
| **Fixed** | December 28, 2026. `test_early_in_the_morning_in_singapore_it_is_already_today` in `tests/test_page.py` |

## Steps

1. Set the computer to the time zone of Singapore and to 7:00 in the morning.
2. Open the page.

## Expected

The date field shows today, December 28.

## Actual

It shows December 27.

## Cause

```js
new Date().toISOString().split('T')[0]
```

`toISOString()` gives the date in UTC. Singapore is eight hours ahead, so there the day
starts while it is still yesterday in UTC.

## Check after the fix

Repeat the steps at 7:00 and at 9:00. Both times the field shows December 28.
