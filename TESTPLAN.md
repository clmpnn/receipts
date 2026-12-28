# Test plan: Singapore GST Ledger

| | |
| --- | --- |
| **What is tested** | The app in this repository, from the tax formula to the page |
| **Written by** | Claudia Peranginangin |
| **Version** | 2.0, December 28, 2026 |
| **Structure** | Modeled on ISO/IEC/IEEE 29119, the international standard for software testing. Nobody has certified it. |

These tests check two things: that the app calculates GST the way Singapore's tax office
describes it, and that a visitor can neither harm the data nor another visitor.

## 1. Requirements

Every requirement has an ID that never changes. The risk says how bad it would be if this
broke.

| ID | Requirement | Risk | For example |
| --- | --- | --- | --- |
| REQ-TAX-01 | The tax inside a total is rate ÷ (100 + rate) of it. At 9% that is 9/109, not 9%. [1] | High | $25.00 holds $2.06 |
| REQ-RND-02 | From half a cent on, the tax is rounded up. [2] | Critical | 7 cents hold 1 cent |
| REQ-RND-03 | Below half a cent, it is rounded down. | High | 6 cents hold 0 cents |
| REQ-EDG-04 | Totals that lie close together can hold the same tax. | Medium | 105 and 115 cents both hold 9 cents |
| REQ-ZRO-05 | Zero-rated receipts, such as exports, hold no tax. (GST Act, section 21) | Critical | $25.00 holds $0.00 |
| REQ-VAL-06 | A negative total is refused. | High | An error, and nothing is saved |
| REQ-VAL-07 | A total of zero holds no tax. | Low | 0 cents hold 0 cents |
| REQ-SCAL-08 | Large totals and long lists are exact to the cent. | High | $100,000.00 holds $8,256.88 |
| REQ-TAX-09 | The date on the receipt decides the rate. [3] | High | 8% on December 31, 2023, and 9% a day later |
| REQ-VAL-10 | Input that makes no sense is refused, by the name of the field. | Medium | Three spaces as a merchant: 422 |
| REQ-SEC-11 | Text from a visitor is only ever text. It never runs, not in the page and not in the database. | Critical | `<img onerror=...>` is shown as it is |
| REQ-SEC-12 | Visitors see and delete only their own receipts. The samples stay. | Critical | Ben cannot delete Ana's receipt |
| REQ-DAT-13 | The database keeps its own rules, and an older table is brought up to date without losing it. | High | A total of 0 is refused even without the app |
| REQ-REL-14 | When the database is gone, the app says so and gives away no details. | Medium | 503 and one plain sentence |
| REQ-UI-15 | The page works for everyone: the right day in every time zone, any screen from 320 pixels, and text with a contrast of at least 4.5 to 1 (WCAG 2.2, level AA). | Medium | At 7:00 in Singapore it is already today |

Sources:

1. IRAS, Singapore's tax office:
   [2024 GST rate change, a guide for GST-registered businesses](https://www.iras.gov.sg/media/docs/default-source/e-tax/etaxguide_2024-gst-rate-change---a-guide-for-gst-registered-businesses_1st-edition.pdf),
   on the tax fraction 9/109
2. IRAS lets a business
   [round the tax to the nearest cent](https://www.iras.gov.sg/taxes/goods-services-tax-%28gst%29/basics-of-gst/invoicing-price-display-and-record-keeping/invoicing-customers).
   It does not say what to do with exactly half a cent. Rounding it up is a decision of
   this app.
3. IRAS, [GST rates over the years](https://www.iras.gov.sg/taxes/goods-services-tax-%28gst%29/charging-gst-%28output-tax%29/when-to-charge-goods-and-services-tax-%28gst%29/prevailing-rate-of-9)

## 2. Traceability matrix

Which test proves which requirement. `tests/test_plan.py` keeps this table honest: it fails
when a requirement has no test, or a test has no requirement.

| ID | Tests |
| --- | --- |
| REQ-TAX-01 | `test_exact_division`<br>`test_standard_retail_rounding`<br>`test_the_tax_inside_25_dollars_at_every_rate`<br>`test_a_receipt_is_saved_with_its_tax`<br>`test_a_receipt_shows_up_with_its_tax` |
| REQ-RND-02 | `test_just_above_half_a_cent_rounds_up`<br>`test_exactly_half_a_cent_rounds_up` |
| REQ-RND-03 | `test_just_below_half_a_cent_rounds_down`<br>`test_single_cent` |
| REQ-EDG-04 | `test_odd_cents_rounding_boundary_low`<br>`test_odd_cents_rounding_boundary_high` |
| REQ-ZRO-05 | `test_zero_rated_item_flag`<br>`test_a_zero_rated_receipt_holds_no_tax` |
| REQ-VAL-06 | `test_negative_amount_raises_value_error`<br>`test_bad_input_is_refused_by_name_and_nothing_is_saved` |
| REQ-VAL-07 | `test_zero_amount` |
| REQ-SCAL-08 | `test_large_enterprise_amount`<br>`test_the_totals_add_up_to_the_cent`<br>`test_the_list_comes_in_pages_and_the_totals_count_everything` |
| REQ-TAX-09 | `test_the_rate_of_a_day`<br>`test_there_was_no_gst_before_april_1994`<br>`test_the_day_on_the_receipt_decides_the_rate`<br>`test_the_date_decides_the_rate` |
| REQ-VAL-10 | `test_bad_input_is_refused_by_name_and_nothing_is_saved`<br>`test_the_last_values_that_are_still_fine`<br>`test_spaces_around_the_merchant_are_dropped`<br>`test_a_page_that_cannot_exist_is_refused`<br>`test_a_refusal_by_the_server_reads_like_a_sentence` |
| REQ-SEC-11 | `test_a_name_with_code_in_it_is_shown_and_not_run`<br>`test_sql_in_a_name_is_only_text` |
| REQ-SEC-12 | `test_visitors_see_the_samples_but_not_each_other`<br>`test_visitors_delete_only_what_they_added`<br>`test_nobody_can_pose_as_the_owner_of_the_samples`<br>`test_the_answer_does_not_give_away_the_id_of_the_visitor`<br>`test_delete_appears_with_the_first_own_receipt_and_spares_the_samples` |
| REQ-DAT-13 | `test_the_database_refuses_what_the_app_would_never_send`<br>`test_a_table_from_the_first_version_is_brought_up_to_date`<br>`test_the_samples_are_added_once`<br>`test_receipts_of_visitors_are_gone_after_a_week` |
| REQ-REL-14 | `test_health_asks_the_database`<br>`test_health_admits_that_the_database_is_gone`<br>`test_the_reason_goes_to_the_log_and_not_to_the_visitor`<br>`test_the_page_says_when_the_database_does_not_answer` |
| REQ-UI-15 | `test_early_in_the_morning_in_singapore_it_is_already_today`<br>`test_the_page_never_scrolls_sideways`<br>`test_every_text_can_be_read` |

## 3. How the test values were chosen

- **Equivalence partitioning:** one value for each kind of input, such as a normal, a
  zero-rated and a negative total.
- **Boundary values:** the last value that is fine and the first that is not, such as 6
  and 7 cents, 255 and 256 letters, or the last and the first day of every rate.
- **Risk:** the formula, the visitors and code in a name come first, because a mistake
  there costs money or trust.

Three examples to check by hand. The tax is total × rate ÷ (100 + rate), in cents:

| Total | Rate | Calculation | Tax |
| --- | --- | --- | --- |
| 2500 | 9% | 22500 ÷ 109 = 206.42 | 206 |
| 2500 | 8% | 20000 ÷ 108 = 185.19 | 185 |
| 13 | 4% | 52 ÷ 104 = 0.5 | 1 |

The last one is why the 4% of 2003 is useful. At 9%, a total in whole cents never holds
exactly half a cent, so no test at 9% can tell rounding up from Python's own rule, which
would make it 0.

## 4. The levels

| Level | File | What it needs |
| --- | --- | --- |
| Unit: the formula and the rates | `tests/test_gst.py` | Nothing |
| Integration: the API with its database | `tests/test_api.py` | PostgreSQL |
| End to end: the page in a real browser | `tests/test_page.py` | PostgreSQL and Playwright |

GitHub Actions runs all of them on every push and pull request, with Python 3.11 and
3.13. A red result means that the change is fixed or taken back. It does not stop Vercel
by itself, because the two are not connected.

## 5. Do the tests notice a mistake?

A green test is only worth something if it can turn red.

- In August 2026 the formula was broken on purpose, with 9/100 instead of 9/109.
  [The run failed](https://github.com/clmpnn/receipts/actions/runs/32699368598), and
  [passed again](https://github.com/clmpnn/receipts/actions/runs/32699416603) once the
  formula was back.
- [`qa/mutation_check.py`](qa/mutation_check.py) now does this with eight mistakes, on
  every push. Each one has to be noticed.

That check exists because one mistake used to slip through. With the first eleven tests,
half a cent could be rounded either way, and all of them stayed green.

The tests also run on a second computer, and that pays off. The first run of version 2 on
GitHub [failed](https://github.com/clmpnn/receipts/actions/runs/52267487679), although
everything had passed before. The font there is wider, so the table did not fit a phone of
320 pixels.

## 6. Bugs found so far

| Report | Severity |
| --- | --- |
| [BUG-001 Code in a merchant name runs in the browser of every visitor](qa/bug-reports/BUG-001-code-in-a-merchant-name-runs.md) | High |
| [BUG-002 Anyone can erase the receipts of everybody](qa/bug-reports/BUG-002-anyone-can-erase-every-receipt.md) | Critical |
| [BUG-003 A receipt from 2023 is taxed at 9%, but the rate was 8%](qa/bug-reports/BUG-003-receipts-from-2023-are-taxed-at-9-percent.md) | High |
| [BUG-004 Until 8 in the morning, the form suggests yesterday](qa/bug-reports/BUG-004-in-the-morning-the-date-is-yesterday.md) | Medium |
| [BUG-005 Three spaces are accepted as a merchant](qa/bug-reports/BUG-005-three-spaces-count-as-a-merchant.md) | Low |
| [BUG-006 A huge total answers with an error message from the database](qa/bug-reports/BUG-006-a-huge-total-shows-a-database-error.md) | Medium |
| [BUG-007 When the server refuses a receipt, the page says "\[object Object\]"](qa/bug-reports/BUG-007-a-refusal-reads-object-object.md) | Medium |

All seven are fixed, and each has a test that fails without the fix.

## 7. What is not tested

- Other browsers than Chromium, and screen readers
- Many visitors at the same time
- The hosts themselves, Vercel and Neon
- Supplies that started before a change of rate and ended after it. The tax office has
  special rules for those, and this app does not know them.
