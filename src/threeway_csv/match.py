"""Three-way match of purchase-order, goods-receipt and invoice CSVs."""
from __future__ import annotations

import csv
import io
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

ALIASES = {
    "po": ("po_number", "po", "po_no", "po_id", "purchase_order", "purchase_order_number", "order"),
    "sku": ("sku", "item", "item_code", "item_id", "product", "product_code", "part", "part_no"),
    "qty": ("qty", "quantity", "qty_ordered", "qty_received", "qty_invoiced", "units"),
    "price": ("unit_price", "price", "unitprice", "unit_cost", "rate"),
    "amount": ("amount", "line_amount", "extended", "ext", "line_total", "total"),
    "tax": ("tax", "vat", "tax_amount", "vat_amount"),
}


@dataclass(frozen=True)
class Line:
    po: str
    sku: str
    qty: Decimal
    price: Decimal | None
    amount: Decimal | None
    tax: Decimal | None
    row: int
    source: str


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    po: str
    sku: str
    message: str

    def line(self) -> str:
        key = " / ".join(x for x in (self.po, self.sku) if x) or "table"
        return f"{key}: {self.level}: {self.code}: {self.message}"


@dataclass
class KeyAgg:
    qty: Decimal = Decimal(0)
    amount: Decimal = Decimal(0)
    tax: Decimal = Decimal(0)
    price_values: list | None = None
    rows: int = 0
    has_price: bool = False
    has_amount: bool = False
    has_tax: bool = False

    def __post_init__(self):
        if self.price_values is None:
            self.price_values = []

    def add(self, line: Line) -> None:
        self.qty += line.qty
        self.rows += 1
        if line.price is not None:
            self.price_values.append(line.price)
            self.has_price = True
        if line.amount is not None:
            self.amount += line.amount
            self.has_amount = True
        elif line.price is not None:
            self.amount += line.qty * line.price
            self.has_amount = True
        if line.tax is not None:
            self.tax += line.tax
            self.has_tax = True

    @property
    def price(self) -> Decimal | None:
        if not self.price_values:
            return None
        # representative unit price: amount/qty when we have an amount, else first price
        if self.has_amount and self.qty != 0:
            return self.amount / self.qty
        return self.price_values[0]


def _dec(s: str | None) -> Decimal | None:
    if s is None:
        return None
    t = str(s).strip().replace(" ", "").replace(",", "")
    if t == "":
        return None
    try:
        v = Decimal(t)
    except InvalidOperation:
        raise ValueError(f"not a number: {s!r}") from None
    return v


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        return lower.get(explicit.lower().replace(" ", "_")) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def load_lines(
    path: Path,
    source: str,
    *,
    po_col: str | None = None,
    sku_col: str | None = None,
    qty_col: str | None = None,
    price_col: str | None = None,
    amount_col: str | None = None,
    tax_col: str | None = None,
) -> list[Line]:
    with _open(path) as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError(f"{path}: no header row")
        headers = list(reader.fieldnames)
        c_po = _col(headers, ALIASES["po"], po_col)
        c_sku = _col(headers, ALIASES["sku"], sku_col)
        c_qty = _col(headers, ALIASES["qty"], qty_col)
        c_price = _col(headers, ALIASES["price"], price_col)
        c_amount = _col(headers, ALIASES["amount"], amount_col)
        c_tax = _col(headers, ALIASES["tax"], tax_col)
        if c_po is None or c_sku is None or c_qty is None:
            raise ValueError(f"{path}: need po, sku and qty columns")
        lines: list[Line] = []
        for i, rec in enumerate(reader, start=1):
            po = (rec.get(c_po) or "").strip()
            sku = (rec.get(c_sku) or "").strip()
            if po == "" and sku == "":
                continue
            try:
                qty = _dec(rec.get(c_qty))
                price = _dec(rec.get(c_price) if c_price else None)
                amount = _dec(rec.get(c_amount) if c_amount else None)
                tax = _dec(rec.get(c_tax) if c_tax else None)
            except ValueError as e:
                raise ValueError(f"{path} row {i}: {e}") from e
            if qty is None:
                raise ValueError(f"{path} row {i}: qty is empty")
            lines.append(Line(po, sku, qty, price, amount, tax, i, source))
        return lines


def aggregate(lines: Iterable[Line]) -> dict[tuple[str, str], KeyAgg]:
    out: dict[tuple[str, str], KeyAgg] = defaultdict(KeyAgg)
    for line in lines:
        out[(line.po, line.sku)].add(line)
    return out


def _near(a: Decimal, b: Decimal, abs_tol: Decimal, rel_tol: Decimal) -> bool:
    if a == b:
        return True
    if abs(a - b) <= abs_tol:
        return True
    scale = max(abs(a), abs(b))
    if scale == 0:
        return True
    return abs(a - b) / scale <= rel_tol


def match(
    po_path: Path,
    receipt_path: Path,
    invoice_path: Path,
    *,
    qty_tol: Decimal = Decimal("0"),
    price_tol: Decimal = Decimal("0.005"),
    amount_tol: Decimal = Decimal("0.01"),
    tax_tol: Decimal = Decimal("0.01"),
    rel_tol: Decimal = Decimal("0.0001"),
) -> tuple[list[Finding], dict]:
    pos = aggregate(load_lines(po_path, "po"))
    recs = aggregate(load_lines(receipt_path, "receipt"))
    invs = aggregate(load_lines(invoice_path, "invoice"))
    keys = sorted(set(pos) | set(recs) | set(invs))
    findings: list[Finding] = []
    matched = 0
    for key in keys:
        po_k, sku = key
        p, r, i = pos.get(key), recs.get(key), invs.get(key)
        if p is None:
            findings.append(Finding("error", "missing-po", po_k, sku, "receipt or invoice has this line, but the purchase order does not"))
            continue
        if r is None:
            findings.append(Finding("error", "missing-receipt", po_k, sku, f"ordered {p.qty}, no goods receipt"))
        elif not _near(r.qty, p.qty, qty_tol, rel_tol):
            code = "qty-short" if r.qty < p.qty else "qty-over"
            findings.append(Finding("error", code, po_k, sku, f"ordered {p.qty}, received {r.qty}"))
        if i is None:
            findings.append(Finding("error", "missing-invoice", po_k, sku, f"ordered {p.qty}, no invoice"))
        else:
            if not _near(i.qty, p.qty, qty_tol, rel_tol):
                code = "invoice-qty-short" if i.qty < p.qty else "invoice-qty-over"
                findings.append(Finding("error", code, po_k, sku, f"ordered {p.qty}, invoiced {i.qty}"))
            if p.has_price and i.has_price and p.price is not None and i.price is not None:
                if not _near(i.price, p.price, price_tol, rel_tol):
                    findings.append(Finding("error", "price-var", po_k, sku, f"PO unit price {p.price}, invoice unit price {i.price}"))
            if p.has_amount and i.has_amount:
                if not _near(i.amount, p.amount, amount_tol, rel_tol):
                    findings.append(Finding("error", "amount-var", po_k, sku, f"PO amount {p.amount}, invoice amount {i.amount}"))
            if p.has_tax and i.has_tax:
                if not _near(i.tax, p.tax, tax_tol, rel_tol):
                    findings.append(Finding("error", "tax-var", po_k, sku, f"PO tax {p.tax}, invoice tax {i.tax}"))
        if r is not None and i is not None and p is not None:
            if (
                _near(r.qty, p.qty, qty_tol, rel_tol)
                and _near(i.qty, p.qty, qty_tol, rel_tol)
                and (not (p.has_price and i.has_price) or _near(i.price or 0, p.price or 0, price_tol, rel_tol))
                and (not (p.has_amount and i.has_amount) or _near(i.amount, p.amount, amount_tol, rel_tol))
                and (not (p.has_tax and i.has_tax) or _near(i.tax, p.tax, tax_tol, rel_tol))
            ):
                matched += 1
    summary = {
        "po_lines": len(pos),
        "receipt_lines": len(recs),
        "invoice_lines": len(invs),
        "matched": matched,
        "exceptions": sum(1 for f in findings if f.level == "error"),
    }
    return findings, summary
