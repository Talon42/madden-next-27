from pathlib import Path
import subprocess,sys,hashlib,os,json
os.chdir(Path(__file__).resolve().parent)
def hashes():
 return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path('.').rglob('*')) if p.suffix in ['.csv','.svg','.html']}
before=hashes()
for script in ['study.py','checks.py']:
 subprocess.run([sys.executable,'-B',script],check=True,stdout=subprocess.DEVNULL)
assert before==hashes()
Path('manifest.json').write_text(json.dumps(before,indent=2))
print('Identical',len(before))
