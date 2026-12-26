# Embedded Camp display in progression companion

New saves use `Saves/Progression/<name>.progression`, with native `Saves/Saved/<name>.fra` and recovery pair `<name>.fra.bak` + `<name>.progression.bak`. The ledger filename no longer duplicates `.fra`. Native save names whose stem ends `.fra` are refused to avoid predecessor filename collisions. New lifecycle code does not adopt/delete predecessor-only `.fra.progression` or `.display` files; no migration is required.

## NPRT003 wire

- Existing 808-byte mechanical header (`NPRT003\0`, native save hash Q, mechanical seed Q, year/aged/stage int32, State count uint32, 32 Team records). Existing 216-byte x86 State records unchanged and sorted by mechanical key; original uint64 FNV checksum over header+records.
- Mandatory 40-byte `NPDISP02` header: 8-byte magic, same native saveHash uint64, same seed uint64, display season int32, kind/count/reserved uint32 each. Available tape has season0?29, kind1 Camp or2 no-Camp preseason, 1200?4096 records. Unavailable tape has year?1/kind0/count0. Reserved=0.
- Each display record is 36 bytes: PGID, POID, birth year offset, entry year offset (four int32); 20 native displayed attributes uint8. Identity and rating bounds, duplicate rejection, and checksum/EOF required. Separate final uint64 FNV checksum over its header+records; same offset basis1469598103934665603 and multiplier1099511628211 as prior companion.
- Display year may legitimately differ from mechanical header before preseason starts. Post-load exact native calendar year must match before UI restoration. Old NPRT002 is strictly readable without baseline if explicitly supplied to the parser; no historical values inferred.

## Save transaction and lifecycle

The existing save pair recovery transaction now publishes both sections in one temp/flush/atomic rename operation. No secondary disk writes or sidecar lookups. Any corrupted/mismatched/truncated section rejects the whole companion before native load, invoking existing last-good pair recovery with same seed lineage checks. An invalid/unavailable in-memory display tape serializes empty, without invalidating mechanical state. Original native/regression/progression calculations and PROR writes unchanged. Captured Camp baseline and late first-seen identity logic unchanged. Rename, overwrite, Save As, cleanup and recovery operate on the whole file; only short owned names are reconciled.

Native UI and real Camp/save lifecycle verification remain required before installer promotion.
