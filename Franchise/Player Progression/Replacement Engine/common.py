from pathlib import Path
import os,sys,csv,json,math
OUT=Path(__file__).resolve().parent
os.chdir(OUT.parent/'Native Research')
sys.path.insert(0,os.getcwd())
import joint_feedback as F
import numpy as np
J=F.J; R=J.R
TMP=OUT/'Evidence Data'
TMP.mkdir(exist_ok=True)
arms=['confirm','train','holdout','sim018']
def write(name,header,rows):
 with (OUT/(name+'.csv')).open('w',newline='') as fd:
  w=csv.writer(fd);w.writerow(header.split());w.writerows(rows)
def data(arm):
 d=J.load_data(arm)[1].astype(int)
 f=F.load(arm)
 look={(r[0],r[2]):r for r in f if r[5]<32}
 a=np.array([look[y,p] for y,p in d[:,:2]])
 assert np.all(a[:,3]==d[:,2]) and np.all(a[:,10]==d[:,8])
 return d,a
