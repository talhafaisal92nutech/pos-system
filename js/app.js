"use strict";
/* POS System (web) — same till as the desktop app, in the browser.
   Products, stock and bills live in localStorage on this device. */

const DEFAULT_PRODUCTS = {
  "89201687": { name: "john player", price: 250, wholesale: 220, stock: 100 },
  "89640234": { name: "lays", price: 50, wholesale: 42, stock: 200 },
  "89640381": { name: "coated", price: 50, wholesale: 42, stock: 150 },
  "95010816": { name: "red capstan", price: 250, wholesale: 220, stock: 80 },
  "89640018": { name: "dal moong", price: 20, wholesale: 16, stock: 300 },
  "89801372": { name: "velo 3 Polar mint", price: 250, wholesale: 215, stock: 120 }
};

const store = {
  get(key, fallback) {
    try {
      const raw = localStorage.getItem("pos-" + key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (e) { return fallback; }
  },
  set(key, value) { localStorage.setItem("pos-" + key, JSON.stringify(value)); }
};

let products = store.get("products", null);
if (!products) { products = structuredClone(DEFAULT_PRODUCTS); store.set("products", products); }
let bills = store.get("bills", []);
let cart = [];
let heldBills = store.get("held", []);
let wholesaleMode = false;

const $ = id => document.getElementById(id);
const money = n => n.toFixed(2);
const priceOf = p => wholesaleMode ? (p.wholesale ?? p.price) : p.price;

function saveProducts() { store.set("products", products); }
function saveBills() { store.set("bills", bills); }
function saveHeld() { store.set("held", heldBills); }

/* ------------------------------------------------------------ product entry */
function lookup() {
  const code = $("code").value.trim();
  const p = products[code];
  if (p) {
    $("productName").textContent = p.name;
    $("productStock").textContent = p.stock;
    $("productPrice").textContent = money(priceOf(p));
    $("qty").focus(); $("qty").select();
    return p;
  }
  $("productName").textContent = "—";
  $("productStock").textContent = "0";
  $("productPrice").textContent = "0.00";
  return null;
}

function addToCart(isReturn) {
  const code = $("code").value.trim();
  const p = products[code];
  if (!p) { alert("Product not found. Type the code and press Enter, or search by name (F1)."); return; }
  const qty = parseFloat($("qty").value);
  if (!qty || qty <= 0) { alert("Enter a valid quantity."); return; }

  const type = isReturn ? "RETURN" : "SALE";
  if (!isReturn) {
    const inCart = cart.filter(i => i.code === code && i.type === "SALE")
                       .reduce((s, i) => s + i.qty, 0);
    if (inCart + qty > p.stock) {
      alert(`Only ${p.stock} in stock (${inCart} already in cart).`);
      return;
    }
  }
  const price = priceOf(p);
  const signed = isReturn ? -qty : qty;
  const existing = cart.find(i => i.code === code && i.price === price && i.type === type);
  if (existing) {
    existing.qty += signed;
    existing.amount = existing.qty * price;
    existing.net = existing.amount - existing.discount;
  } else {
    cart.push({ code, name: p.name, qty: signed, price,
                amount: signed * price, discount: 0, net: signed * price, type });
  }
  cart = cart.filter(i => i.qty !== 0);
  renderCart();
  clearEntry();
}

function clearEntry() {
  $("code").value = ""; $("qty").value = "1";
  $("productName").textContent = "—";
  $("productStock").textContent = "0";
  $("productPrice").textContent = "0.00";
  $("code").focus();
}

/* -------------------------------------------------------------------- cart */
function renderCart() {
  const body = $("cartBody");
  body.innerHTML = "";
  let total = 0, discount = 0, qtyTotal = 0;
  cart.forEach((item, idx) => {
    const tr = document.createElement("tr");
    if (item.type === "RETURN") tr.className = "return-row";
    tr.innerHTML =
      `<td>${idx + 1}</td><td>${item.code}</td><td>${item.name}</td>` +
      `<td>${item.qty}</td><td>${money(item.price)}</td><td>${money(item.amount)}</td>` +
      `<td>${money(item.discount)}</td><td>${money(item.net)}</td><td>${item.type}</td>` +
      `<td><button class="row-btn" data-act="qty" data-i="${idx}">Qty</button> ` +
      `<button class="row-btn" data-act="disc" data-i="${idx}">Disc</button> ` +
      `<button class="row-btn" data-act="del" data-i="${idx}">Delete</button></td>`;
    body.appendChild(tr);
    total += item.net; discount += item.discount; qtyTotal += item.qty;
  });
  $("emptyCart").style.display = cart.length ? "none" : "block";
  $("totalItems").textContent = cart.length;
  $("totalQty").textContent = qtyTotal;
  $("totalDiscount").textContent = "-" + money(discount);
  $("totalAmount").textContent = money(total);
  calculateChange();
}

function calculateChange() {
  const paid = parseFloat($("paid").value) || 0;
  const total = parseFloat($("totalAmount").textContent) || 0;
  $("change").textContent = money(paid - total);
}

$("cartBody").addEventListener("click", e => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  const item = cart[Number(btn.dataset.i)];
  if (btn.dataset.act === "del") {
    if (confirm("Delete this item?")) cart.splice(Number(btn.dataset.i), 1);
  } else if (btn.dataset.act === "qty") {
    const v = prompt(`New quantity for ${item.name}:`, Math.abs(item.qty));
    if (v === null) return;
    const q = parseFloat(v);
    if (isNaN(q) || q < 0) { alert("Enter a valid quantity."); return; }
    if (item.type === "SALE" && q > products[item.code].stock) {
      alert("Not enough stock for that quantity."); return;
    }
    item.qty = item.type === "RETURN" ? -q : q;
    item.amount = item.qty * item.price;
    item.net = item.amount - item.discount;
    cart = cart.filter(i => i.qty !== 0);
  } else if (btn.dataset.act === "disc") {
    const v = prompt("Discount amount:", item.discount);
    if (v === null) return;
    const d = parseFloat(v);
    if (isNaN(d) || d < 0) { alert("Enter a valid discount."); return; }
    item.discount = d;
    item.net = item.amount - d;
  }
  renderCart();
});

/* -------------------------------------------------------------- bill actions */
function billData() {
  return {
    billNo: bills.length + 1,
    date: new Date().toLocaleString(),
    day: new Date().toISOString().slice(0, 10),
    customer: $("customer").value.trim() || "Guest",
    mode: wholesaleMode ? "WHOLESALE" : "RETAIL",
    items: structuredClone(cart),
    total: parseFloat($("totalAmount").textContent) || 0,
    paid: parseFloat($("paid").value) || 0,
    change: parseFloat($("change").textContent) || 0
  };
}

function commitSale() {
  if (!cart.length) { alert("Cart is empty."); return null; }
  const bill = billData();
  bills.push(bill); saveBills();
  cart.forEach(item => {
    if (products[item.code]) products[item.code].stock -= item.qty;
  });
  saveProducts();
  return bill;
}

function clearBill() {
  cart = [];
  $("customer").value = "";
  $("paid").value = "0";
  renderCart();
  clearEntry();
}

function receiptText(bill) {
  const line = "-".repeat(40);
  let out = "        Future Technologies\n     POS Sales & Inventory\n" + line + "\n";
  out += `Bill No: ${bill.billNo}    ${bill.date}\n`;
  out += `Customer: ${bill.customer}    (${bill.mode})\n` + line + "\n";
  bill.items.forEach(i => {
    out += `${i.name.slice(0, 20).padEnd(20)}${String(i.qty).padStart(5)}` +
           `${i.price.toFixed(0).padStart(8)}${i.net.toFixed(0).padStart(8)}\n`;
    if (i.discount) out += `${"  discount".padEnd(33)}${(-i.discount).toFixed(0).padStart(8)}\n`;
  });
  out += line + "\n";
  out += `${"TOTAL".padEnd(28)}${bill.total.toFixed(2).padStart(12)}\n`;
  out += `${"Paid".padEnd(28)}${bill.paid.toFixed(2).padStart(12)}\n`;
  out += `${"Change".padEnd(28)}${bill.change.toFixed(2).padStart(12)}\n`;
  out += line + "\n        Thank you!";
  return out;
}

/* ------------------------------------------------------------------- wiring */
$("code").addEventListener("keydown", e => { if (e.key === "Enter") lookup(); });
$("qty").addEventListener("keydown", e => { if (e.key === "Enter") addToCart(false); });
$("paid").addEventListener("input", calculateChange);
$("addBtn").onclick = () => addToCart(false);
$("returnBtn").onclick = () => addToCart(true);

$("cashBtn").onclick = () => { $("paid").value = $("totalAmount").textContent; calculateChange(); };

$("wholesaleBtn").onclick = () => {
  wholesaleMode = !wholesaleMode;
  $("modeBadge").textContent = wholesaleMode ? "WHOLESALE" : "RETAIL";
  lookup();
};

$("cancelBtn").onclick = () => {
  if (cart.length && !confirm("Cancel this bill?")) return;
  clearBill();
};

$("saveBtn").onclick = () => {
  if (commitSale()) { alert("Bill saved to account."); clearBill(); }
};

$("printBtn").onclick = () => {
  const bill = commitSale();
  if (!bill) return;
  const r = $("receipt");
  r.textContent = receiptText(bill);
  r.hidden = false;
  window.print();
  r.hidden = true;
  clearBill();
};

$("holdBtn").onclick = () => {
  if (!cart.length) { alert("Cart is empty."); return; }
  heldBills.push({ customer: $("customer").value, items: cart,
                   time: new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }) });
  saveHeld();
  clearBill();
  alert(`Bill held. ${heldBills.length} bill(s) on hold.`);
};

$("retrieveBtn").onclick = () => {
  if (!heldBills.length) { alert("No bills on hold."); return; }
  if (cart.length && !confirm("Current cart will be replaced. Continue?")) return;
  let index = 0;
  if (heldBills.length > 1) {
    const listing = heldBills.map((b, i) =>
      `${i + 1}. ${b.customer || "Guest"} - ${b.items.length} items - ${b.time}`).join("\n");
    const choice = parseInt(prompt(listing + "\n\nEnter number:"), 10);
    if (!choice || choice < 1 || choice > heldBills.length) return;
    index = choice - 1;
  }
  const bill = heldBills.splice(index, 1)[0];
  saveHeld();
  cart = bill.items;
  $("customer").value = bill.customer;
  renderCart();
};

$("searchBtn").onclick = () => {
  const term = prompt("Type part of the product name:");
  if (!term) return;
  const matches = Object.entries(products)
    .filter(([, p]) => p.name.toLowerCase().includes(term.toLowerCase()));
  if (!matches.length) { alert("No product matches that name."); return; }
  let code = matches[0][0];
  if (matches.length > 1) {
    const listing = matches.map(([c, p], i) =>
      `${i + 1}. ${p.name}  (${c})  Rs ${priceOf(p)}`).join("\n");
    const choice = parseInt(prompt(listing + "\n\nEnter number:"), 10);
    if (!choice || choice < 1 || choice > matches.length) return;
    code = matches[choice - 1][0];
  }
  $("code").value = code;
  lookup();
};

$("addProductBtn").onclick = () => {
  const code = prompt("Product code (barcode):");
  if (!code) return;
  if (products[code.trim()]) { alert("That code already exists."); return; }
  const name = prompt("Product name:");
  const price = parseFloat(prompt("Retail price:"));
  const wholesale = parseFloat(prompt("Wholesale price:"));
  const stock = parseFloat(prompt("Opening stock:"));
  if (!name || [price, wholesale, stock].some(isNaN)) { alert("Product not added."); return; }
  products[code.trim()] = { name, price, wholesale, stock };
  saveProducts();
  alert(name + " added.");
};

$("reportBtn").onclick = () => {
  const today = new Date().toISOString().slice(0, 10);
  const todays = bills.filter(b => b.day === today);
  const sales = todays.reduce((s, b) => s + b.total, 0);
  const stock = Object.values(products)
    .map(p => `${p.name.padEnd(22)} stock ${p.stock}   Rs ${p.price}`).join("\n");
  alert(`Today: ${todays.length} bill(s), sales Rs ${sales.toFixed(2)}\n` +
        `All time: ${bills.length} bill(s)\n\n${stock}`);
};

document.addEventListener("keydown", e => {
  const map = { F1: "searchBtn", F2: "cancelBtn", F3: "addBtn",
                F11: "holdBtn", F12: "retrieveBtn" };
  if (map[e.key]) { e.preventDefault(); $(map[e.key]).click(); }
});

function tickClock() {
  $("clock").textContent = new Date().toLocaleString();
}
tickClock();
setInterval(tickClock, 1000);
renderCart();
$("code").focus();
