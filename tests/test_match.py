from decimal import Decimal
from pathlib import Path

from threeway_csv.match import match

EX = Path(__file__).resolve().parents[1] / "examples"


def codes(findings):
    return sorted(f.code for f in findings)


def test_clean_split_receipts():
    findings, summary = match(EX / "po-clean.csv", EX / "receipts-clean.csv", EX / "invoices-clean.csv")
    assert findings == []
    assert summary["matched"] == 2  # WIDGET-A and WIDGET-B (po lines aggregated)


def test_messy_exceptions():
    findings, summary = match(EX / "po.csv", EX / "receipts.csv", EX / "invoices.csv")
    c = set(codes(findings))
    assert "qty-short" in c          # GADGET-C received 15 of 20
    assert "missing-receipt" in c    # GADGET-D
    assert "price-var" in c          # WIDGET-B 12.50 vs 13.00
    assert "missing-po" in c         # ORPHAN-E
    assert summary["exceptions"] == len(findings)
    # WIDGET-A should match
    assert summary["matched"] == 1


def test_price_tolerance():
    findings, _ = match(EX / "po.csv", EX / "receipts.csv", EX / "invoices.csv", price_tol=Decimal("1.00"), amount_tol=Decimal("10"), tax_tol=Decimal("10"))
    assert "price-var" not in codes(findings)
    assert "amount-var" not in codes(findings)
