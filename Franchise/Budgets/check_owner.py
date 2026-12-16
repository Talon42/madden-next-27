"""Reconcile Baltimore's post-Pro Bowl snapshots with supplied screenshots."""
from pathlib import Path
from audit_budget import records

root = Path(__file__).resolve().parents[3] / "MaddenNext27/Saves/Saved"
previous = None
for year, expected, expenses, cash in [
    (1, [732,101,95,79,1610,0], 114450000, 16400000),
    (2, [953,135,127,106,1899,84], 139900000, 37500000),
]:
    data = (root / f"SalaryEndY{year}.fra").read_bytes()
    def club(key):
        return [r for r in records(data,key) if r["TGID"] == 24]
    owner, = club("OWTI")
    weekly = club("OTIW")
    income = [sum(r[k] for r in weekly) for k in ("OWIT","OWIC","OWIP","OWIM")]
    income.extend([records(data,"OWMI")[0]["OWRI"],owner["OWIV"]])
    assert income == expected and owner["OWEM"] == 620
    assert owner["OWTY"] == (3 if year == 2 else 0)
    history = sum(r["OWIS"]-r["OWES"] for r in club("OTIS") if r["SEYR"] < year-1)
    assert (history + sum(income))*50000 - expenses == cash
    floors = [r["SMID"] for r in sorted(records(data,"SAYP"),key=lambda r:r["PYRP"])]
    rules = records(data,"SLRI")[0]
    floors.extend(rules[f"RFA{i}"] for i in range(1,5))
    if previous:
        assert len(previous)==len(floors)==23
        assert all(x*101 == y*100 for x,y in zip(previous,floors))
    previous = floors
    print(year, "income", sum(income)*50000, "prior net", history*50000,
          "cash", cash, "next cap", rules["SCAD"])
