# Changelog

## 0.1.0 - 2026-11-30

- Three-way match of purchase-order, goods-receipt and invoice CSVs on PO number + SKU.
- Split receipts and split invoices are summed before comparison.
- Reports missing sides, short/over quantities, and price, amount and tax variances, with configurable tolerances.
- Zero runtime dependencies. Tests and example outputs are checked on Python 3.10-3.13.
