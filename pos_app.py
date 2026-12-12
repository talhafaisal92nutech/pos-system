"""
POS System - Sales & Inventory Management
Future Technologies

A desktop point-of-sale app: product lookup by code or name, cart with
discounts and returns, wholesale/retail price switch, hold & retrieve
bills, receipt printing, and stock that actually goes down when you sell.
Products and bills are stored as JSON next to this script, so the shop's
data survives restarts. No extra packages needed - Tkinter ships with
Python.
"""

import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, simpledialog, ttk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, "products.json")
BILLS_FILE = os.path.join(BASE_DIR, "bills.json")
RECEIPTS_DIR = os.path.join(BASE_DIR, "receipts")

# First-run catalogue. After that, products.json is the source of truth:
# edit it directly, or use "Add Product" inside the app.
DEFAULT_PRODUCTS = {
    "89201687": {"name": "john player", "price": 250.00, "wholesale": 220.00, "stock": 100},
    "89640234": {"name": "lays", "price": 50.00, "wholesale": 42.00, "stock": 200},
    "89640381": {"name": "coated", "price": 50.00, "wholesale": 42.00, "stock": 150},
    "95010816": {"name": "red capstan", "price": 250.00, "wholesale": 220.00, "stock": 80},
    "89640018": {"name": "dal moong", "price": 20.00, "wholesale": 16.00, "stock": 300},
    "89801372": {"name": "velo 3 Polar mint", "price": 250.00, "wholesale": 215.00, "stock": 120},
}


class POSSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("Future Technologies - POS Sales & Inventory Management")
        self.root.geometry("1200x700")
        self.root.configure(bg="#2c3e50")

        self.cart_items = []
        self.held_bills = []
        self.wholesale_mode = False
        self.print_enabled = True
        self.products = self.load_products()

        self.create_ui()
        self.bind_keys()
        self.product_code_entry.focus()

    # ------------------------------------------------------------------ data
    def load_products(self):
        if os.path.exists(PRODUCTS_FILE):
            try:
                with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                messagebox.showwarning(
                    "Products", "products.json could not be read, using the default catalogue.")
        products = dict(DEFAULT_PRODUCTS)
        self.save_products(products)
        return products

    def save_products(self, products=None):
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
            json.dump(products if products is not None else self.products, f, indent=4)

    def price_of(self, product):
        if self.wholesale_mode:
            return product.get("wholesale", product["price"])
        return product["price"]

    # -------------------------------------------------------------------- UI
    def create_ui(self):
        top_frame = tk.Frame(self.root, bg="#34495e", padx=10, pady=10)
        top_frame.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(top_frame, text="Customer Name:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=0, column=0, sticky="w", padx=5)
        self.customer_entry = tk.Entry(top_frame, width=25, font=("Arial", 10))
        self.customer_entry.grid(row=0, column=1, padx=5)

        tk.Label(top_frame, text="Product Code:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=0, column=2, sticky="w", padx=5)
        self.product_code_entry = tk.Entry(top_frame, width=15, font=("Arial", 10))
        self.product_code_entry.grid(row=0, column=3, padx=5)
        self.product_code_entry.bind("<Return>", lambda e: self.search_product())

        self.mode_var = tk.StringVar(value="RETAIL")
        tk.Label(top_frame, textvariable=self.mode_var, bg="#34495e", fg="#f1c40f",
                 font=("Arial", 11, "bold")).grid(row=0, column=8, padx=10)

        tk.Label(top_frame, text="Product Name:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.product_name_var = tk.StringVar()
        tk.Label(top_frame, textvariable=self.product_name_var, bg="#34495e", fg="#3498db",
                 font=("Arial", 10, "bold")).grid(row=1, column=1, sticky="w", padx=5)

        tk.Label(top_frame, text="Stock:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=2, sticky="w", padx=5)
        self.stock_var = tk.StringVar(value="0")
        tk.Label(top_frame, textvariable=self.stock_var, bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=3, sticky="w", padx=5)

        tk.Label(top_frame, text="Qty:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=4, sticky="w", padx=5)
        self.qty_entry = tk.Entry(top_frame, width=10, font=("Arial", 10))
        self.qty_entry.grid(row=1, column=5, padx=5)
        self.qty_entry.insert(0, "1")
        self.qty_entry.bind("<Return>", lambda e: self.add_to_cart())

        tk.Label(top_frame, text="Price:", bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=6, sticky="w", padx=5)
        self.price_var = tk.StringVar(value="0.00")
        tk.Label(top_frame, textvariable=self.price_var, bg="#34495e", fg="white",
                 font=("Arial", 10)).grid(row=1, column=7, sticky="w", padx=5)

        tk.Button(top_frame, text="Add Item (F3)", bg="#27ae60", fg="white",
                  font=("Arial", 10, "bold"), command=self.add_to_cart,
                  width=15).grid(row=1, column=8, padx=10)

        middle_frame = tk.Frame(self.root, bg="#2c3e50")
        middle_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        columns = ("SNO", "PCode", "ProductName", "Qty", "PricePerUnit",
                   "Amount", "Discount", "NetAmount", "Type")
        self.cart_tree = ttk.Treeview(middle_frame, columns=columns, show="headings", height=12)
        headings = {"SNO": "SNO", "PCode": "P.Code", "ProductName": "ProductName",
                    "Qty": "Qty", "PricePerUnit": "PricePerUnit", "Amount": "Amount",
                    "Discount": "Discount", "NetAmount": "NetAmount", "Type": "type"}
        widths = {"SNO": 40, "PCode": 100, "ProductName": 200, "Qty": 60,
                  "PricePerUnit": 100, "Amount": 100, "Discount": 80,
                  "NetAmount": 100, "Type": 60}
        for col in columns:
            self.cart_tree.heading(col, text=headings[col])
            self.cart_tree.column(col, width=widths[col])

        scrollbar = ttk.Scrollbar(middle_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=scrollbar.set)
        self.cart_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.cart_tree.bind("<Double-1>", lambda e: self.edit_qty())

        bottom_frame = tk.Frame(self.root, bg="#34495e", padx=10, pady=10)
        bottom_frame.pack(fill=tk.X, padx=10, pady=5)

        totals_frame = tk.Frame(bottom_frame, bg="#34495e")
        totals_frame.pack(side=tk.LEFT)

        tk.Label(totals_frame, text="Total Items:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=0, column=0, sticky="w", padx=5)
        self.total_items_var = tk.StringVar(value="0")
        tk.Label(totals_frame, textvariable=self.total_items_var, bg="#34495e", fg="#e74c3c",
                 font=("Arial", 14, "bold"), width=8).grid(row=0, column=1, padx=5)

        tk.Label(totals_frame, text="Total Qty:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=1, column=0, sticky="w", padx=5, pady=5)
        self.total_qty_var = tk.StringVar(value="0")
        tk.Label(totals_frame, textvariable=self.total_qty_var, bg="#34495e", fg="#e74c3c",
                 font=("Arial", 14, "bold"), width=8).grid(row=1, column=1, padx=5)

        tk.Label(totals_frame, text="Discount Avail:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=0, column=2, sticky="w", padx=15)
        self.discount_var = tk.StringVar(value="-0.00")
        tk.Label(totals_frame, textvariable=self.discount_var, bg="#27ae60", fg="white",
                 font=("Arial", 14, "bold"), width=10).grid(row=0, column=3, padx=5)

        tk.Label(totals_frame, text="Amount:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=1, column=2, sticky="w", padx=15)
        self.amount_var = tk.StringVar(value="0.00")
        tk.Label(totals_frame, textvariable=self.amount_var, bg="#27ae60", fg="white",
                 font=("Arial", 14, "bold"), width=10).grid(row=1, column=3, padx=5)

        tk.Label(totals_frame, text="Paid by Customer:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=0, column=4, sticky="w", padx=15)
        self.paid_entry = tk.Entry(totals_frame, width=12, font=("Arial", 14, "bold"),
                                   justify="center")
        self.paid_entry.grid(row=0, column=5, padx=5)
        self.paid_entry.insert(0, "0")
        self.paid_entry.bind("<KeyRelease>", lambda e: self.calculate_change())

        tk.Label(totals_frame, text="Change:", bg="#34495e", fg="white",
                 font=("Arial", 11, "bold")).grid(row=1, column=4, sticky="w", padx=15)
        self.change_var = tk.StringVar(value="0")
        tk.Label(totals_frame, textvariable=self.change_var, bg="#34495e", fg="#e74c3c",
                 font=("Arial", 14, "bold"), width=12).grid(row=1, column=5, padx=5)

        buttons_frame = tk.Frame(bottom_frame, bg="#34495e")
        buttons_frame.pack(side=tk.RIGHT, padx=20)
        btn = {"font": ("Arial", 9, "bold"), "width": 17, "height": 1}

        buttons = [
            # (text, colour, command, row, col)
            ("Print", "#3498db", self.print_bill, 0, 0),
            ("Return Item", "#95a5a6", self.return_item, 1, 0),
            ("WSale Prices", "#16a085", self.toggle_wholesale, 2, 0),
            ("Cash", "#27ae60", self.cash_paid, 3, 0),
            ("Change Qty (F10)", "#2980b9", self.edit_qty, 4, 0),
            ("Edit Qty (F4)", "#8e44ad", self.edit_qty, 0, 1),
            ("Add Disc (F6)", "#d35400", self.add_discount, 1, 1),
            ("Cancel Bill (F2)", "#c0392b", self.cancel_bill, 2, 1),
            ("Print On/Off (F5)", "#7f8c8d", self.toggle_print, 3, 1),
            ("Save/Return (F7)", "#34495e", self.save_and_clear, 4, 1),
            ("Delete Item (F8)", "#e74c3c", self.delete_item, 0, 2),
            ("Search Item (F1)", "#2c3e50", self.search_by_name, 1, 2),
            ("Save to Acct", "#16a085", self.save_bill, 2, 2),
            ("Hold Bill (F11)", "#7f8c8d", self.hold_bill, 3, 2),
            ("Retrieve (F12)", "#95a5a6", self.retrieve_bill, 4, 2),
            ("Add Product", "#2980b9", self.add_product, 0, 3),
            ("Stock / Report", "#16a085", self.show_report, 1, 3),
            ("Exit", "#c0392b", self.exit_app, 4, 3),
        ]
        for text, colour, command, row, col in buttons:
            tk.Button(buttons_frame, text=text, bg=colour, fg="white",
                      command=command, **btn).grid(row=row, column=col, padx=5, pady=3)

        self.datetime_label = tk.Label(self.root, text="", bg="#2c3e50", fg="white",
                                       font=("Arial", 10))
        self.datetime_label.pack(side=tk.BOTTOM, pady=5)
        self.update_datetime()

    def bind_keys(self):
        keys = {
            "<F1>": self.search_by_name,
            "<F2>": self.cancel_bill,
            "<F3>": self.add_to_cart,
            "<F4>": self.edit_qty,
            "<F5>": self.toggle_print,
            "<F6>": self.add_discount,
            "<F7>": self.save_and_clear,
            "<F8>": self.delete_item,
            "<F10>": self.edit_qty,
            "<F11>": self.hold_bill,
            "<F12>": self.retrieve_bill,
        }
        for key, command in keys.items():
            self.root.bind(key, lambda e, c=command: c())

    # --------------------------------------------------------------- products
    def search_product(self):
        code = self.product_code_entry.get().strip()
        product = self.products.get(code)
        if product:
            self.product_name_var.set(product["name"])
            self.stock_var.set(str(product["stock"]))
            self.price_var.set(f"{self.price_of(product):.2f}")
            self.qty_entry.focus()
            self.qty_entry.select_range(0, tk.END)
        else:
            messagebox.showerror("Error", "Product not found! Use Search Item (F1) to find by name.")
            self.product_name_var.set("")
            self.stock_var.set("0")
            self.price_var.set("0.00")

    def search_by_name(self):
        term = simpledialog.askstring("Search Item", "Type part of the product name:")
        if not term:
            return
        matches = [(code, p) for code, p in self.products.items()
                   if term.lower() in p["name"].lower()]
        if not matches:
            messagebox.showinfo("Search Item", "No product matches that name.")
            return
        if len(matches) == 1:
            code = matches[0][0]
        else:
            listing = "\n".join(f"{i + 1}. {p['name']}  ({code})  Rs {self.price_of(p):.0f}"
                                for i, (code, p) in enumerate(matches))
            choice = simpledialog.askinteger(
                "Search Item", f"{listing}\n\nEnter number:", minvalue=1, maxvalue=len(matches))
            if not choice:
                return
            code = matches[choice - 1][0]
        self.product_code_entry.delete(0, tk.END)
        self.product_code_entry.insert(0, code)
        self.search_product()

    def add_product(self):
        code = simpledialog.askstring("Add Product", "Product code (barcode):")
        if not code:
            return
        code = code.strip()
        if code in self.products:
            messagebox.showwarning("Add Product", "That code already exists.")
            return
        name = simpledialog.askstring("Add Product", "Product name:")
        price = simpledialog.askfloat("Add Product", "Retail price:", minvalue=0)
        wholesale = simpledialog.askfloat("Add Product", "Wholesale price:", minvalue=0)
        stock = simpledialog.askinteger("Add Product", "Opening stock:", minvalue=0)
        if not name or price is None or wholesale is None or stock is None:
            return
        self.products[code] = {"name": name, "price": price,
                               "wholesale": wholesale, "stock": stock}
        self.save_products()
        messagebox.showinfo("Add Product", f"{name} added.")

    # ------------------------------------------------------------------- cart
    def add_to_cart(self, is_return=False):
        code = self.product_code_entry.get().strip()
        if code not in self.products:
            messagebox.showerror("Error", "Please select a valid product!")
            return
        try:
            qty = float(self.qty_entry.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid quantity!")
            return

        product = self.products[code]
        in_cart = sum(i["qty"] for i in self.cart_items
                      if i["code"] == code and i["type"] == "SALE")
        if not is_return and in_cart + qty > product["stock"]:
            messagebox.showerror(
                "Stock", f"Only {product['stock']} in stock ({in_cart:g} already in cart).")
            return

        price = self.price_of(product)
        signed_qty = -qty if is_return else qty
        for item in self.cart_items:
            if item["code"] == code and item["price"] == price and \
                    item["type"] == ("RETURN" if is_return else "SALE"):
                item["qty"] += signed_qty
                item["amount"] = item["qty"] * price
                item["net_amount"] = item["amount"] - item["discount"]
                break
        else:
            amount = signed_qty * price
            self.cart_items.append({
                "code": code, "name": product["name"], "qty": signed_qty,
                "price": price, "amount": amount, "discount": 0.00,
                "net_amount": amount,
                "type": "RETURN" if is_return else "SALE",
            })
        self.cart_items = [i for i in self.cart_items if i["qty"] != 0]
        self.update_cart_display()
        self.clear_product_fields()

    def return_item(self):
        """Add the entered product as a return (negative line)."""
        self.add_to_cart(is_return=True)

    def selected_index(self):
        selected = self.cart_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select an item in the cart!")
            return None
        return self.cart_tree.index(selected[0])

    def edit_qty(self):
        index = self.selected_index()
        if index is None:
            return
        item = self.cart_items[index]
        new_qty = simpledialog.askfloat(
            "Change Qty", f"New quantity for {item['name']}:",
            initialvalue=abs(item["qty"]), minvalue=0)
        if new_qty is None:
            return
        if item["type"] == "SALE" and new_qty > self.products[item["code"]]["stock"]:
            messagebox.showerror("Stock", "Not enough stock for that quantity.")
            return
        item["qty"] = -new_qty if item["type"] == "RETURN" else new_qty
        item["amount"] = item["qty"] * item["price"]
        item["net_amount"] = item["amount"] - item["discount"]
        self.cart_items = [i for i in self.cart_items if i["qty"] != 0]
        self.update_cart_display()

    def add_discount(self):
        index = self.selected_index()
        if index is None:
            return
        discount = simpledialog.askfloat("Discount", "Enter discount amount:", minvalue=0)
        if discount is not None:
            item = self.cart_items[index]
            item["discount"] = discount
            item["net_amount"] = item["amount"] - discount
            self.update_cart_display()

    def delete_item(self):
        index = self.selected_index()
        if index is None:
            return
        if messagebox.askyesno("Confirm", "Delete this item?"):
            del self.cart_items[index]
            self.update_cart_display()

    def update_cart_display(self):
        for row in self.cart_tree.get_children():
            self.cart_tree.delete(row)
        total_amount = total_discount = total_qty = 0
        for idx, item in enumerate(self.cart_items, 1):
            self.cart_tree.insert("", "end", values=(
                idx, item["code"], item["name"], f"{item['qty']:.2f}",
                f"{item['price']:.2f}", f"{item['amount']:.2f}",
                f"{item['discount']:.2f}", f"{item['net_amount']:.2f}",
                item["type"],
            ))
            total_amount += item["net_amount"]
            total_discount += item["discount"]
            total_qty += item["qty"]
        self.total_items_var.set(str(len(self.cart_items)))
        self.total_qty_var.set(f"{total_qty:g}")
        self.discount_var.set(f"-{total_discount:.2f}")
        self.amount_var.set(f"{total_amount:.2f}")
        self.calculate_change()

    def calculate_change(self):
        try:
            paid = float(self.paid_entry.get() or 0)
            amount = float(self.amount_var.get() or 0)
            self.change_var.set(f"{paid - amount:.2f}")
        except ValueError:
            self.change_var.set("0")

    def cash_paid(self):
        """Customer paid the exact amount."""
        self.paid_entry.delete(0, tk.END)
        self.paid_entry.insert(0, self.amount_var.get())
        self.calculate_change()

    def toggle_wholesale(self):
        self.wholesale_mode = not self.wholesale_mode
        self.mode_var.set("WHOLESALE" if self.wholesale_mode else "RETAIL")
        code = self.product_code_entry.get().strip()
        if code in self.products:
            self.price_var.set(f"{self.price_of(self.products[code]):.2f}")

    def toggle_print(self):
        self.print_enabled = not self.print_enabled
        messagebox.showinfo("Print", f"Receipt printing is now "
                            f"{'ON' if self.print_enabled else 'OFF'}.")

    def clear_product_fields(self):
        self.product_code_entry.delete(0, tk.END)
        self.product_name_var.set("")
        self.stock_var.set("0")
        self.price_var.set("0.00")
        self.qty_entry.delete(0, tk.END)
        self.qty_entry.insert(0, "1")
        self.product_code_entry.focus()

    def clear_bill(self):
        self.cart_items.clear()
        self.update_cart_display()
        self.customer_entry.delete(0, tk.END)
        self.paid_entry.delete(0, tk.END)
        self.paid_entry.insert(0, "0")
        self.clear_product_fields()

    def cancel_bill(self):
        if self.cart_items and not messagebox.askyesno("Confirm", "Cancel this bill?"):
            return
        self.clear_bill()

    # ------------------------------------------------------------ hold/retrieve
    def hold_bill(self):
        if not self.cart_items:
            messagebox.showwarning("Hold Bill", "Cart is empty!")
            return
        self.held_bills.append({
            "customer": self.customer_entry.get(),
            "items": list(self.cart_items),
            "time": datetime.now().strftime("%I:%M %p"),
        })
        self.clear_bill()
        messagebox.showinfo("Hold Bill", f"Bill held. {len(self.held_bills)} bill(s) on hold.")

    def retrieve_bill(self):
        if not self.held_bills:
            messagebox.showinfo("Retrieve", "No bills on hold.")
            return
        if self.cart_items and not messagebox.askyesno(
                "Retrieve", "Current cart will be replaced. Continue?"):
            return
        if len(self.held_bills) == 1:
            index = 0
        else:
            listing = "\n".join(
                f"{i + 1}. {b['customer'] or 'Guest'} - {len(b['items'])} items - {b['time']}"
                for i, b in enumerate(self.held_bills))
            choice = simpledialog.askinteger(
                "Retrieve", f"{listing}\n\nEnter number:",
                minvalue=1, maxvalue=len(self.held_bills))
            if not choice:
                return
            index = choice - 1
        bill = self.held_bills.pop(index)
        self.cart_items = bill["items"]
        self.customer_entry.delete(0, tk.END)
        self.customer_entry.insert(0, bill["customer"])
        self.update_cart_display()

    # -------------------------------------------------------------- save/print
    def bill_data(self):
        def money(entry):
            try:
                return float(entry.get() or 0)
            except ValueError:
                return 0.0
        return {
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "customer": self.customer_entry.get().strip() or "Guest",
            "mode": "WHOLESALE" if self.wholesale_mode else "RETAIL",
            "items": self.cart_items,
            "total": float(self.amount_var.get() or 0),
            "paid": money(self.paid_entry),
            "change": float(self.change_var.get() or 0),
        }

    def commit_sale(self):
        """Save the bill and move stock. Returns the saved bill, or None."""
        if not self.cart_items:
            messagebox.showwarning("Warning", "Cart is empty!")
            return None
        bill = self.bill_data()
        bills = []
        if os.path.exists(BILLS_FILE):
            try:
                with open(BILLS_FILE, "r", encoding="utf-8") as f:
                    bills = json.load(f)
            except (json.JSONDecodeError, OSError):
                bills = []
        bill["bill_no"] = len(bills) + 1
        bills.append(bill)
        with open(BILLS_FILE, "w", encoding="utf-8") as f:
            json.dump(bills, f, indent=4)
        for item in self.cart_items:
            product = self.products.get(item["code"])
            if product:
                product["stock"] -= item["qty"]   # returns add stock back
        self.save_products()
        return bill

    def save_bill(self):
        if self.commit_sale():
            messagebox.showinfo("Success", "Bill saved to account.")
            self.clear_bill()

    def save_and_clear(self):
        self.save_bill()

    def receipt_text(self, bill):
        lines = [
            "        Future Technologies",
            "     POS Sales & Inventory",
            "-" * 40,
            f"Bill No: {bill['bill_no']}    {bill['date']}",
            f"Customer: {bill['customer']}    ({bill['mode']})",
            "-" * 40,
            f"{'Item':<20}{'Qty':>5}{'Price':>8}{'Net':>8}",
        ]
        for item in bill["items"]:
            lines.append(f"{item['name'][:20]:<20}{item['qty']:>5g}"
                         f"{item['price']:>8.0f}{item['net_amount']:>8.0f}")
            if item["discount"]:
                lines.append(f"{'  discount':<20}{'':>5}{'':>8}{-item['discount']:>8.0f}")
        lines += [
            "-" * 40,
            f"{'TOTAL':<28}{bill['total']:>12.2f}",
            f"{'Paid':<28}{bill['paid']:>12.2f}",
            f"{'Change':<28}{bill['change']:>12.2f}",
            "-" * 40,
            "        Thank you!",
        ]
        return "\n".join(lines)

    def print_bill(self):
        bill = self.commit_sale()
        if not bill:
            return
        receipt = self.receipt_text(bill)
        os.makedirs(RECEIPTS_DIR, exist_ok=True)
        path = os.path.join(RECEIPTS_DIR, f"receipt-{bill['bill_no']:04d}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(receipt)
        if self.print_enabled:
            try:
                if os.name == "nt":
                    os.startfile(path, "print")          # Windows default printer
                else:
                    os.system(f"lp '{path}' >/dev/null 2>&1")
            except OSError:
                pass
        self.show_receipt(receipt)
        self.clear_bill()

    def show_receipt(self, receipt):
        window = tk.Toplevel(self.root)
        window.title("Receipt")
        text = tk.Text(window, width=44, height=28, font=("Courier", 10))
        text.insert("1.0", receipt)
        text.configure(state="disabled")
        text.pack(padx=10, pady=10)
        tk.Button(window, text="Close", command=window.destroy).pack(pady=5)

    # ----------------------------------------------------------------- report
    def show_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        bills = []
        if os.path.exists(BILLS_FILE):
            try:
                with open(BILLS_FILE, "r", encoding="utf-8") as f:
                    bills = json.load(f)
            except (json.JSONDecodeError, OSError):
                bills = []
        todays = [b for b in bills if b.get("date", "").startswith(today)]
        sales = sum(b.get("total", 0) for b in todays)
        stock_lines = "\n".join(
            f"{p['name']:<22} stock {p['stock']:g}   Rs {p['price']:.0f}"
            for p in self.products.values())
        messagebox.showinfo(
            "Stock / Report",
            f"Today: {len(todays)} bill(s), sales Rs {sales:.2f}\n"
            f"All time: {len(bills)} bill(s)\n\n{stock_lines}")

    def exit_app(self):
        if messagebox.askyesno("Exit", "Are you sure you want to exit?"):
            self.root.destroy()

    def update_datetime(self):
        self.datetime_label.config(
            text=datetime.now().strftime("%m/%d/%Y  %I:%M:%S %p"))
        self.root.after(1000, self.update_datetime)


if __name__ == "__main__":
    root = tk.Tk()
    app = POSSystem(root)
    root.mainloop()
