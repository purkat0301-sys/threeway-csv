> **Need to three-way-match a purchase order, a goods receipt and an invoice as CSVs? Start here.**
> threeway-csv joins the three files on purchase-order number and SKU, adds up split receipts or split invoices, and reports short or over quantities, price, amount and tax differences, and lines that appear in only some of the files.

<div align="center">

# threeway-csv

**Purchase order, receipt, invoice: do the quantities and prices agree?**

[![CI](https://github.com/purkat0301-sys/threeway-csv/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/threeway-csv/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/messy.svg" alt="threeway-csv reporting a price variance, a short receipt, a missing receipt and an invoice with no purchase order" width="900">

<sub>Real output on the fictional files in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

Accounts payable three-way match is a common control: you should not pay an invoice line that was never ordered, or that was ordered but never received, or that was received at a different price. ERP systems do this inside their own ledgers. threeway-csv does it on three ordinary CSV exports, locally, so you can run it in CI or on a desktop.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/threeway-csv

threeway-csv po.csv receipts.csv invoices.csv
```

Default columns (case-insensitive, with common aliases): `po_number`, `sku`, `qty`, and optionally `unit_price`, `amount`, `tax`. Several receipt or invoice rows for the same PO and SKU are added together.

## What it checks

| Code | Meaning |
|---|---|
| `missing-po` | A receipt or invoice line has no matching purchase-order line |
| `missing-receipt` | Ordered, but no goods receipt |
| `missing-invoice` | Ordered, but no invoice |
| `qty-short`, `qty-over` | Received quantity differs from the PO (beyond `--qty-tol`) |
| `invoice-qty-short`, `invoice-qty-over` | Invoiced quantity differs from the PO |
| `price-var` | Invoice unit price differs from the PO (beyond `--price-tol`, default `0.005`) |
| `amount-var` | Invoice line amount differs from the PO (beyond `--amount-tol`, default `0.01`) |
| `tax-var` | Invoice tax differs from the PO (beyond `--tax-tol`, default `0.01`) |

If `amount` is missing, it is treated as `qty * unit_price` when a unit price is present. Price, amount and tax are only compared when both sides have that field.

Exit codes: `0` all lines match, `1` one or more exceptions, `2` usage or read error. `--format json` is available.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/threeway-csv
- run: threeway-csv po.csv receipts.csv invoices.csv
```

## Limitations

- The join key is purchase-order number plus SKU only. Partial receipts against a line that also has over-receipts on the same SKU will net, which can hide a problem.
- It does not know about returns, debit notes, early-payment discounts or tax-inclusive vs exclusive prices unless you put the already-adjusted figures in the CSV.
- Tolerances are absolute (plus a tiny relative epsilon). They are not a substitute for your own materiality policy.
- Tested on made-up files, not on a live AP extract.

## Compared with other options

ERP three-way match and workflow tools (including n8n templates such as the public "purchase order, receipt, invoice" examples) run inside those systems. A GitHub search on 2026-11-30 did not find a small, dependency-free CSV CLI with this scope. [recon-kit](https://github.com/purkat0301-sys/recon-kit) matches bank lines to invoices, which is a different join.

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
