"""Opt-in, bounded, WOW64 hardware trace. Attach to an already running game.

No WriteProcessMemory, DLL injection, game launches, or executable edits. Four
per-thread hardware execute breakpoints; restore debug registers on detach.
Requires exclusive operator control and an already loaded disposable save.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import time

from native_finance_trace_plan import PROBES, TEXT, TEXT_BASE, GAME, PINNED_SHA, OUT, INCIDENT, MODS, RUNS

K = C.WinDLL('kernel32', use_last_error=True)
DWORD = W.DWORD
PTR = C.c_void_p
ULONG_PTR = C.c_size_t
HANDLE = W.HANDLE
CONTEXT_FLAGS = 0x10013  # WOW64 control, integer, debug-register groups
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
THREAD_ACCESS = 0x0002 | 0x0008 | 0x0010 | 0x0040  # suspend/get/set/query
DBG_CONTINUE = 0x00010002
DBG_EXCEPTION_NOT_HANDLED = 0x80010001
EXCEPTION_SINGLE_STEP = 0x80000004
WOW64_SINGLE_STEP = 0x4000001E
EXCEPTION_BREAKPOINT = 0x80000003
WOW64_BREAKPOINT = 0x4000001F

# Keep exact 32-bit structure layout even from a 64-bit Python process.
class WOW64Context(C.Structure):
    _fields_ = [('ContextFlags',DWORD)]+[(x,DWORD) for x in ('Dr0','Dr1','Dr2','Dr3','Dr6','Dr7')]+[
        ('FloatSave',C.c_ubyte*112)]+[(x,DWORD) for x in (
        'SegGs','SegFs','SegEs','SegDs','Edi','Esi','Ebx','Edx','Ecx','Eax',
        'Ebp','Eip','SegCs','EFlags','Esp','SegSs')]+[('ExtendedRegisters',C.c_ubyte*512)]

class ExceptionRecord(C.Structure):
    _fields_=[('code',DWORD),('flags',DWORD),('parent',PTR),('address',PTR),
              ('parameter_count',DWORD),('info',ULONG_PTR*15)]
class ExceptionInfo(C.Structure):
    _fields_=[('record',ExceptionRecord),('first_chance',DWORD)]
class CreateThread(C.Structure):
    _fields_=[('thread',HANDLE),('local',PTR),('start',PTR)]
class CreateProcess(C.Structure):
    _fields_=[('file',HANDLE),('process',HANDLE),('thread',HANDLE),('base',PTR),
              ('debug_offset',DWORD),('debug_size',DWORD),('local',PTR),('start',PTR),
              ('image_name',PTR),('unicode',W.WORD)]
class LoadDll(C.Structure):
    _fields_=[('file',HANDLE),('base',PTR),('debug_offset',DWORD),('debug_size',DWORD),
              ('image_name',PTR),('unicode',W.WORD)]
class EventUnion(C.Union):
    _fields_=[('exception',ExceptionInfo),('create_thread',CreateThread),
              ('create_process',CreateProcess),('load_dll',LoadDll),('exit_code',DWORD)]
class DebugEvent(C.Structure):
    _fields_=[('code',DWORD),('pid',DWORD),('tid',DWORD),('u',EventUnion)]

def bind(name,result,args):
    f=getattr(K,name); f.restype=result; f.argtypes=args; return f
OpenProcess=bind('OpenProcess',HANDLE,[DWORD,W.BOOL,DWORD])
ReadProcessMemory=bind('ReadProcessMemory',W.BOOL,[HANDLE,PTR,PTR,C.c_size_t,C.POINTER(C.c_size_t)])
CloseHandle=bind('CloseHandle',W.BOOL,[HANDLE])
OpenThread=bind('OpenThread',HANDLE,[DWORD,W.BOOL,DWORD])
GetContext=bind('Wow64GetThreadContext',W.BOOL,[HANDLE,C.POINTER(WOW64Context)])
SetContext=bind('Wow64SetThreadContext',W.BOOL,[HANDLE,C.POINTER(WOW64Context)])
SuspendThread=bind('Wow64SuspendThread',DWORD,[HANDLE])
ResumeThread=bind('ResumeThread',DWORD,[HANDLE])
DebugAttach=bind('DebugActiveProcess',W.BOOL,[DWORD])
DebugDetach=bind('DebugActiveProcessStop',W.BOOL,[DWORD])
DebugNoKill=bind('DebugSetProcessKillOnExit',W.BOOL,[W.BOOL])
WaitEvent=bind('WaitForDebugEvent',W.BOOL,[C.POINTER(DebugEvent),DWORD])
Continue=bind('ContinueDebugEvent',W.BOOL,[DWORD,DWORD,DWORD])
IsWow64=bind('IsWow64Process',W.BOOL,[HANDLE,C.POINTER(W.BOOL)])
QueryImage=bind('QueryFullProcessImageNameW',W.BOOL,[HANDLE,DWORD,W.LPWSTR,C.POINTER(DWORD)])
GetExitCodeThread=bind('GetExitCodeThread',W.BOOL,[HANDLE,C.POINTER(DWORD)])

def check(ok,label):
    if not ok: raise C.WinError(C.get_last_error(),label)
    return ok

@contextmanager
def handle(h,label):
    check(h,label)
    try: yield h
    finally: CloseHandle(h)

def context(h):
    c=WOW64Context(); c.ContextFlags=CONTEXT_FLAGS
    check(GetContext(h,C.byref(c)),'Wow64GetThreadContext')
    return c

def regs(c):
    return [getattr(c,x) for x in ('Dr0','Dr1','Dr2','Dr3','Dr6','Dr7')]

def read(h,address,size):
    b=C.create_string_buffer(size); n=C.c_size_t()
    check(ReadProcessMemory(h,address,b,size,C.byref(n)),'ReadProcessMemory')
    if n.value!=size: raise RuntimeError('Short process read')
    return b.raw

def process_image(h):
    b=C.create_unicode_buffer(32768); n=DWORD(len(b))
    check(QueryImage(h,0,b,C.byref(n)),'QueryFullProcessImageNameW')
    return Path(b.value)

def output_row(h,c,site):
    # Native locations validated statically in native_finance_trace_plan.py.
    # Use only stack/register reads; no database queries or reentrant callbacks.
    row={'name':site,'EIP':hex(c.Eip),'EAX':c.Eax,'EBX':c.Ebx,'ECX':c.Ecx,
         'EDX':c.Edx,'ESI':c.Esi,'EDI':c.Edi,'ESP':hex(c.Esp)}
    if site.startswith('fill_'):
        if c.Esi!=1: return None  # CIN team ID
        frame=read(h,c.Esp+(0x14 if site=='fill_relief_call' else 0),0x98)
        u=lambda off:int.from_bytes(frame[off:off+4],'little')
        row.update(team=c.Esi,candidate=u(0x14),mask=u(0x1c),
                   quoted_hit_units=u(0x40),room_units=u(0x44),
                   controlled_mask_ptr=hex(u(0x50)),cap_enabled=u(0x54))
        control_ptr=u(0x50); control_index=u(0x60); control_bit=u(0x94)
        if control_ptr and control_index<32 and control_bit<=0xff:
            control_byte=read(h,control_ptr+control_index,1)[0]
            row.update(cfuc_mask_byte=control_byte,cfuc_mask_bit=control_bit,
                       cfuc_masked=(control_byte&control_bit)==control_bit)
        if site=='fill_relief_call': row.update(shortfall_units=c.Edi)
    elif site=='warning_active_code':
        if c.Ebx!=1: return None
        row.update(team=c.Ebx,active_group=c.Edi,warning_code=0x6d)
    return row

def validate(h,sites,smoke=False):
    wow=W.BOOL(False)
    check(IsWow64(h,C.byref(wow)),'IsWow64Process')
    if not wow.value: raise RuntimeError('Target is not a WOW64 x86 process')
    image=process_image(h)
    if not smoke:
        if image.resolve()!=(GAME/'mainapp.exe').resolve(): raise RuntimeError('Wrong process executable')
        digest=sha256(image.read_bytes()).hexdigest()
        if digest!='d809321038aefa0e0ceba439475820293f5dc17a5096a52d4f0e5dd4f133cfeb':
            raise RuntimeError('Executable hash mismatch')
        journal=json.loads((MODS/'Franchise/Simulator/Run Data/Runs'/RUNS['65']/'run.json').read_text())
        for name,digest in (journal['pins']|journal['runtime_pins']).items():
            if sha256((GAME/name).read_bytes()).hexdigest()!=digest:
                raise RuntimeError('Historical run pin mismatch: '+name)
        b=TEXT.read_bytes()
        if sha256(b).hexdigest()!=PINNED_SHA: raise RuntimeError('Native capture mismatch')
        for name,address in sites.items():
            a,n,_=PROBES[name]
            if address!=a or read(h,address,n)!=b[a-TEXT_BASE:a-TEXT_BASE+n]:
                raise RuntimeError('Live probe pin mismatch: '+name)
    return str(image)

def run(pid,sites,out,seconds,smoke=False,stop_at_warning=True,smoke_stop_count=3):
    if C.sizeof(PTR)!=8 or C.sizeof(WOW64Context)!=716 or DebugEvent.u.offset!=16 or C.sizeof(DebugEvent)!=176:
        raise RuntimeError('Unexpected Win32 ABI; refuse attach')
    if not 1<=len(sites)<=4: raise ValueError('Four hardware slots maximum')
    threads={}  # tid -> original debug registers
    installed=dict(zip(sites.values(),sites))
    started=time.monotonic(); attached=False; exited=False; events=0; captured=0
    active_exception=None; restored=False
    with handle(OpenProcess(PROCESS_QUERY_INFORMATION|PROCESS_VM_READ,False,pid),'OpenProcess') as ph, out.open('x',encoding='utf-8') as log:
        image=validate(ph,sites,smoke=smoke)
        def emit(obj):
            obj.update(elapsed=round(time.monotonic()-started,6))
            log.write(json.dumps(obj)+'\n');log.flush()
        emit({'event':'validated','pid':pid,'image':image,'sites':{k:hex(v) for k,v in sites.items()}})
        def set_breakpoints(tid):
            if tid in threads:return
            with handle(OpenThread(THREAD_ACCESS,False,tid),'OpenThread') as th:
                c=context(th); original=regs(c)
                if c.Dr7&0xff: raise RuntimeError(f'Thread {tid} already has active debug registers')
                for i,a in enumerate(installed):setattr(c,'Dr'+str(i),a)
                c.Dr7=(c.Dr7&~0xffff00ff)|sum(1<<(i*2) for i in range(len(installed)))
                # Save originals before SetThreadContext to ensure cleanup on a reported error.
                threads[tid]=original
                check(SetContext(th,C.byref(c)),'Arm hardware execute breakpoints')
        def restore_all(event_stopped):
            failures=[]; restored=[]
            for tid,original in list(threads.items()):
                th=OpenThread(THREAD_ACCESS,False,tid)
                if not th:
                    # An already-exited thread cannot retain hardware breakpoints.
                    if C.get_last_error()==87:continue
                    failures.append((tid,'OpenThread',C.get_last_error()));continue
                suspended=False
                try:
                    code=DWORD(); check(GetExitCodeThread(th,C.byref(code)),'GetExitCodeThread')
                    if code.value!=259:continue
                    if not event_stopped:
                        check(SuspendThread(th)!=0xffffffff,'Suspend for debug-register restore')
                        suspended=True
                    c=context(th)
                    for name,value in zip(('Dr0','Dr1','Dr2','Dr3','Dr6','Dr7'),original):
                        setattr(c,name,value)
                    # Restore only debug registers. Do not rewind/change integer or control state.
                    c.ContextFlags=0x10010
                    check(SetContext(th,C.byref(c)),'Restore original debug registers')
                    verified=context(th)
                    if regs(verified)!=original: raise RuntimeError('Debug-register restoration verification failed')
                    restored.append(tid)
                except Exception as e:failures.append((tid,str(e)))
                finally:
                    if suspended:ResumeThread(th)
                    CloseHandle(th)
            emit({'event':'restore','threads':restored,'failures':failures})
            if failures:raise RuntimeError(f'Failed debug-register restoration: {failures}')
        def drain_after_restore():
            # A hardware trap can have been queued immediately before the
            # asynchronous timeout/suspension. Consume only traps at our
            # own pinned sites (no other exception is swallowed).
            # No new breakpoints are armed during teardown.
            quiet_until=time.monotonic()+.75
            hard_end=time.monotonic()+5
            while time.monotonic()<quiet_until:
                if time.monotonic()>hard_end:raise RuntimeError('Debug-event drain did not settle')
                ev=DebugEvent()
                if not WaitEvent(C.byref(ev),100):
                    if C.get_last_error() not in (0,121,258):raise C.WinError(C.get_last_error(),'Drain WaitForDebugEvent')
                    continue
                flags=DBG_CONTINUE
                if ev.code==1:
                    rec=ev.u.exception.record;flags=DBG_EXCEPTION_NOT_HANDLED
                    if rec.code in (EXCEPTION_SINGLE_STEP,WOW64_SINGLE_STEP) and ev.tid in threads:
                        th=OpenThread(THREAD_ACCESS,False,ev.tid)
                        if th:
                            try:
                                c=context(th)
                                if c.Eip in installed:
                                    original=threads[ev.tid]
                                    for name,value in zip(('Dr0','Dr1','Dr2','Dr3','Dr6','Dr7'),original):
                                        setattr(c,name,value)
                                    c.EFlags|=0x10000
                                    check(SetContext(th,C.byref(c)),'Restore queued hardware event')
                                    flags=DBG_CONTINUE
                                    emit({'event':'drained_queued_probe','tid':ev.tid,'name':installed[c.Eip]})
                            finally:CloseHandle(th)
                elif ev.code==3 and ev.u.create_process.file:CloseHandle(ev.u.create_process.file)
                elif ev.code==6 and ev.u.load_dll.file:CloseHandle(ev.u.load_dll.file)
                check(Continue(ev.pid,ev.tid,flags),'Continue drain event')
                if ev.code==5:return True
                quiet_until=time.monotonic()+.75
            return False
        try:
            check(DebugAttach(pid),'DebugActiveProcess');attached=True
            check(DebugNoKill(False),'DebugSetProcessKillOnExit(FALSE)')
            attach_breakpoint_seen=False
            emit({'event':'attached','ready_after':'initial debugger breakpoint'})
            while time.monotonic()-started<seconds:
                ev=DebugEvent()
                if not WaitEvent(C.byref(ev),min(250,max(1,int((seconds-(time.monotonic()-started))*1000)))):
                    err=C.get_last_error()
                    if err in (0,121,258):continue
                    raise C.WinError(err,'WaitForDebugEvent')
                events+=1
                flags=DBG_CONTINUE; done=False
                active_exception=(ev.pid,ev.tid,flags)
                if ev.pid!=pid:raise RuntimeError('Unexpected debugged PID')
                if ev.code==3: # CREATE_PROCESS_DEBUG_EVENT
                    if ev.u.create_process.file:CloseHandle(ev.u.create_process.file)
                    set_breakpoints(ev.tid)
                elif ev.code==2:set_breakpoints(ev.tid)
                elif ev.code==4:threads.pop(ev.tid,None)
                elif ev.code==5:exited=True;done=True
                elif ev.code==6:
                    if ev.u.load_dll.file:CloseHandle(ev.u.load_dll.file)
                elif ev.code==1:
                    rec=ev.u.exception.record
                    flags=DBG_EXCEPTION_NOT_HANDLED
                    active_exception=(ev.pid,ev.tid,flags)
                    if rec.code in (EXCEPTION_BREAKPOINT,WOW64_BREAKPOINT) and not attach_breakpoint_seen:
                        attach_breakpoint_seen=True;flags=DBG_CONTINUE
                        emit({'event':'ready','message':'Debugger ready; operator may run the disposable action'})
                    elif rec.code in (EXCEPTION_SINGLE_STEP,WOW64_SINGLE_STEP):
                        with handle(OpenThread(THREAD_ACCESS,False,ev.tid),'OpenThread') as th:
                            c=context(th)
                            name=installed.get(c.Eip)
                            # DR6 B0-B3 identifies our hardware slot, not unrelated single step.
                            if name is not None and c.Dr6 & (1<<list(installed).index(c.Eip)):
                                flags=DBG_CONTINUE
                                active_exception=(ev.pid,ev.tid,flags)
                                try:row=output_row(ph,c,name)
                                except OSError as e:
                                    row=None;emit({'event':'probe_read_failure','tid':ev.tid,'name':name,'error':str(e)})
                                if row is not None:
                                    captured+=1;emit({'event':'probe','tid':ev.tid,**row})
                                # Execute the interrupted instruction exactly once. RF suppresses retrigger.
                                c.EFlags|=0x10000
                                c.Dr6 &= ~0xf
                                check(SetContext(th,C.byref(c)),'Resume hardware execute breakpoint')
                                if row is not None and ((name=='warning_active_code' and stop_at_warning) or (smoke and smoke_stop_count and captured>=smoke_stop_count)):done=True
                    active_exception=(ev.pid,ev.tid,flags)
                if done:
                    if not exited:restore_all(True);restored=True
                    check(Continue(ev.pid,ev.tid,flags),'Continue final debug event');active_exception=None
                    break
                check(Continue(ev.pid,ev.tid,flags),'ContinueDebugEvent');active_exception=None
            emit({'event':'finished','debug_events':events,'recorded_probes':captured,'target_exited':exited})
        finally:
            if attached and not exited:
                # Restore while stopped at a pending event, or suspend individual threads.
                # Never detach with a probe still armed.
                if threads and not restored:restore_all(active_exception is not None)
                if active_exception:check(Continue(*active_exception),'Continue pending debug event')
                exited=drain_after_restore() if threads else False
                if not exited:check(DebugDetach(pid),'DebugActiveProcessStop')
                emit({'event':'detached','pid':pid})
    return captured

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pid',type=int,required=True)
    ap.add_argument('--seconds',type=int,default=90)
    ap.add_argument('--label',required=True,help='Unique filename stub; no overwrites')
    ap.add_argument('--disposable-confirmed',action='store_true',help='Operator verified disposable save and exclusive game session')
    ap.add_argument('--disposable-save',help='Unique named .fra clone of the pinned Week8 archive; verified with its companion')
    ap.add_argument('--smoke-address',type=lambda s:int(s,0),help=argparse.SUPPRESS)
    args=ap.parse_args()
    if not 1<=args.seconds<=300 or not args.label.replace('_','').replace('-','').isalnum():
        ap.error('Invalid duration or output label')
    if not args.disposable_confirmed:ap.error('A verified disposable save and exclusive session are required')
    sites={name:PROBES[name][0] for name in ('fill_price_gate','fill_controlled_reject','fill_relief_call','warning_active_code')}
    if args.smoke_address is not None:sites={'smoke':args.smoke_address}
    if args.smoke_address is None:
        if not args.disposable_save or not args.disposable_save.isalnum() or len(args.disposable_save)>16:
            ap.error('Supply an alphanumeric unique disposable save name (no extension)')
        source=INCIDENT; clone=GAME/'Saves/Saved'/(args.disposable_save+'.fra')
        source_state=source.with_suffix('.fra.progression')
        clone_state=GAME/'Saves/Progression'/(args.disposable_save+'.fra.progression')
        expected=('6c31cb1910b697a48b91c54dac969e16728dc191c15b000cedc6f2e37e32f3f6',
                  '9105e920adfb9ddce96bd525479d5c439b77d5bd540327a8f1f6ba9f9548cd44')
        for p,digest in zip((source,source_state,clone,clone_state),expected*2):
            if p.is_symlink() or not p.is_file() or sha256(p.read_bytes()).hexdigest()!=digest:
                ap.error('Disposable input/source hash mismatch: '+str(p))
    OUT.mkdir(parents=True,exist_ok=True)
    n=run(args.pid,sites,OUT/(args.label+'.jsonl'),args.seconds,smoke=args.smoke_address is not None)
    print('Recorded probes',n)

if __name__=='__main__': main()
