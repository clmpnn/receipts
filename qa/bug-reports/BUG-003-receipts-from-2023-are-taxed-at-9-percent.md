# BUG-003 A receipt from 2023 is taxed at 9%, but the rate was 8%

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | High. The tax is wrong, and nothing on the page hints at it. |
| **How often** | Every time the date is before January 1, 2024 |
| **Where** | Saving a receipt, on the page and in the API |
| **Environment** | Chromium 159 |
| **Fixed** | December 28, 2026. `test_the_rate_of_a_day` in `tests/test_gst.py` and `test_the_day_on_the_receipt_decides_the_rate` in `tests/test_api.py` |

## Steps

1. Add a receipt with the date December 31, 2023 and the total $25.00.

## Expected

The tax is $1.85. GST was 8% in 2023, so it is 2500 × 8 ÷ 108 = 185.19 cents.
Source: [GST rates over the years](https://www.iras.gov.sg/taxes/goods-services-tax-%28gst%29/charging-gst-%28output-tax%29/when-to-charge-goods-and-services-tax-%28gst%29/prevailing-rate-of-9),
by the tax office.

## Actual

The tax is $2.06, as if the rate had been 9%.

```text
POST /receipts    {"merchant": "Kopitiam", "date": "2023-12-31", "amount_cents": 2500}
201 Created       {"id": 1, "merchant": "Kopitiam", "date": "2023-12-31",
                   "amount_cents": 2500, "gst_cents": 206}
```

## Cause

The form asks for a date, but the calculation never looked at it. All eleven tests passed,
because every one of them was written for 9%. The rule was missing from the test plan
too, so no test was missing on paper.

## Check after the fix

Save $25.00 for the last day of 2023 and for the first day of 2024. The tax is $1.85 and
$2.06.
