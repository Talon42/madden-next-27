"""Offline bridge to the exact compiled ReplacementModel.h calculations.

Historical donor quality residuals and playing opportunities remain inputs;
roster choice, role selection, team performance and rookie supply are still
approximations, not simulated native games. The math is shared, not the game.
"""
import ctypes as C
from pathlib import Path
import numpy as np
from joint_feedback import UID,PID,TG,POS,AGE,EXP,OV,DEP,F
import joint_talent as J
assert J.ATTR[:19]==['PSTR','PAGI','PSPD','PACC','PAWR','PCTH','PCAR','PTHP','PTHA','PKPR','PKAC','PBTK','PTAK','PPBK','PRBK','PJMP','PKRT','PSTA','PINJ']
def row(x):
    # UID substitutes for POID in the synthetic league. PID may be recycled;
    # combined UID/PID + career dates remains unique across generated cohorts.
    metadata=np.column_stack((x[:,PID],x[:,UID],x[:,TG],x[:,POS],x[:,AGE],x[:,EXP],x[:,OV],np.zeros(len(x),dtype=int),x[:,DEP]))
    return np.ascontiguousarray(np.column_stack((metadata,x[:,F:F+19])),dtype=np.int32)
def ptr(a):return C.c_void_p(a.ctypes.data)
class SharedModel:
    def __init__(self):
        library=Path(__file__).resolve().parent.parent/'Build Output'/'ReplacementProgressionTrial'/'OfflineModel.dll'
        if not library.is_file():raise FileNotFoundError(f'Build the shared offline model first: {library}')
        self.lib=C.CDLL(str(library))
        self.lib.RP_StateSize.restype=C.c_int
        self.size=self.lib.RP_StateSize()
        p=C.c_void_p;i=C.c_int;q=C.c_uint64
        self.lib.RP_Start.argtypes=[p,p,p,i,i,q]
        self.lib.RP_Book.argtypes=[p,p,p,p,p,i,i,q,i,i,i]
        self.lib.RP_Age.argtypes=[p,i,i,q,i]
        self.lib.RP_AgeCal.argtypes=[p,i,i,q,i,i]
        self.lib.RP_AgeCal.restype=i
        for fn in ('RP_Start','RP_Book','RP_Age'):getattr(self.lib,fn).restype=i
    def start(self,x,year,seed):
        a=row(x);state=np.zeros((len(x),self.size),np.uint8);learning=np.empty(len(x),np.float64)
        if self.lib.RP_Start(ptr(a),ptr(state),ptr(learning),len(x),year,seed):raise ValueError('runtime start failed')
        x[:,F:F+19]=a[:,9:]
        return state,learning
    def book(self,x,state,year,stage,seed,load,grade,role=False,feedback=True,expanded_skills=False):
        a=row(x);load=np.ascontiguousarray(load,np.float64);grade=np.ascontiguousarray(grade,np.float64);bonus=np.empty(len(x),np.int32)
        if self.lib.RP_Book(ptr(a),ptr(state),ptr(load),ptr(grade),ptr(bonus),len(x),stage,seed,role,feedback,expanded_skills):raise ValueError('runtime book failed')
        x[:,F:F+19]=a[:,9:]
        return bonus
    def age(self,x,year,seed,nfl_age=False,calibration=0):
        a=row(x)
        if self.lib.RP_AgeCal(ptr(a),len(x),year,seed,nfl_age,int(calibration)):raise ValueError('runtime age failed')
        out=x[:,F:].copy();out[:,:19]=a[:,9:]
        return out
