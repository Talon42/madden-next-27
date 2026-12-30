"""Validate an exact staged successor of the already native-approved portrait family."""
from pathlib import Path
import json
import replace_portraits as rp


def check(policy,runtime,database,source_aliases=None):
    if policy.get("schema")==4:return check_fdpl_successor(policy,runtime,database)
    if policy.get("schema")==3:return check_release_successor(policy,runtime,database)
    if policy.get("schema")==2:return check_ui_successor(policy,runtime,database,source_aliases)
    rp.require(policy.get("schema")==1 and policy.get("status")=="approved-composed-successor"
               and policy.get("current_visual_test") is False and policy.get("runtimeSha256")==runtime
               and policy.get("database")==database,"Portrait successor not approved for this exact DB/runtime")
    e=policy.get("evidence",{})
    def pin(row):
        rp.require(isinstance(row,dict) and rp.valid_sha(row.get("sha256")),"Missing successor evidence")
        p=rp.ROOT/row["path"]
        rp.require(p.resolve().is_relative_to(rp.ROOT.resolve()) and p.is_file() and rp.file_hash(p)==row["sha256"],"Successor evidence changed")
        return p
    def doc(row):return json.loads(pin(row).read_bytes())
    prior=doc(e["prior_native_policy"]);old=prior["native_validation"]["runtime_sha256"]
    rp.require_native_policy(prior,old)
    m=doc(e["candidate_manifest"]);install=doc(e["install_receipt"]);proof=doc(e["identity_and_source"])
    pins=install["installed_pins"];receipt=m["files"]["madden05-build.json"]["sha256"]
    rp.require(m["files"]["MaddenMods.dll"]["sha256"]==runtime and
               install["manifest"]==e["candidate_manifest"]["sha256"] and
               pins["MaddenMods.dll"]==runtime and pins["madden05-build.json"]==receipt and
               all(pins.get(k)==v and m["files"][k]["sha256"]==v for k,v in database.items()) and
               pins[rp.ASSET.as_posix()]==rp.REFERENCE_SHA,"Exact successor install pins do not match")
    compat=m["portrait_compatibility"]
    rp.require(compat["reference_archive_sha256"]==rp.REFERENCE_SHA and compat["masked_sha256"]==rp.MASKED_SHA
               and compat["archive_count"]==rp.COUNT and compat["editable_slots"]==2381
               and compat["custom_edit_requires_recompile"] is False,"Successor changed runtime portrait family")
    rp.require(proof["candidate_manifest_sha256"]==e["candidate_manifest"]["sha256"] and
               proof["old_database"]==rp.DATABASES and proof["new_database"]==database and
               proof["template_identity_rows"]==11943 and proof["team_mirror_identity_rows"]==12395
               and proof["team_mirror_members"]==232 and proof["source_diff_only_scene_routes"] is True
               and proof["current_visual_test"] is False,"Successor identity/source evidence changed")
    for rel,h in proof["source_pins"].items():
        alias=(source_aliases or {}).get(rel)
        if alias is not None:
            rp.require(alias.get("sha256")==h,"Historical source replacement pin differs")
            pin(alias)
        else:pin({"path":rel,"sha256":h})
    for path in proof["build_proofs"]:pin(path)
    return receipt

def check_ui_successor(policy,runtime,database,source_aliases=None):
    """The exact UI successor is composed from previously validated portrait
    code and the accepted display-only native test. A final production build
    may remove diagnostics; that does not fabricate a new live test."""
    rp.require(policy.get("schema")==2 and policy.get("status")=="approved-ui-display-successor"
               and policy.get("current_visual_test") is False and policy.get("database")==database
               and runtime in {policy.get("runtimeSha256"),policy.get("acceptedRuntimeSha256"),policy.get("priorRuntimeSha256")},
               "Unknown UI display successor")
    e=policy.get("evidence",{})
    def pin(row):
        rp.require(isinstance(row,dict) and rp.valid_sha(row.get("sha256")),"Missing exact UI successor evidence")
        p=rp.ROOT/row["path"]
        rp.require(p.resolve().is_relative_to(rp.ROOT.resolve()) and p.is_file() and rp.file_hash(p)==row["sha256"],"UI successor evidence changed")
        return p
    def doc(row):return json.loads(pin(row).read_bytes())
    previous=doc(e["previous_portrait_policy"])
    prior=policy["priorRuntimeSha256"];prior_receipt=check(previous,prior,database,source_aliases)
    if runtime==prior:return prior_receipt
    original=doc(e["previous_runtime_relink"]);accepted=doc(e["accepted_manifest"]);guard=doc(e["accepted_install_guard"]);install=doc(e["accepted_install"])
    original_objects={**{k:v["sha256"] for k,v in original["unchanged_objects"].items()},
                      **{k:v["new"]["sha256"] for k,v in original["changed_objects"].items()}}
    accepted_objects={Path(row["path"]).stem:row["sha256"] for row in accepted["unchanged_native_objects"]}
    rp.require(original["normal_candidate"]["sha256"]==prior and len(original_objects)==35
               and set(original_objects)-set(accepted_objects)=={"MaddenDisplay"}
               and len(accepted_objects)==34 and all(original_objects[k]==v for k,v in accepted_objects.items()),
               "Non-display native lineage changed")
    rp.require(accepted["files"]["MaddenMods.dll"]["sha256"]==policy["acceptedRuntimeSha256"]
               and install["manifest"]==e["accepted_install_guard"]["sha256"]
               and guard["files"]["MaddenMods.dll"]["sha256"]==policy["acceptedRuntimeSha256"]
               and guard["portrait_compatibility"]["masked_sha256"]==rp.MASKED_SHA
               and guard["portrait_compatibility"]["archive_count"]==rp.COUNT
               and install["installed_pins"]["MaddenMods.dll"]==policy["acceptedRuntimeSha256"]
               and install["installed_pins"]["madden05-build.json"]==accepted["files"]["madden05-build.json"]["sha256"]
               and all(install["installed_pins"].get(k)==v for k,v in database.items())
               and install["installed_pins"][rp.ASSET.as_posix()]==rp.REFERENCE_SHA,
               "Accepted UI native install does not bind the portrait family")
    if runtime==policy["acceptedRuntimeSha256"]:
        return accepted["files"]["madden05-build.json"]["sha256"]
    proof=doc(e["production_proof"])
    rp.require(proof["status"]=="PASS exact production UI display-only lineage"
               and proof["current_visual_test"] is False and proof["accepted_runtime"]==policy["acceptedRuntimeSha256"]
               and proof["production_runtime"]==runtime and proof["database"]==database
               and proof["portrait_archive"]==rp.REFERENCE_SHA and proof["portrait_mask"]==rp.MASKED_SHA
               and proof["unchanged_objects"]==accepted_objects,
               "Production successor is not the approved display-only candidate")
    pin(proof["runtime_file"])
    rp.require(proof["runtime_file"]["sha256"]==runtime,"Production DLL pin mismatch")
    for item in proof["source_and_build_proofs"]:pin(item)
    # A new setup has its own generated receipt; compatible_runtime will check
    # its semantic component pins, not a fabricated preinstallation receipt.
    return None




def check_release_successor(policy,runtime,database):
    """Exact canonical successor of native-approved portrait family.

    The canonical database may contain other approved gameplay/coach updates,
    so separately prove every portrait identity and exact paired release
    runtime. No new live visual test is fabricated.
    """
    rp.require(policy.get("schema")==3 and policy.get("status")=="approved-canonical-release-successor"
               and policy.get("current_visual_test") is False and policy.get("runtimeSha256")==runtime
               and policy.get("database")==database,"Unknown canonical portrait successor")
    e=policy.get("evidence",{})
    def pin(row):
        rp.require(isinstance(row,dict) and rp.valid_sha(row.get("sha256")),"Missing release successor evidence")
        p=rp.ROOT/row["path"]
        rp.require(p.resolve().is_relative_to(rp.ROOT.resolve()) and p.is_file() and rp.file_hash(p)==row["sha256"],
                   "Release successor evidence changed")
        return p
    def doc(row):return json.loads(pin(row).read_bytes())
    previous=doc(e["previous_portrait_policy"])
    aliases=policy.get("historicalSourcePins",{})
    rp.require(isinstance(aliases,dict) and set(aliases)=={"Franchise/Edit Player/Source/MappedEditPreview.cpp"},
               "Unexpected historical source alias")
    for row in aliases.values():pin(row)
    check(previous,policy["priorRuntimeSha256"],policy["priorDatabase"],aliases)
    proof=doc(e["identity_proof"])
    old_db={"data0/"+k:v for k,v in proof["old_database_sha256"].items()}
    new_db={"data0/"+k:v for k,v in proof["new_database_sha256"].items()}
    rp.require(proof["status"]=="verified exact previous approved to composed release 1.2.9 database identity"
               and all(old_db.get(k)==v for k,v in policy["priorDatabase"].items())
               and all(new_db.get(k)==v for k,v in database.items())
               and proof["counts"]["DB_TEMPLATES.dat"]["PLAY"]==11944
               and proof["counts"]["DB_TEAMS.dat"]["PLAY"]==12395
               and sum(row["table"]=="PLAY" for row in proof["checked_members"]["DB_TEAMS.dat"])==228
               and all(row["identities_exact"] for members in proof["checked_members"].values() for row in members)
               and proof["portrait_identity_unchanged"] is True
               and proof["database_receipt_sha256"]==e["database_receipt"]["sha256"],
               "Canonical portrait identity proof mismatch")
    db=doc(e["database_receipt"]);seal=doc(e["runtime_seal"])
    rp.require(all(db["archives"][k]["resultSha256"]==v for k,v in database.items())
               and db["finance"]["gameplaySha256"]==runtime and seal["runtime"]["sha256"]==runtime
               and all(seal["data_expected"].get(k)==v for k,v in database.items())
               and seal["object_semantic_equal"]==34 and seal["display_exact_raw_executable_sections"]==462,
               "Canonical paired runtime/database release seal mismatch")
    runtime_file=pin(e["runtime_file"])
    rp.require(rp.file_hash(runtime_file)==runtime and policy["portraitArchiveSha256"]==rp.REFERENCE_SHA
               and policy["portraitMaskSha256"]==rp.MASKED_SHA and policy["portraitArchiveCount"]==rp.COUNT,
               "Canonical runtime portrait family changed")
    return None


def check_fdpl_successor(policy,runtime,database):
    """Exact FDPL-only database successor and explicitly enumerated native runtime changes.
    Retain the prior native portrait family proof; do not claim a new live test.
    """
    rp.require(policy.get("status")=="approved-fdpl-only-native-successor"
               and policy.get("current_visual_test") is False and policy.get("database")==database
               and policy.get("runtimeSha256")==runtime,"Unknown FDPL/native successor")
    e=policy["evidence"]
    def pin(row):
        p=rp.ROOT/row["path"]
        rp.require(rp.valid_sha(row.get("sha256")) and p.resolve().is_relative_to(rp.ROOT.resolve())
                   and p.is_file() and rp.file_hash(p)==row["sha256"],"FDPL successor evidence changed")
        return p
    def doc(row):return json.loads(pin(row).read_bytes())
    prior=doc(e["previous_portrait_policy"]); original=doc(e["previous_original_policy"])
    for key in ("database_receipt","runtime_file"):
        rp.require(prior["evidence"][key]["sha256"]==original["evidence"][key]["sha256"],"Prior evidence hash changed")
        original["evidence"][key]["path"]=prior["evidence"][key]["path"]
    rp.require(original==prior,"Prior approval changed beyond archived evidence locations")
    check(prior,policy["priorRuntimeSha256"],policy["priorDatabase"])
    proof=doc(e["identity_proof"]); db=doc(e["database_receipt"]); seal=doc(e["runtime_seal"])
    previous=doc(proof["priorDatabaseReceipt"]); candidate=doc(proof["databaseReceipt"])
    a=pin(proof["previousTemplate"]).read_bytes(); b=pin(proof["newTemplate"]).read_bytes()
    differences=[[i,x,y] for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    rp.require(len(a)==len(b) and differences==proof["differences"]==[[216208,152,0],[216209,8,16],[216224,183,186],[216225,198,43],[216226,98,164],[216227,19,2]]
               and previous["tables"]==candidate["tables"]==db["tables"]
               and all(previous["archives"][k]["resultSha256"]==v for k,v in policy["priorDatabase"].items())
               and all(db["archives"][k]["resultSha256"]==v for k,v in database.items())
               and proof["previousTemplate"]["sha256"]==policy["priorDatabase"]["data0/DB_TEMPLATES.dat"]
               and proof["newTemplate"]["sha256"]==database["data0/DB_TEMPLATES.dat"]
               and policy["priorDatabase"]["data0/DB_TEAMS.dat"]==database["data0/DB_TEAMS.dat"]
               and proof["databaseReceipt"]["sha256"]==e["database_receipt"]["sha256"]
               and proof["runtimeVerification"]==e["runtime_seal"],"FDPL identity proof mismatch")
    actual_changes={row["name"] for row in seal["objectParity"] if not row["normalizedEqual"]}
    allowed={"AllocationTrial.obj","FranchiseHistory.obj","FranchiseRuntime.obj","MaddenDisplay.obj","MappedEditPreview.obj","PregameDepthChart.obj","WeekStateRecovery.obj"}
    rp.require(len(seal["objectParity"])==35 and actual_changes==allowed==set(seal["approvedObjectChanges"])
               and not seal["changedExecutableSections"] and seal["disallowedMarkersAbsent"] is True
               and seal["builtRuntimeSha256"]==runtime==db["finance"]["gameplaySha256"]==rp.file_hash(pin(e["runtime_file"]))
               and proof["portraitArchive"]==policy["portraitArchiveSha256"]==rp.REFERENCE_SHA
               and policy["portraitMaskSha256"]==rp.MASKED_SHA and policy["portraitArchiveCount"]==rp.COUNT,
               "FDPL successor paired runtime or portrait proof mismatch")
    return None