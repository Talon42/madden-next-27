from pathlib import Path
import subprocess,sys,os,hashlib
os.chdir(Path(__file__).resolve().parent)
def run():
 subprocess.run([sys.executable,'-B','run.py'],check=True,stdout=subprocess.DEVNULL)
 return Path('outputs.json').read_bytes()
a=run()
b=run()
if a!=b:raise ValueError('Output hashes differ')
print('Two fresh processes agree:',hashlib.sha256(b).hexdigest())
