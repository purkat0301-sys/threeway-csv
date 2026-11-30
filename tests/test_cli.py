import json
from pathlib import Path

from threeway_csv.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def test_clean():
    assert main([str(EX / "po-clean.csv"), str(EX / "receipts-clean.csv"), str(EX / "invoices-clean.csv")]) == 0


def test_messy(capsys):
    assert main([str(EX / "po.csv"), str(EX / "receipts.csv"), str(EX / "invoices.csv")]) == 1
    out = capsys.readouterr().out
    assert "exception" in out
    assert "price-var" in out


def test_json(capsys):
    assert main([str(EX / "po.csv"), str(EX / "receipts.csv"), str(EX / "invoices.csv"), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["matched"] == 1
    assert {f["code"] for f in data["findings"]} >= {"qty-short", "missing-receipt", "price-var", "missing-po"}


def test_missing_file():
    assert main(["/no/po.csv", str(EX / "receipts.csv"), str(EX / "invoices.csv")]) == 2


def test_bad_number(tmp_path):
    po = tmp_path / "po.csv"
    po.write_text("po_number,sku,qty\nPO-1,A,abc\n")
    rec = tmp_path / "r.csv"
    rec.write_text("po_number,sku,qty\nPO-1,A,1\n")
    inv = tmp_path / "i.csv"
    inv.write_text("po_number,sku,qty\nPO-1,A,1\n")
    assert main([str(po), str(rec), str(inv)]) == 2
