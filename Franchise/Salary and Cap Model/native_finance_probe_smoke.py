"""Explicit optional smoke: attach only to a locally built synthetic x86 executable.

From an x86 VS Developer Prompt compile native_finance_probe_smoke.cpp in
the ignored output folder. Never launch this as part of general unittest.
"""
from datetime import datetime
import subprocess
from native_finance_live_probe import run,OUT

def main():
    fixture=OUT/'HardwareProbeSmoke/native_finance_probe_smoke.exe'
    if not fixture.is_file():raise SystemExit('Build the synthetic fixture per Veteran Contract Diagnostics.md')
    cases=[('single',4,3),('single',2,0),('single',1.7,0),('single',2.1,0),
           ('multi',.25,0),('multi',.9,0),('multi',1.02,0),('multi',1.55,0),('multi',1.62,0)]
    for i,(mode,seconds,count) in enumerate(cases):
        p=subprocess.Popen([str(fixture),mode],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,cwd=fixture.parent)
        try:
            sites={f'smoke_{j}':int(a,16) for j,a in enumerate(p.stdout.readline().split())}
            assert len(sites)==(1 if mode=='single' else 4)
            n=run(p.pid,sites,OUT/('hardware-retest-'+datetime.now().strftime('%Y%m%d%H%M%S')+f'-{i}.jsonl'),
                  seconds,smoke=True,smoke_stop_count=count)
            output,error=p.communicate(timeout=10)
            expected='25' if mode=='single' else '30 30 30 30'
            assert output.strip()==expected and p.returncode==0,(output,error,p.returncode)
            assert (n==0 if seconds<.5 else n>0)
            print(mode,seconds,n,'probes; unchanged fixture completed',flush=True)
        finally:
            if p.poll() is None:p.terminate();p.wait()
if __name__=='__main__':main()
