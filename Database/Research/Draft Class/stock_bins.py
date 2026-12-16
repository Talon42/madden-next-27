"""Inspect Madden 05 SPAD and build an isolated QB accuracy experiment."""
import csv
import hashlib
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'Rosters'))
from db_reader import directory, read_table, crc, need

SOURCE = HERE.parents[3] / 'MaddenNext27/data0/StreamedData.db'
STOCK = 'fb0b733cd91cb1c53d79dfac3bfb732a6ac6654f940ded0110c3038180680591'
FIELDS = 'PSTR PAGI PSPD PACC PAWR PCTH PCAR PTHP PTHA PKPR PKAC PBTK PTAK PPBK PRBK PINJ PSTA PTGH PJMP PKRT'.split()


def inspect(data):
    _, entries = directory(data)
    start, end = next((s, e) for name, s, e in entries if name == 'SPAD')
    table = read_table(data, start, end)
    return table, list(table.records(data, table.fields))


def build(stock):
    need(hashlib.sha256(stock).hexdigest() == STOCK, 'Unrecognized source database')
    table, rows = inspect(stock)
    result = bytearray(stock)
    expected = [r.copy() for r in rows]
    targets = [i for i, r in enumerate(rows) if r['PDRP'] == 0 and r['SPAI'] == 38]
    need([rows[i]['SAOR'] for i in targets] == [308,309,310,311], 'Unexpected QB bins')
    for i in targets:
        offset = table.start + 40 + 16 * len(table.fields) + i * table.size
        value = int.from_bytes(result[offset:offset+table.size], 'little')
        for field, rating in [('SPAM', 90), ('SPAA', 99)]:
            _, bit, width = table.fields[field]
            need(rating < 1 << width, 'Rating overflow')
            value = (value & ~(((1 << width)-1) << bit)) | (rating << bit)
            expected[i][field] = rating
        result[offset:offset+table.size] = value.to_bytes(table.size, 'little')
    struct.pack_into('<I', result, table.end, crc(result[table.start+40:table.end]))
    need(inspect(result)[1] == expected, 'SPAD verification failed')
    need(result[:table.start] == stock[:table.start] and result[table.end+4:] == stock[table.end+4:], 'Unexpected external edits')
    return result, rows


if __name__ == '__main__':
    candidate, rows = build(SOURCE.read_bytes())
    folder = HERE / 'Local/QB90/data0'
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / SOURCE.name
    if out.exists():
        need(out.read_bytes() == candidate, 'Existing candidate differs')
    else:
        with out.open('xb') as stream:
            stream.write(candidate)
    with (HERE / 'Local/stock_rating_bins.csv').open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['Field','PDRP','SPAI','SAOR','SPAM','SPAA','SPAP'])
        for row in sorted(rows, key=lambda r: r['SAOR']):
            if 30 <= row['SPAI'] <= 49:
                writer.writerow([FIELDS[row['SPAI']-30]] + [row[k] for k in 'PDRP SPAI SAOR SPAM SPAA SPAP'.split()])
    print(len(rows), 'SPAD rows verified', hashlib.sha256(out.read_bytes()).hexdigest())
