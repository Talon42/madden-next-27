"""Seed local stock and approved controller artwork without changing either input game."""
import argparse
from pathlib import Path

import artwork_pipeline as art
import controller_art as ctrl
import export_originals

MID="controller-artwork"

def main(default,approved):
    files={
        "StockSTADATA.dat":(default/ctrl.RECEIVERS,ctrl.CATALOG_BASELINE[ctrl.RECEIVERS][1]),
        "ApprovedSTADATA.dat":(approved/ctrl.RECEIVERS,ctrl.CATALOG_BASELINE[ctrl.RECEIVERS][2]),
        "ApprovedPlayCall.png":(approved/ctrl.ATLAS,ctrl.CATALOG_BASELINE[ctrl.ATLAS][2]),
    }
    snapshots={}
    for filename,(p,pin) in files.items():
        b=art.read(p)
        art.need(art.digest(b)==pin,f"Wrong controller source: {p}")
        snapshots[filename]=b
    pack,_=art.registered(art.ART)[MID]
    storage=art.stock_dir(art.ART,MID);storage.mkdir(parents=True,exist_ok=True)
    for filename,data in snapshots.items():
        p=storage/filename
        if p.exists():
            art.need(art.read(p)==data,f"Refusing to overwrite {p}")
        else:
            with p.open("xb") as out:out.write(data)
    export_originals.export(art.ART,MID)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock_game",type=Path)
    p.add_argument("approved_game",type=Path)
    a=p.parse_args()
    main(a.stock_game,a.approved_game)
