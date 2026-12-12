# POS System — Sales & Inventory

A desktop point-of-sale app in Python/Tkinter for a small shop ("Future Technologies"). No extra packages needed — Tkinter ships with Python.

## Live in the browser

**https://talhafaisal92nutech.github.io/pos-system/** — the same till as a web app (`index.html`, `css/`, `js/`). Products, stock and bills are saved in the browser on your device.

## Run the desktop version

```
python pos_app.py
```

## What it does

- **Billing** — look up products by barcode code or by name search (F1), quantity, per-item discount (F6), paid/change calculation, exact-cash button.
- **Returns** — add an item as a return line; it subtracts from the bill and puts stock back.
- **Retail / wholesale** — one button switches the whole till between retail and wholesale prices.
- **Hold & retrieve** — park a customer's bill (F11) and bring it back (F12) when they return to the counter.
- **Stock that moves** — selling reduces stock, returns increase it, and the till refuses to sell more than you have. Products live in `products.json`, so the catalogue and stock survive restarts; new products can be added from inside the app.
- **Receipts** — every printed bill is saved as a text receipt in `receipts/` and sent to the default printer (can be switched off with F5).
- **Accounts & report** — bills are saved to `bills.json`; the Stock / Report button shows today's sales and current stock levels.
- **Keyboard first** — F1 search, F2 cancel, F3 add, F4/F10 edit qty, F5 print on/off, F6 discount, F7 save, F8 delete, F11 hold, F12 retrieve.

## Author

Muhammad Talha — Computer Engineering, NUTECH Islamabad.
