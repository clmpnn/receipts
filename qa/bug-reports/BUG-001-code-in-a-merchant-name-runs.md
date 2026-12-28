# BUG-001 Code in a merchant name runs in the browser of every visitor

| | |
| --- | --- |
| **Reported** | December 28, 2026 |
| **Severity** | High. A stranger can run their own code in the browser of everyone who opens the page. |
| **How often** | Every time |
| **Where** | The list of receipts |
| **Environment** | Chromium 159, 1000 × 640, two separate browser sessions |
| **Fixed** | December 28, 2026. `test_a_name_with_code_in_it_is_shown_and_not_run` in `tests/test_page.py` |

## Steps

1. Enter this as the merchant, and any total:

   ```html
   <img src=x onerror="alert('This ran in your browser')">
   ```

2. Press **Save Receipt**.
3. Open the page in another browser, as a second visitor.

## Expected

The list shows the name as text, exactly as it was typed.

## Actual

Both visitors get a pop-up that says "This ran in your browser". The list shows a broken
picture where the name should be.

<img src="BUG-001.png" width="600" alt="The list of receipts. In the Merchant column there is the icon of a broken picture instead of a name.">

## Cause

The page put the name straight into its HTML:

```js
<td><strong>${r.merchant}</strong></td>
```

The browser cannot tell the name from the rest of the page, so it treats it as part of the
page. This is called stored cross-site scripting (XSS).

## Check after the fix

Save the same name again. The list shows it as text, and no pop-up appears.
