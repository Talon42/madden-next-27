"""Read SPAD skill bins from an explicitly supplied Madden 05 StreamedData.db."""
import argparse
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "Rosters"))
from db_reader import directory, read_table

# Only name slots independently resolved in the native generation trace.
FIELDS = {34: "PAWR", 37: "PTHP", 38: "PTHA", 45: "PINJ", 46: "PSTA", 47: "PTGH"}


def inspect(data):
    _, entries = directory(data)
    start, end = next((s, e) for name, s, e in entries if name == "SPAD")
    table = read_table(data, start, end)
    return list(table.records(data, table.fields))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path, help="owned DB8 StreamedData.db to read")
    cli.add_argument("--group", type=int, help="only this native SPAD.PDRP value")
    cli.add_argument("--field", choices=FIELDS.values(), help="only this verified attribute")
    cli.add_argument("--spai", type=int, help="only this raw SPAI index")
    args = cli.parse_args()
    fields = "PDRP SPAI SAOR SPAM SPAA SPAP".split()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["Field", *fields])
    for r in sorted(inspect(args.archive.read_bytes()), key=lambda row: row["SAOR"]):
        if not 30 <= r["SPAI"] <= 49:
            continue
        field = FIELDS.get(r["SPAI"], "")
        if ((args.group is None or args.group == r["PDRP"])
                and (args.field is None or args.field == field)
                and (args.spai is None or args.spai == r["SPAI"])):
            writer.writerow([field, *(r[k] for k in fields)])


if __name__ == "__main__":
    main()
