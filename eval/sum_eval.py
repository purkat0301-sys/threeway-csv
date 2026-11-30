#!/usr/bin/env python3
"""Re-sum the example files with Decimal and compare with threeway-csv."""
from decimal import Decimal
from pathlib import Path
import csv, sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from threeway_csv.match import match

def load(path, qty="qty"):
    with path.open() as fh:
        rows = list(csv.DictReader(fh))
    agg = {}
    for r in rows:
        key = (r["po_number"], r["sku"])
        agg[key] = agg.get(key, Decimal(0)) + Decimal(r[qty])
    return agg

def main() -> int:
    findings, summary = match(ROOT/"examples/po-clean.csv", ROOT/"examples/receipts-clean.csv", ROOT/"examples/invoices-clean.csv")
    assert findings == []
    assert summary["matched"] == 2
    po = load(ROOT/"examples/po-clean.csv")
    rec = load(ROOT/"examples/receipts-clean.csv")
    inv = load(ROOT/"examples/invoices-clean.csv")
    assert po == rec == inv
    findings, summary = match(ROOT/"examples/po.csv", ROOT/"examples/receipts.csv", ROOT/"examples/invoices.csv")
    assert summary["matched"] == 1
    assert {f.code for f in findings} >= {"price-var", "qty-short", "missing-receipt", "missing-po"}
    print("sum_eval: clean files agree after aggregation; messy files have the expected exceptions")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
