"""Recover indexed reference PNGs without touching the game or existing originals."""
import argparse
from io import BytesIO
from pathlib import Path

from PIL import Image
import artwork_pipeline as art
import controller_art as ctrl


def export(root,mid,match=None,game=None,destination=None,export_next_to=None):
    packs=art.registered(root)
    art.need(mid in packs,f"Unknown art pack: {mid}")
    folder,props=packs[mid]
    stock=art.stock_dir(root,mid)
    output=folder/"Original"
    art.need(destination is None or export_next_to is None,"Choose only one output mode")
    if export_next_to is not None:
        base=export_next_to.absolute()
        art.plain(base)
        output=art.safe(base,"ExportOriginals"+(f"/{mid}" if match is None else ""))
    if destination is not None:
        destination=destination.absolute()
        for part in (destination,*destination.parents):
            art.plain(part)
        output=art.safe(destination,"Original")
        n=2
        while output.exists():
            output=destination/f"Original ({n})"
            if output.exists() or output.is_symlink():
                art.plain(output)
            n+=1
        if not destination.is_relative_to(root):
            art.need(destination.parent!=destination and not root.is_relative_to(destination),
                     "Pick a dedicated artwork folder outside the repository")
    rows=[r for r in props["textures"] if match is None
          or Path(r["file"]).name.casefold()==match.casefold()]
    art.need(rows,f"No indexed filename matches {match} in {mid}")
    art.need(game is None or props["adapter"] in ("terf-indexed-mmap","terf-indexed-mmap-hd"),
             "Use seed_controller_art.py to reseed controller sources from approved games")
    sources={}
    snapshots={}
    pending=[]
    for row in rows:
        archive=row["archive"]
        if props["adapter"] in ("terf-indexed-mmap","terf-indexed-mmap-hd"):
            name=Path(archive).name
            if archive not in sources:
                cached=art.safe(stock,name)
                blob=art.read(art.safe(game,archive) if game is not None else cached)
                if game is not None:
                    art.need(not cached.exists() or art.read(cached)==blob,f"Refusing to overwrite {cached}")
                    snapshots[cached]=blob
                art.need(art.digest(blob)==props["archiveSha256"][name],
                         f"Wrong reference archive: {name}")
                sources[archive]=(blob,art.members(blob))
            blob,members=sources[archive]
            off,n=members[row["member"]]
            member=blob[off:off+n]
            art.need(art.digest(member)==row["nativeMemberSha256"],
                     f"Wrong reference texture: {row['file']}")
            image=art.native_pixels(member)
        elif props["adapter"]=="native-appended":
            import native_appended_art as na
            if archive not in sources:
                _,reference=na.inputs(props)
                sources.update(reference)
            _,blob=na.member(sources[archive],row)
            image=art.native_pixels(blob)
        elif props["adapter"]=="native-portrait":
            import portrait_stage as portraits
            from portrait_archive import pixels
            if archive not in sources:
                data=art.read(portraits.rp.REFERENCE)
                art.need(art.digest(data)==portraits.rp.REFERENCE_SHA,"Wrong approved portrait archive")
                sources[archive]=portraits.rp.parse(data)
            _,native=sources[archive]
            image=pixels(native[row["member"]].decoded())
        elif archive==ctrl.ATLAS:
            data=art.read(art.safe(stock,"ApprovedPlayCall.png"))
            art.need(art.digest(data)==ctrl.CATALOG_BASELINE[archive][2],"Wrong controller sheet")
            with Image.open(BytesIO(data)) as sheet:
                image=sheet.convert("RGBA")
        else:
            art.need(archive==ctrl.RECEIVERS,"Unrecognized controller archive")
            if archive not in sources:
                data=art.read(art.safe(stock,"ApprovedSTADATA.dat"))
                art.need(art.digest(data)==ctrl.CATALOG_BASELINE[archive][2],"Wrong controller archive")
                sources[archive]=ctrl.receiver_bank(data,art)
            _,bank,slots,palettes=sources[archive]
            image=ctrl.sprite(bank,slots[row["sprite"]],palettes[0])
        art.need(image.size==(row["width"],row["height"]),f"Wrong original size: {row['file']}")
        relative=Path(row["file"]).name if export_next_to is not None and match is not None else row["file"]
        path=art.safe(output,relative)
        pending.append((path,image))
    for path,data in snapshots.items():
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as out:
                out.write(data)
    written=0
    for path,image in pending:
        if not path.exists():
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as out:
                image.save(out,format="PNG")
            written+=1
    # The shared UI index is assembled from co-located indexes; exporting
    # images must not flatten or rewrite these canonical registrations.
    if props["adapter"]!="terf-indexed-mmap-hd":
        art.register_export(root,mid,{**props,"textures":rows})
    if destination is not None:
        art.register_workspace(root,destination)
        print(f"Exported to {output}")
    if export_next_to is not None:
        print(f"Output: {output}")
    print(f"{mid}: restored {written} PNG(s); kept {len(pending)-written} existing PNG(s).")
    return written


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack_or_file",nargs="?",help="Pack ID or a unique indexed PNG filename")
    parser.add_argument("filename",nargs="?",help="Optional PNG filename within the chosen pack")
    parser.add_argument("--game",type=Path,help="Read and validate newspaper source archives from this game")
    parser.add_argument("--destination",type=Path,help="Write a fresh Original folder here and register external Replacements")
    parser.add_argument("--export-next-to",type=Path,help="Save a loose PNG or pack under ExportOriginals here")
    a=parser.parse_args()
    try:
        packs=art.registered(art.ART)
        mid=a.pack_or_file
        filename=a.filename
        if mid is None:
            choices=list(packs)
            print("Export original artwork")
            for n,key in enumerate(choices,1):
                print(f"  {n}. {packs[key][1]['name']} ({len(packs[key][1]['textures'])} textures)")
            print("  0. Cancel")
            choice=input("Choose a pack: ").strip()
            if choice=="0":raise SystemExit(0)
            art.need(choice.isdecimal() and 1<=int(choice)<=len(choices),"Invalid pack choice")
            mid=choices[int(choice)-1]
            print("Press Enter to export all, type an indexed PNG filename for one, or LIST for filenames.")
            while True:
                filename=input("Filename (optional): ").strip()
                if filename.casefold()!="list":break
                for row in packs[mid][1]["textures"]:print(Path(row["file"]).name)
            filename=filename or None
        if mid not in packs and filename is None and mid.casefold().endswith(".png"):
            filename=mid
            matches=[key for key,(_,p) in packs.items()
                     if any(Path(r["file"]).name.casefold()==filename.casefold() for r in p["textures"])]
            art.need(matches,f"No indexed filename matches {filename}")
            art.need(len(matches)==1,f"{filename} appears in multiple packs. Specify a pack ID: {', '.join(matches)}")
            mid=matches[0]
        export(art.ART,mid,filename,a.game,a.destination,a.export_next_to)
    except (OSError,ValueError,EOFError) as e:
        parser.exit(1,f"Artwork export stopped: {e}\n")
