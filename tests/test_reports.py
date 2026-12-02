from core import report_generator as rg

REC = [{"id": i, "created_at": f"2026-01-0{i} 10:00:00", "from_currency": "USD", "to_currency": "BDT",
        "amount": "100", "converted": str(12000 + i * 10), "rate": str(120 + i * 0.1)} for i in range(1, 5)]


def test_exports(tmp_path):
    rows = rg.history_rows(REC)
    assert rg.export_csv(tmp_path / "a.csv", rg.HISTORY_HEADERS, rows).read_text(encoding="utf-8-sig").startswith("ID,")
    assert rg.export_excel(tmp_path / "a.xlsx", rg.HISTORY_HEADERS, rows).stat().st_size > 1000
    pdf = rg.export_pdf(tmp_path / "a.pdf", REC)
    assert pdf.read_bytes()[:4] == b"%PDF"
    assert rg.export_pdf(tmp_path / "empty.pdf", []).exists()
