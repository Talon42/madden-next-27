from pathlib import Path
import json, subprocess, tempfile, shutil
root=Path(__file__).resolve().parents[2]
stock=root/'Borderless Window/Game'
catalog=root/'Franchise/Schedule/Local/InstallerCandidate'
cli=root/'Installer_Source/Local/Build/Madden05ModTool.exe'
f=catalog/'Franchise/mod.json'
m=json.loads(f.read_text(encoding='utf8'))
with tempfile.TemporaryDirectory(prefix='MaddenMergeCheck-') as td:
 t=Path(td);(t/'catalog').mkdir();(t/'baseline').mkdir()
 for d in catalog.iterdir():
  if d.is_dir(): shutil.copytree(d,t/'catalog'/d.name)
 for rel in ['data0/DB_TEMPLATES.dat','data0/DB_TEAMS.dat','data0/StreamedData.db',
             'data0/UIS_LIB_FONTS.dat','data1/STADATA.dat']:
  dest=t/'baseline'/rel;dest.parent.mkdir(exist_ok=True,parents=True)
  shutil.copyfile(stock/rel,dest)
 def plan(profile='Full',extra=()):
  return subprocess.run([cli,'plan','--mods',t/'catalog','--baseline',t/'baseline','--profile',profile,*extra],
      capture_output=True,text=True)
 for profile,extra in [('VanillaPortable',()),('CoreOnly',()),('Full',()),('Custom',('--select','controller-config'))]:
  r=plan(profile,extra)
  if r.returncode: raise SystemExit(profile+': '+r.stdout+r.stderr)
  print(profile, 'verified')
 duplicate=t/'catalog'/'conflict-fixture';duplicate.mkdir()
 op=m['operations'][0]; asset=m['assets'][0]
 bad=dict(schemaVersion=1,id='duplicate-fixture',name='Intentional overlap fixture',version='1.0.0',
          category='Standard',assets=[asset],operations=[op])
 (duplicate/'mod.json').write_text(json.dumps(bad),encoding='utf8')
 shutil.copytree(catalog/'Franchise'/'Assets',duplicate/'Assets')
 r=plan()
 if not r.returncode or 'Overlapping modifications:' not in (r.stdout+r.stderr):
  raise SystemExit(r.stdout+r.stderr)
 print((r.stdout+r.stderr).strip())
 assert duplicate.resolve().parent == (t/'catalog').resolve()
 shutil.rmtree(duplicate)
 file=t/'baseline'/'data0'/'DB_TEMPLATES.dat'
 data=file.read_bytes();file.write_bytes(bytes([data[0]^1])+data[1:])
 r=plan()
 if not r.returncode or 'baseline data0/DB_TEMPLATES.dat' not in (r.stdout+r.stderr):
  raise SystemExit(r.stdout+r.stderr)
 print('Unexpected archive hash rejected')
 file.write_bytes(data)
 payload=t/'catalog'/'Franchise'/asset['path']
 data=payload.read_bytes();payload.write_bytes(bytes([data[0]^1])+data[1:])
 r=plan()
 if not r.returncode: raise SystemExit('Altered payload was accepted')
 print((r.stdout+r.stderr).strip())
