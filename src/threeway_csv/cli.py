"""Command line for threeway-csv."""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from . import __version__
from .match import match


def _dec(s: str, name: str) -> Decimal:
    try:
        v = Decimal(s)
    except InvalidOperation as e:
        raise argparse.ArgumentTypeError(f"{name} is not a number") from e
    if v < 0:
        raise argparse.ArgumentTypeError(f"{name} must be >= 0")
    return v


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="threeway-csv",
        description="Three-way match of purchase-order, goods-receipt and invoice CSVs.",
    )
    p.add_argument("--version", action="version", version=f"threeway-csv {__version__}")
    p.add_argument("po", help="purchase-order CSV")
    p.add_argument("receipt", help="goods-receipt CSV")
    p.add_argument("invoice", help="invoice CSV")
    p.add_argument("--qty-tol", default="0")
    p.add_argument("--price-tol", default="0.005")
    p.add_argument("--amount-tol", default="0.01")
    p.add_argument("--tax-tol", default="0.01")
    p.add_argument("--format", choices=("text", "json"), default="text")
    a = p.parse_args(argv)
    try:
        qt, pt, at, tt = _dec(a.qty_tol, "--qty-tol"), _dec(a.price_tol, "--price-tol"), _dec(a.amount_tol, "--amount-tol"), _dec(a.tax_tol, "--tax-tol")
    except argparse.ArgumentTypeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    try:
        findings, summary = match(Path(a.po), Path(a.receipt), Path(a.invoice), qty_tol=qt, price_tol=pt, amount_tol=at, tax_tol=tt)
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.format == "json":
        json.dump({"summary": summary, "findings": [f.__dict__ for f in findings]}, sys.stdout, indent=2, default=str)
        sys.stdout.write("\n")
    else:
        print(
            f"PO {summary['po_lines']} line(s), receipts {summary['receipt_lines']}, invoices {summary['invoice_lines']}: "
            f"{summary['matched']} matched, {summary['exceptions']} exception(s)"
        )
        for f in findings:
            print(f"  {f.line()}")
    return 1 if findings else 0
