# How threeway-csv was checked

The expected answers on the example files are ordinary sums, which are also recomputed in `eval/sum_eval.py` with `Decimal`.

- `examples/po-clean.csv` has two PO rows for WIDGET-B (qty 2+2) and two receipt rows for WIDGET-A (6+4). After aggregation both SKUs match the invoices. CI requires a clean report.
- `examples/po.csv` is built so that WIDGET-B has a price (and therefore amount and tax) variance, GADGET-C is short-received, GADGET-D has no receipt, and ORPHAN-E has no PO. WIDGET-A matches. CI diffs the full output.
- 8 unit tests cover tolerances, CLI exit codes and a non-numeric qty (exit 2), on Python 3.10-3.13.

This is not a test against a live ERP extract.
