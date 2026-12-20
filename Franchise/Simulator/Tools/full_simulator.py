"""Run the standalone Madden franchise finance audit in the verified 16:9 layout."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import copy
import base64
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
from io import BytesIO
from pathlib import Path
import os
import re
import subprocess
import queue
import threading
import sys
import time
import uuid
from dataclasses import replace

from PIL import Image, ImageChops, ImageOps
import annual_finance
import camp_probe as probe
import camp_route as route
import finance_checkpoints as finance
import simulator as sim

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[3]
REFS = HERE.parent / 'Run Data'
DETAIL = REFS / 'DetailedOffseason' / 'Original'
OVERWRITE = DETAIL.parent/'Overwrite'/'confirm-overwrite.png'
GRAY_FILE = DETAIL.parent/'FileMenu'/'gray-file-tab.png'
POST_READY = DETAIL.parent/'FileMenu'/'post-pro-bowl.png'
POST_HOVER = DETAIL.parent/'FileMenu'/'post-pro-bowl-file-highlight.png'
POST_HOVER_SHA = 'dc9f410b836ae7de114da9145b569d13d683d4fc0c59ad4256f178cc8312e466'
OWNER_WELCOME = DETAIL.parent/'FileMenu'/'owner-welcome.png'
OWNER_WELCOME_SHA = '8f9e39dfede145b91fe295ad545b9f15f8b92605bac481b28fdd78a1cc008c90'
POST_READY_SHA = '51471538902d9b81ccd68d44a9a89f10a8ec3d4a998e01bb4ea4fb2360c1c9fb'
GRAY_FILE_SHA = 'f45ae86b7b8e8b089cf79cd5e21d02fb57c7f0eff1ccb2d540cca81c723db487'
SOURCE = REFS / 'CampToCamp01'
FILE_BOX = (1675,32,1818,73)
FILE_BUTTON = (1770,53)
POLL = .08
FIELD = (813,218,1397,245)
SAVE_BUTTON = (1470,1081)
DONE_BUTTON = (413,1080)
OVERWRITE_YES = (1024,613)
WAITS = {'simulate-entire-preseason':120, 'simulate-entire-regular':360,
         'simulate-entire-playoffs':160,'super-bowl-sim-menu':110,'pro-bowl-sim-menu':110,
         'confirm-enter-ufa':360,'confirm-depth-chart':360,'confirm-start-season':360}
DETAIL_PHASES = {
    'RFA': ('rfa', {15}), 'ReSign': ('resign', {16}),
    'BeforeFA': ('before_market', {20,21}), 'AfterFA': ('after_market', {20,21,22}),
}
CHECKPOINTS = {
    'Camp': 'training_camp', 'Pre': 'opening', 'Reg': 'regular', 'Post': 'year_end',
    **{name: spec[0] for name,spec in DETAIL_PHASES.items()},
}


def png(im):
    with BytesIO() as out:
        im.save(out,format='PNG')
        return out.getvalue()


def compact(s):
    return re.sub('[^A-Z0-9]', '', s.upper())


def normalize_name(s):
    return ''.join(s.split()).upper()


def slot_fingerprint(path):
    sim.need(path.resolve()==path and path.is_file(),'Current game save is missing or redirected')
    before=path.stat()
    data=sim.stable_read(path)
    after=path.stat()
    sim.need((before.st_mtime_ns,before.st_size)==(after.st_mtime_ns,after.st_size),
             'Current game save changed while it was read')
    return [after.st_mtime_ns,after.st_size,sim.sha(data)],data


class OCR:
    def __init__(self):
        self.p = subprocess.Popen(
            [str(Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'),
             '-NoProfile','-NonInteractive','-Command',(HERE/'checkpoint_ocr.ps1').read_text(encoding='ascii')],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='ascii',
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.results=queue.Queue()
        def listen():
            for line in self.p.stdout:
                self.results.put(line)
            self.results.put(None)
        self.reader=threading.Thread(target=listen,daemon=True)
        self.reader.start()
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=4)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.reader.join(timeout=2)
        self.p.stdout.close()
    def read(self,frame,box,scale=2,flip=False):
        im = frame.crop(box).convert('L')
        if flip:
            im = ImageOps.invert(im)
        im = ImageOps.autocontrast(im)
        im = im.resize((im.width*scale,im.height*scale),Image.Resampling.BICUBIC).convert('RGB')
        self.p.stdin.write(base64.b64encode(png(im)).decode('ascii')+'\n')
        self.p.stdin.flush()
        try:
            response=self.results.get(timeout=12)
        except queue.Empty as exc:
            raise Wait('Windows OCR did not respond in 12 seconds') from exc
        sim.need(bool(response),'Windows OCR did not return a result')
        rows = json.loads(response)
        sim.need(isinstance(rows,list),f'Windows OCR failed: {rows}')
        return rows
    def has(self,frame,box,phrase):
        return compact(phrase) in compact(' '.join(r['text'] for r in self.read(frame,box)))
    def exact_name(self,frame,name):
        # Read only the tightly cropped filename. Whitespace inserted by OCR
        # between letters is harmless; punctuation and substituted letters
        # still fail. Never accept a fuzzy match.
        for box,scale,flip in (((812,218,1080,245),2,False),
                               ((812,218,1080,245),3,False),
                               (FIELD,2,False)):
            try:
                text=''.join(c for row in self.read(frame,box,scale,flip)
                             for c in row['text'] if not c.isspace()).upper()
            except json.JSONDecodeError:
                continue
            if text==name:
                return True
        return False
    def overwrite_name(self,frame,name):
        expected=normalize_name(name)
        rows=self.read(frame,(690,490,1355,530),2)
        rendered=normalize_name(' '.join(r['text'] for r in rows))
        return rendered in (expected,expected+'?')

    def current_name(self,frame):
        # Limit OCR to the Current File line. Remove the game's animated
        # backdrop on the second read; do not use the selected list item.
        box=(809,272,1397,305)
        for image,scale in ((frame,2),(route.Reference.white_mask(frame),3)):
            name=' '.join(r['text'] for r in self.read(image,box,scale)).strip()
            if re.fullmatch(r'[A-Za-z0-9 _-]{1,30}',name) and compact(name):
                return name
        return ''

    def unsaved(self,frame):
        return any('UNSAVED' in compact(r['text'])
                   for r in self.read(frame,(935,479,1500,950),1))
    def save_item(self,frame):
        # Only a standalone Save / Save As menu entry qualifies. Never
        # match the in-game table, the menu masthead, Load or Delete.
        box=(1390,74,1987,345)
        rows=self.read(frame,box)
        matches=[r for r in rows if compact(r['text']) in ('SAVE','SAVEAS') and r['words']]
        if len(matches)!=1:
            return None
        first=matches[0]['words'][0]
        return (round(box[0]+(first['x']+first['w']/2)/2),
                round(box[1]+(first['y']+first['h']/2)/2))


def ref_image(path,boxes,button=None,glyphs=False):
    with Image.open(BytesIO(sim.stable_read(path))) as im:
        sim.need(im.size==probe.SIZE,f'Wrong reference dimensions: {path}')
        return route.Reference(im.convert('RGB'),tuple((tuple(b[:4]),b[4]) for b in boxes),button,glyphs)


def filename_selected(frame):
    # Madden highlights selected text red on the black Save As field.
    # Exclude the bright letters and the text box border.
    crop=frame.crop((815,219,1015,243)).convert('RGB')
    return sum(r>=120 and r>=g+50 and r>=b+50
               for r,g,b in crop.get_flattened_data())>=130


class KeyInput(C.Structure):
    _fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),
              ('time',W.DWORD),('extra',C.c_size_t)]


class MouseInput(C.Structure):
    _fields_=[('dx',W.LONG),('dy',W.LONG),('data',W.DWORD),('flags',W.DWORD),
              ('time',W.DWORD),('extra',C.c_size_t)]


class InputPayload(C.Union):
    _fields_=[('keyboard',KeyInput),('mouse',MouseInput)]


class InputEvent(C.Structure):
    _fields_=[('kind',W.DWORD),('payload',InputPayload)]


def send_footer_click(window,target,checked,button,predicate):
    """The bottom-right footer sometimes ignores window-posted mouse input."""
    sim.need(window.click_target(target,button)==checked,'Madden footer moved before the click')
    _,x,y=checked
    left,top,_,_=target[2]
    move=window.u.SetCursorPos
    move.argtypes=(C.c_int,C.c_int)
    move.restype=W.BOOL
    if not move(left+x,top+y):
        raise probe.BeforePress('Could not position the pointer over Advance to Off-Season')
    time.sleep(.15)
    if window.current()!=target or not predicate(window.sample(target)):
        raise probe.BeforePress('The completed Pro Bowl screen changed while hovering')
    if window.click_target(target,button)!=checked:
        raise probe.BeforePress('The bottom-right footer is no longer under the pointer')
    send=window.u.SendInput
    send.argtypes=(W.UINT,C.POINTER(InputEvent),C.c_int)
    send.restype=W.UINT
    events=(InputEvent*2)(
        InputEvent(0,InputPayload(mouse=MouseInput(0,0,0,2,0,0))),
        InputEvent(0,InputPayload(mouse=MouseInput(0,0,0,4,0,0))))
    sent=send(2,events,C.sizeof(InputEvent))
    if sent==1:
        send(1,C.byref(events[1]),C.sizeof(InputEvent))
    if sent!=2:
        raise OSError('Windows did not confirm the Advance to Off-Season click')


def type_filename(window,target,name):
    # Button messages work for this UI, but its text editor polls keys.
    # Send only normal letter presses while the verified game has focus.
    map_key=window.u.MapVirtualKeyW
    map_key.argtypes=(W.UINT,W.UINT)
    map_key.restype=W.UINT
    send=window.u.SendInput
    send.argtypes=(W.UINT,C.POINTER(InputEvent),C.c_int)
    send.restype=W.UINT
    scans=[map_key(ord(letter),0) for letter in name]
    sim.need(all(0<scan<128 for scan in scans),'Unable to map scratch filename keys')
    for scan in scans:
        sim.need(window.current()==target,'Madden lost focus during filename entry')
        event=InputEvent(1,InputPayload(keyboard=KeyInput(0,scan,8,0,0)))
        sim.need(send(1,C.byref(event),C.sizeof(event))==1,'Windows did not deliver a filename key')
        try:
            time.sleep(.05)
        finally:
            event.payload.keyboard.flags=10
            sim.need(send(1,C.byref(event),C.sizeof(event))==1,'Windows did not release a filename key')
        time.sleep(.04)


dark_label_mask=route.dark_label_mask

class FormReference:
    def __init__(self,body,labels):
        self.body=body
        self.image=body.image
        self.button=body.button
        self.labels=[(box,dark_label_mask(self.image.crop(box))) for box in labels]

    def matches(self,frame):
        if not self.body.matches(frame):
            return False
        for box,expected in self.labels:
            observed=dark_label_mask(frame.crop(box))
            union=ImageChops.lighter(observed,expected).histogram()[255]
            diff=ImageChops.difference(observed,expected).histogram()[255]
            if not union or diff>union*.23:
                return False
        return True


class ScheduleReference(FormReference):
    # Track the native completed checkmarks, not the animated background
    # visible through and around each indicator.
    marks=((255,480,309,524),(255,576,309,620),
           (255,672,309,716),(1150,576,1204,620))

    def __init__(self,body,labels):
        super().__init__(body,labels)
        self.progress=tuple(self.mark(self.image,box) for box in self.marks)

    @staticmethod
    def mark(frame,box):
        crop=frame.crop(box).convert('RGB')
        a,b,c=crop.split()
        red=sum(r>100 and 2*r>=3*g and 2*r>=3*h
                for r,g,h in zip(a.tobytes(),b.tobytes(),c.tobytes()))
        white=route.Reference.white_mask(crop).histogram()[255]
        if not 270<=white<=540:
            return None
        return True if red>=110 else False if red<=35 else None

    def matches(self,frame):
        return (super().matches(frame) and None not in self.progress and
                tuple(self.mark(frame,box) for box in self.marks)==self.progress)


# Each index identifies a button anchor; the other anchors still prove
# the dialog title, question, icon or the relevant hub behind it.
POPUP_BUTTON_ANCHORS={
    'preseason-confirm':(2,), 'tv-contract':(2,),
    'simulate-menu':(1,2), 'simulate-entire-preseason':(1,2),
    'advance-to-regular':(1,2), 'regular-sim-menu':(1,2), 'trade-deadline':(2,),
    'simulate-entire-regular':(1,2), 'playoff-sim-menu':(1,2),
    'simulate-entire-playoffs':(1,2), 'super-bowl-sim-menu':(1,),
    'pro-bowl-sim-menu':(1,), 'confirm-owner-entry':(2,), 'post-no':(2,3),
    'owner-relocation':(2,), 'coach-vacancies':(2,),
    'confirm-offseason':(2,), 'confirm-start-season':(2,),
    'confirm-enter-rfa':(2,), 'confirm-enter-resign':(2,), 'confirm-enter-ufa':(2,),
    'confirm-depth-chart':(2,), 'confirm-new-season-after-fa':(2,),
}


def popup_reference(ref,indices):
    body=replace(ref,anchors=tuple(anchor for i,anchor in enumerate(ref.anchors) if i not in indices))
    labels=[]
    for i in indices:
        (left,top,right,bottom),_=ref.anchors[i]
        labels.append((left+9,top+5,right-9,bottom-5))
    return FormReference(body,labels)


def rules():
    refs=route.load_references(SOURCE,route.YEAR_ORDER)
    route.validate_refs(refs)
    # These anchors exclude roster rows and the EA Music popout. The
    # schedule variants include completion circles as well as the header.
    header=(90,101,715,143,12)
    content=(1350,576,1680,610,11)
    ret=(282,1069,604,1097,23)
    left=(100,102,900,142,12)
    warn=((700,432,1352,465,10),(725,488,1325,526,10),(905,594,1142,633,12))
    def detail(name,boxes,xy=None,glyphs=False,image=None):
        refs[name]=ref_image(DETAIL/((image or name)+'.png'),boxes,xy,glyphs)
    for name,xy in (
        ('schedule-before-rfa',(615,594)),
        ('schedule-before-resign',(615,690)),
        ('schedule-before-ufa',(1510,594)),
        ('schedule-fa-open',(1510,690)),
        ('schedule-fa-complete',(1510,784)),
    ):
        x,y=xy
        ref=ref_image(DETAIL/(name+'.png'),(header,),xy,True)
        refs[name]=ScheduleReference(ref,((x-200,y-14,x+200,y+10),))
    for name in ('confirm-enter-rfa','confirm-enter-resign','confirm-enter-ufa','confirm-depth-chart',
                 'confirm-new-season-after-fa'):
        detail(name,warn,(1024,613))
    for name in ('rfa-player-hub','resign-player-hub','ufa-player-hub','depth-chart'):
        # Use the title and footer lettering; the animated footer background
        # and File hover state are unrelated to the hub's identity.
        anchors=(left,ret)
        if name=='ufa-player-hub':
            anchors += ((1255,149,1502,178,14),)  # 30 days remaining
        detail(name,anchors,(411,1084),True)
    form=ref_image(DETAIL/'file-management.png',
        ((91,103,601,142,10),(632,215,806,246,16),(803,401,963,440,12)))
    save_label=(1422,1065,1520,1091)
    done_label=(360,1065,475,1091)
    refs['file-screen']=FormReference(form,(save_label,done_label))
    # During close, only the Done label matters, not the neighboring buttons.
    refs['file-done']=FormReference(replace(form,button=DONE_BUTTON),(done_label,))
    refs['file-tab']=ref_image(SOURCE/'camp.png',((*FILE_BOX,11),))
    if GRAY_FILE.is_file():
        sim.need(sim.sha(sim.stable_read(GRAY_FILE))==GRAY_FILE_SHA,'Gray File tab reference changed')
        refs['file-tab-gray']=ref_image(GRAY_FILE,((*FILE_BOX,11),(1459,35,1670,69,11)))
    if OVERWRITE.is_file():
        modal=ref_image(OVERWRITE,
            ((928,338,1124,378,10),(767,429,1281,470,10),
             (620,365,637,396,12),(1412,365,1429,396,12)),OVERWRITE_YES)
        refs['overwrite-confirm']=FormReference(modal,((979,597,1070,625),(980,686,1071,713)))
    if POST_HOVER.is_file():
        sim.need(sim.sha(sim.stable_read(POST_HOVER))==POST_HOVER_SHA,'Highlighted File tab reference changed')
        refs['file-tab-dark']=ref_image(POST_HOVER,((*FILE_BOX,11),(1459,35,1670,69,11)))
    if POST_READY.is_file():
        sim.need(sim.sha(sim.stable_read(POST_READY))==POST_READY_SHA,'Post-Pro Bowl reference changed')
        # Simulate becomes disabled after the final game. Match the permanent
        # hub labels and the actual advance footer, not the now-gray Simulate tab.
        refs['post-ready']=ref_image(POST_READY,
            ((94,103,393,141,14),(349,209,512,246,14),
             (1727,416,1880,445,14),(1406,1069,1773,1097,17)),(1788,1084),True)
    if OWNER_WELCOME.is_file():
        sim.need(sim.sha(sim.stable_read(OWNER_WELCOME))==OWNER_WELCOME_SHA,'Owner welcome reference changed')
        welcome=ref_image(OWNER_WELCOME,
            ((709,276,1347,319,10),(446,350,1463,441,10),(610,641,1426,703,10)),
            (1024,820),True)
        refs['owner-welcome']=FormReference(welcome,((976,804,1073,832),))
    # The team and staff role vary. Match the warning, Owner's Box title,
    # and all three button labels in order, not the role or the team text.
    staff=refs['training-staff']
    body=replace(staff,anchors=(((97,105,845,142),12),staff.anchors[0]))
    refs['training-staff']=FormReference(body,((936,554,1111,583),
        (942,642,1106,670),(953,728,1096,756)))
    owner=refs['confirm-owner-entry']
    refs['post-no']=replace(owner,anchors=owner.anchors+(((924,641,1124,682),10),),button=(1024,660))
    for name,indices in POPUP_BUTTON_ANCHORS.items():
        refs[name]=popup_reference(refs[name],indices)
    return refs


def reference_pin():
    paths=[SOURCE/'route.json', SOURCE/'probe.json'] + list(sorted(SOURCE.glob('*.png')))
    paths += list(sorted(DETAIL.glob('*.png')))
    return sim.sha(json.dumps({p.name+str(p.parent.name):sim.sha(sim.stable_read(p))
                               for p in paths},sort_keys=True).encode())


def phase(data):
    values={}
    cols={'SEAI':'SEYR SSYE SEST SEWT SEWN','MOIN':'MCSA MPSA'}
    for key,a,b in sim.directory(data)[1]:
        if key in cols:
            row,=sim.active_records(data,sim.read_table(data,a,b),cols[key].split(),key)
            values.update(row)
    return values


def audit(data,label,year):
    code=phase(data)
    sim.need(code['SEYR']==year,f'{label} is year {code["SEYR"]}, expected {year}')
    game_stage=CHECKPOINTS[label]
    if label in DETAIL_PHASES:
        # Detailed phase is identified by a reviewed screen as well as the
        # native offseason codes. MCSA at UFA entry and after the depth-chart
        # visit is preserved in the receipt rather than silently relabeled.
        accepts=DETAIL_PHASES[label][1]
        sim.need((code['SEST'],code['SEWT'],code['SEWN'])==(0,175,22) and code['MCSA'] in accepts,
                 f'{label} does not have the expected offseason state: {code}')
        raw=tuple(code[k] for k in ('SEST','SEWT','SEWN','MCSA'))
        facts=finance.snapshot(data,game_stage,expected_phase=raw)
    else:
        facts=finance.snapshot(data,game_stage)
    return facts


class Wait(Exception):
    pass


def timeline(detailed,terminal,first_year_welcome=False):
    out={k:tuple(v) for k,v in route.YEAR_ORDER.items()}
    out['start']=('camp',)
    # Fresh franchises can go straight to Preseason Week 1; modified
    # schedules and some rollovers show Schedule Select or a TV notice first.
    out['preseason-confirm']=('schedule-select','tv-contract','preseason-hub')
    out['pro-bowl-sim-menu']=('post-no',)
    out['post-no']=('post-ready',)
    out['post-ready']=() if terminal else ('confirm-owner-entry',)
    out['confirm-start-season']=('camp',)
    out['owner-welcome']=('owner-relocation','owner-hub')
    if first_year_welcome:
        out['confirm-owner-entry']=('owner-welcome',)+out['confirm-owner-entry']
        out['owner-relocation']=('owner-welcome',)+out['owner-relocation']
    del out['next-camp']
    if detailed:
        out.update({
            'confirm-offseason':('schedule-before-rfa',),
            'schedule-before-rfa':('confirm-enter-rfa',),
            'confirm-enter-rfa':('rfa-player-hub',),
            'rfa-player-hub':('schedule-before-resign',),
            'schedule-before-resign':('confirm-enter-resign',),
            'confirm-enter-resign':('resign-player-hub',),
            'resign-player-hub':('schedule-before-ufa',),
            'schedule-before-ufa':('confirm-enter-ufa',),
            'confirm-enter-ufa':('ufa-player-hub',),
            'ufa-player-hub':('schedule-fa-open',),
            'schedule-fa-open':('confirm-depth-chart',),
            'confirm-depth-chart':('depth-chart',),
            'depth-chart':('schedule-fa-complete',),
            'schedule-fa-complete':('confirm-new-season-after-fa',),
            'confirm-new-season-after-fa':('camp',),
        })
    return out


AT = {'camp':'Camp','preseason-hub':'Pre','regular-hub':'Reg','post-ready':'Post',
      'rfa-player-hub':'RFA','resign-player-hub':'ReSign','ufa-player-hub':'BeforeFA',
      'schedule-fa-complete':'AfterFA'}


class Driver:
    def __init__(self,game,run,cfg,state,ocr):
        self.game,self.run,self.cfg,self.s,self.ocr=game,run,cfg,state,ocr
        self.refs=rules()
        self.w=probe.Window(game)
        self.output=sim.archive_directory(run,cfg)
        if not (cfg.get('checkpoint_only') or cfg.get('annual_report')):
            folder=self.output/'Finance'
            sim.need(folder.is_dir() and folder.resolve()==folder,'Finance folder was redirected')
        self.save_dir=game/'Saves'/'Saved'
        sim.need(self.save_dir.resolve()==self.save_dir,'Madden save folder is redirected')
        self.last=None
        self.owner=None

    def persist(self):
        # An armed operation is persisted before input. A crash after arming
        # cannot silently reissue the action. The .pending file stays inside
        # the project and is never used as a recovery receipt.
        path=self.run/'state.json'
        tmp=path.with_name('state.pending')
        sim.need(tmp.resolve()==tmp and not tmp.is_symlink(),'Unsafe run state path')
        with tmp.open('w',encoding='utf-8') as f:
            json.dump(self.s,f,sort_keys=True,indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp,path)

    def active(self):
        return self.s['year']-self.cfg['first_year']
    def detailed(self):
        return self.cfg['detail']=='all' or (self.cfg['detail']=='selected' and
            (self.active()+1 in finance.BOUNDARY_YEARS or self.s.get('flagged',False)))
    def checkpoint(self, screen):
        label=AT.get(screen)
        if self.cfg['detail']=='lean' and label not in ('Camp','Reg','Post'):
            return None
        return label
    def terminal(self):
        return self.s['year']==29 or (self.active()+1>=self.cfg['seasons'] and not self.cfg['finish_offseason'])
    def graph(self):
        welcome=self.s['year']==0 and not self.s.get('welcome_seen') and 'owner-welcome' in self.refs
        return timeline(self.detailed(),self.terminal(),welcome)

    def file_tab(self,frame):
        return any(self.refs[k].matches(frame) for k in ('file-tab','file-tab-gray','file-tab-dark') if k in self.refs)

    def known(self,frame,name):
        if name.startswith('file-ready:'):
            hub=name.split(':',1)[1]
            return self.file_tab(frame) and self.known(frame,hub)
        if name=='preseason-hub' and self.refs['tv-contract'].matches(frame):
            # A verified foreground dialog blocks the hub behind it, even
            # while its header and controls remain visible through the dimmer.
            return False
        if name=='regular-hub':
            ref=self.refs[name]
            if ref.matches(frame):
                return True
            # The old template includes a particular season year. Keep the
            # Play Week header and Simulate button checks, then read the stage
            # as text so changed year digits do not veto a genuine Week 1 hub.
            if not replace(ref,anchors=ref.anchors[:2]).matches(frame):
                return False
            if self.refs['regular-sim-menu'].matches(frame):
                return False
            heading=compact(' '.join(row['text'] for row in
                                    self.ocr.read(frame,(1440,411,1930,450))))
            return re.fullmatch(r'[0-9]{4}SEASONWEEK1',heading) is not None
        if name=='post-ready':
            # The year and score vary. Do not mistake the dimmed modal or
            # the unplayed Pro Bowl hub for the completed-game hub.
            ref=self.refs.get(name)
            if ref is None or self.refs['post-no'].matches(frame):
                return False
            if ref.matches(frame):
                return True
            core=replace(ref,anchors=ref.anchors[:3])
            return core.matches(frame) and self.ocr.has(frame,(1406,1069,1773,1097),
                                                         'ADVANCE TO OFF-SEASON')
        return self.refs[name].matches(frame)

    def frame(self,timeout=25):
        start=time.monotonic()
        while time.monotonic()-start < timeout:
            target=self.w.current()
            if target is not None:
                if self.owner is None:
                    if self.s.get('target'):
                        sim.need(route.absolute_target(target)==self.s['target'],
                                 'Resume requires the same Madden window, process and layout')
                    self.owner=target
                if self.owner==target:
                    try:
                        self.last=self.w.sample(target)
                        return self.last
                    except ValueError:
                        if self.w.current()==target:
                            raise
            time.sleep(.18)
        raise Wait('Madden did not regain focus')

    def staff_signature(self,frame):
        if not self.known(frame,'training-staff'):
            return None
        mask=route.Reference.white_mask(frame.crop((590,445,1458,482)))
        if mask.histogram()[255]<100:
            return None
        return sim.sha(mask.tobytes())

    def stable(self,names,timeout=25):
        start=time.monotonic()
        expiry=start+timeout
        match,n=None,0
        focus_lost=None
        while time.monotonic() < expiry or focus_lost is not None:
            try:
                frame=self.frame(.6)
            except Wait:
                if self.owner is not None and focus_lost is None:
                    focus_lost=time.monotonic()
                    if getattr(self,'last',None) is not None:
                        print('Madden lost focus. Waiting up to 30 seconds without input.',flush=True)
                if focus_lost is not None and time.monotonic()-focus_lost>=route.FOCUS_GRACE:
                    raise Wait('Madden was unfocused for 30 seconds')
                continue
            if focus_lost is not None:
                expiry+=time.monotonic()-focus_lost
                focus_lost=None
                match,n=None,0
            hits=[name for name in names if self.known(frame,name)]
            sim.need(len(hits)<=1,f'Ambiguous screen: {hits}')
            if hits:
                n=n+1 if hits[0]==match else 1
                match=hits[0]
                if n>=3:
                    return match,frame
            else:
                match,n=None,0
                pending=self.s.get('step')
                current=self.s['cursor']
                entering_owner = (pending=='waiting' and
                                  current in ('confirm-owner-entry','owner-relocation','owner-welcome'))
                # The plain hub can briefly verify before a queued coach
                # notice appears. Keep checking until the hub action is ready.
                settling_owner = (pending=='route' and current=='owner-hub' and
                                  names==('owner-hub',) and not self.s.get('armed'))
                if (entering_owner or settling_owner) and not self.known(frame,current):
                    # Only inspect centered, single-OK notices in Owner's Box.
                    # Don't retry the known prompt just clicked.
                    notice=route.owner_notice(frame,self.refs['owner-relocation'].image)
                    if notice:
                        xy,digest=notice
                        history=self.s.setdefault('owner_notices',[])
                        if digest not in history and route.owner_notice(
                                self.frame(30),self.refs['owner-relocation'].image)==notice:
                            sim.need(len(history)<24,'Too many consecutive Owner Mode notices')
                            history.append(digest)
                            self.click(xy,lambda f:route.owner_notice(f,self.refs['owner-relocation'].image)==notice,
                                       'Owner Mode OK')
                            self.s['armed']=None
                            self.persist()
                            expiry=time.monotonic()+timeout
                if pending=='waiting' and current=='training-staff':
                    history=self.s.get('staff_signatures',[])
                    signature=self.staff_signature(frame)
                    if history and signature and signature not in history:
                        if self.staff_signature(self.frame(30))==signature:
                            sim.need(len(history)<8,'Too many consecutive staffing warnings')
                            history.append(signature)
                            try:
                                self.click(self.refs[current].button,
                                           lambda f:self.staff_signature(f)==signature,'CPU Sign')
                            except Wait:
                                history.remove(signature)
                                raise
                            self.s['armed']=None
                            self.persist()
                            expiry=time.monotonic()+timeout
            time.sleep(POLL)
        raise Wait(f'Could not verify {", ".join(names)}; no new input was sent')

    def click(self,xy,predicate,label):
        # A hub can flicker or temporarily disable its controls between
        # recognition and the press. A possible dispatched press is never
        # retried: only a failed precheck or an explicit BeforePress qualifies.
        for attempt in range(3):
            fresh=self.frame(30)
            if predicate(fresh):
                level=self.w.integrity(self.owner[1])
                sim.need(level==self.w.integrity(os.getpid()) and level<0x3000,
                         'Run Madden and the script without administrator rights')
                try:
                    target=self.w.click_target(self.owner,xy)
                except ValueError:
                    target=None
                if target is not None:
                    self.s['target']=route.absolute_target(self.owner)
                    self.s['armed']=label
                    self.persist()
                    try:
                        if label=='post-ready':
                            send_footer_click(self.w,self.owner,target,xy,predicate)
                        else:
                            self.w.send(self.owner,target,xy)
                    except probe.BeforePress:
                        self.s['armed']=None
                        self.persist()
                    else:
                        return
            if attempt<2:
                time.sleep(.20)
        if label in ('write scratch save','request current save overwrite'):
            raise Wait('Save As filename could not be verified; no Save click was sent')
        if label=='confirm current save overwrite':
            raise Wait('Overwrite prompt did not verify the exact current save; Yes was not clicked')
        raise Wait(f'Screen did not settle before {label} after three checks; no click was sent')

    def menu_item(self,frame):
        if not self.file_tab(frame):
            return None
        return self.ocr.save_item(frame)

    def wait_file_destination(self, allow_menu=True):
        # File may open the full form immediately or show a Save menu first.
        candidate=None
        streak=0
        for _ in range(25):
            frame=self.frame(30)
            hit=('form',None) if self.known(frame,'file-screen') else None
            if hit is None and allow_menu:
                xy=self.menu_item(frame)
                if xy is not None:
                    hit=('menu',xy)
            streak=streak+1 if hit is not None and hit==candidate else int(hit is not None)
            candidate=hit
            if streak>=3:
                return hit,frame
            time.sleep(POLL)
        raise Wait('Could not verify the File Management screen or its Save menu')

    def open_save_form(self):
        if self.s['step']=='save-entry':
            if self.s.get('armed')!='open File':
                ready='file-ready:'+self.s['cursor']
                if self.known(self.frame(30),'file-screen'):
                    # A form left open after a failed startup can be inspected
                    # too. Startup still verifies the file and the camp hub
                    # before any season action; existing runs verify the slot.
                    self.s.update(step='save-form',armed=None)
                    self.persist()
                    return self.stable(('file-screen',))[1]
                # A gray toolbar can persist on an otherwise stable hub.
                # Verify the actual control geometry and the checkpoint
                # header, not the toolbar color alone.
                self.stable((ready,),timeout=30)
                self.click(FILE_BUTTON,lambda f:self.known(f,ready),'open File')
            (kind,xy),frame=self.wait_file_destination()
            self.s['step']='save-form' if kind=='form' else 'save-menu'
            self.s['armed']=None
            self.persist()
        if self.s['step']=='save-menu':
            if self.s.get('armed')!='select Save':
                (kind,xy),frame=self.wait_file_destination()
                if kind=='menu':
                    self.click(xy,lambda f:self.menu_item(f)==xy,'select Save')
            _,frame=self.wait_file_destination(allow_menu=False)
            self.s['step']='save-form'
            self.s['armed']=None
            self.persist()
            return frame
        return self.stable(('file-screen',))[1]

    def filename(self):
        # A fresh native slot for each checkpoint means overwrite confirmations
        # are never approved. The authoritative copy is the archived .fra.
        ident=hashlib.sha256(f'{self.run.name}/{self.s["year"]}/{self.s["save"]}'.encode()).digest()
        return 'FS'+''.join('ABCDEFGHJKLMNPRTUVWXY'[x%20] for x in ident[:7])

    def verify_filename(self,frame,name,timeout=2.5):
        # The blinking text cursor can touch the final letter. A fresh frame
        # without the cursor can recover an exact read without sending input.
        end=time.monotonic()+timeout
        while self.known(frame,'file-screen'):
            if self.ocr.exact_name(frame,name):
                return True
            if time.monotonic()>=end:
                return False
            time.sleep(.10)
            frame=self.frame(30)
        return False

    def type_name(self,name):
        sim.need(re.fullmatch(r'FS[A-Z]{7}',name) is not None,'Invalid scratch filename')
        frame=self.frame(30)
        sim.need(self.known(frame,'file-screen'),'Save filename field not verified')
        level=self.w.integrity(self.owner[1])
        sim.need(level==self.w.integrity(os.getpid()) and level<0x3000,
                 'Run Madden and the script without administrator rights')
        self.s['armed']='enter filename'
        self.persist()
        if not filename_selected(frame):
            target=self.w.click_target(self.owner,(900,232))
            self.w.send(self.owner,target,(900,232))
            time.sleep(.25)
            frame=self.frame(1)
        sim.need(self.known(frame,'file-screen') and filename_selected(frame),
                 'The Save As text did not become selected; no keyboard input sent')
        type_filename(self.w,self.owner,name)
        self.s['armed']=None
        self.persist()

    def archive(self,source,label,data=None):
        data=sim.stable_read(source) if data is None else data
        facts=audit(data,label,self.s['year'])
        expected=self.cfg['options']
        sim.need(facts['options_raw']==expected,'Franchise settings differ from the seed')
        if label not in ('Camp',) and any(
                flag['rule']!='shared_revenue_differs_from_cap_floor' or flag.get('matches_storage_wrap')
                for flag in facts['review_flags']):
            self.s['flagged']=True
        filename=f'{label}{self.cfg["display_base"]+self.s["year"]}'
        dest=self.output/(filename+'.fra')
        doc=self.output/'Finance'/(filename+'.json')
        facts['checkpoint']=label
        facts['visible_screen']=self.s['cursor']
        copies=[(dest,data)]
        if not (self.cfg.get('checkpoint_only') or self.cfg.get('annual_report')):
            copies.append((doc,(json.dumps(facts,sort_keys=True,indent=2)+'\n').encode()))
        else:
            self.s.setdefault('checkpoint_hashes',{})[filename]=facts['sha256']
        for p,dataout in copies:
            if p.exists():
                sim.need(sim.stable_read(p)==dataout,f'Conflicting checkpoint {p.name}')
            else:
                sim.publish(p,dataout)
        print(f'Archived {dest.name} ({len(facts["review_flags"])} review flags).',flush=True)
        return facts['sha256']

    def archive_pending(self,pending):
        # Disk work only. The worker must never use Madden or change the live
        # journal; the main thread commits its result before another overwrite.
        worker=copy(self)
        worker.s={'year':pending['year'],'cursor':pending['screen']}
        slot=worker.save_dir/(worker.cfg['slot']+'.fra')
        deadline=time.monotonic()+40
        while time.monotonic()<deadline:
            try:
                fingerprint,data=slot_fingerprint(slot)
            except OSError as exc:
                if getattr(exc,'winerror',None) not in (2,32,33):
                    raise
            else:
                previous=pending['prior']
                if fingerprint[2]!=previous[2] and fingerprint[:2]!=previous[:2]:
                    digest=worker.archive(slot,pending['label'],data=data)
                    return digest,worker.s.get('flagged',False),worker.s.get('checkpoint_hashes',{})
            time.sleep(.12)
        raise Wait('The preceding save was not written; no further overwrite is allowed')

    def start_archive_worker(self):
        pending=self.s.get('pending_archive')
        if pending and getattr(self,'archive_future',None) is None:
            if getattr(self,'archive_executor',None) is None:
                self.archive_executor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='checkpoint-copy')
            self.archive_future=self.archive_executor.submit(self.archive_pending,pending.copy())

    def drain_archive(self,wait=False):
        if not self.s.get('pending_archive'):
            return
        self.start_archive_worker()
        job=self.archive_future
        if not wait and not job.done():
            return
        if not job.done():
            print('Waiting for the previous checkpoint copy before proceeding.',flush=True)
        digest,flagged,hashes=job.result()
        prior_year=self.s['pending_archive']['year']
        self.s.update(working_sha=digest,save_sha=digest)
        if hashes:
            self.s.setdefault('checkpoint_hashes',{}).update(hashes)
        if flagged and prior_year==self.s['year']:
            self.s['flagged']=True
        del self.s['pending_archive']
        self.archive_future=None
        self.persist()

    def save_overwrite(self):
        label=self.s['save']
        name=self.cfg['slot']
        slot=self.save_dir/(name+'.fra')
        if self.s['step'] in ('save-entry','save-menu'):
            self.open_save_form()
        if self.s['step']=='save-form' and self.s.get('armed')!='request current save overwrite':
            self.drain_archive(wait=True)
            _,frame=self.stable(('file-screen',))
            prior,_=slot_fingerprint(slot)
            sim.need(prior[2]==self.s['working_sha'],
                     'The current save changed outside this run; no overwrite was sent')
            def requested(f):
                return (self.known(f,'file-screen') and
                    normalize_name(self.ocr.current_name(f))==normalize_name(name) and
                    self.ocr.exact_name(f,normalize_name(name)))
            self.s['overwrite_prior']=prior
            self.click(SAVE_BUTTON,requested,'request current save overwrite')
        if self.s['step']=='save-form':
            # A pending Save click is only a request; only the matching
            # explicit modal permits the subsequent overwrite confirmation.
            self.stable(('overwrite-confirm',))
            self.s.update(step='save-confirm-overwrite',armed=None)
            self.persist()
        if self.s['step']=='save-confirm-overwrite':
            if self.s.get('armed')!='confirm current save overwrite':
                self.stable(('overwrite-confirm',))
                def authorized(f):
                    return (self.known(f,'overwrite-confirm')
                        and self.ocr.overwrite_name(f,name)
                        and slot_fingerprint(slot)[0]==self.s['overwrite_prior'])
                self.click(OVERWRITE_YES,authorized,'confirm current save overwrite')
            self.s['step']='save-written'
            self.persist()
        if self.s['step']=='save-written':
            self.stable(('file-done',self.s['cursor']),timeout=30)
            self.s['pending_archive']={'year':self.s['year'],'screen':self.s['cursor'],
                                       'label':label,'prior':self.s['overwrite_prior']}
            self.s.update(step='save-done',armed=None,seed_archived=True)
            self.persist()
            self.start_archive_worker()


    def save(self):
        if self.cfg.get('save_mode')=='overwrite-current' and self.s['step']!='save-done':
            return self.save_overwrite()
        label=self.s['save']
        name=self.filename()
        slot=self.save_dir/(name+'.fra')
        sim.need(slot.resolve()==slot,'Automated save slot was redirected')
        if self.s['step'] in ('save-entry','save-menu'):
            sim.need(not slot.exists(),'Scratch save slot already exists')
            self.open_save_form()
        if self.s['step']=='save-form':
            if self.s.get('armed')=='write scratch save':
                # Wait for publication; no overwrite dialog is ever clicked.
                self.s['step']='save-written'
                self.persist()
            else:
                _,frame=self.stable(('file-screen',))
                if label=='Camp' and self.active()==0:
                    seed=resolve_seed(self.save_dir,self.ocr.current_name(frame),self.cfg['slot'])
                    sim.need(sim.sha(sim.stable_read(seed))==self.cfg['seed_sha256'],
                             'The opening save changed after auto-detection')
                    if not self.s.get('armed'):
                        # Training Camp seed was already saved by the user.
                        # Archive it directly instead of asking Madden to write it again.
                        digest=self.archive(seed,label)
                        sim.need(digest==self.cfg['seed_sha256'],'The opening save changed during archival')
                        self.s.update(step='save-done',armed=None,save_sha=digest,seed_archived=True)
                        self.persist()
                        return
                sim.need(not slot.exists(),'Scratch save slot already exists')
                if not self.verify_filename(frame,name,timeout=.85):
                    sim.need(self.s.get('armed') in (None,'enter filename'),'Save state changed; no typing sent')
                    self.type_name(name)
                verify=lambda f:not slot.exists() and self.verify_filename(f,name) and not slot.exists()
                self.click(SAVE_BUTTON,verify,'write scratch save')
                self.s['step']='save-written'
                self.persist()
        if self.s['step']=='save-written':
            expiry=time.monotonic()+20
            while True:
                if slot.is_file():
                    try:
                        digest=self.archive(slot,label)
                        break
                    except OSError as exc:
                        if getattr(exc,'winerror',None) not in (32,33):
                            raise
                if time.monotonic()>=expiry:
                    raise Wait('No verified scratch file was written; the script will not retry the save click')
                time.sleep(.3)
            self.s.update(step='save-done',armed=None,save_sha=digest)
            self.persist()
        if self.s['step']=='save-done':
            if self.s.get('armed')=='close File Management':
                self.stable((self.s['cursor'],))
            else:
                # Some game versions return to the hub automatically. If it
                # stayed in File Management, click Done only on its known form.
                frame=self.frame(30)
                if self.known(frame,'file-done'):
                    self.click(DONE_BUTTON,lambda f:self.known(f,'file-done'),'close File Management')
                self.stable((self.s['cursor'],))
            # Remove only the previous script-created scratch (never the file
            # still selected in-game). Keep the canonical archive and its receipt.
            previous=self.s.get('scratch')
            if previous:
                old=self.save_dir/previous['name']
                sim.need(re.fullmatch(r'FS[A-Z]{7}\.fra',old.name) and old.resolve()==old,
                         'Invalid previous scratch filename')
                try:
                    if old.is_file() and sim.sha(sim.stable_read(old))==previous['sha256']:
                        old.unlink()
                except OSError as exc:
                    print(f'Nonblocking: scratch cleanup deferred ({exc}).',flush=True)
            scratch=None if self.s.pop('seed_archived',False) else {
                'name':slot.name,'sha256':self.s['save_sha']}
            self.s.update(step='route',armed=None,saved=self.s['cursor'],save=None,scratch=scratch)
            self.persist()

    def loop(self):
        while True:
            self.drain_archive()
            if self.s['step'].startswith('save-'):
                self.save()
                continue
            current=self.s['cursor']
            if current=='start':
                self.stable(('camp',))
                self.s.update(cursor='camp',target=route.absolute_target(self.owner))
                self.persist()
                continue
            if self.s['step']=='waiting':
                expected=tuple(self.s['expected'])
                if current=='preseason-confirm' and expected==('schedule-select',):
                    # A paused run from the old route can accept the newly
                    # verified successor without replaying the Yes click.
                    expected=self.graph()[current]
                # Read-only handling during an uncertain click: only a positively
                # observed expected successor can clear the armed receipt.
                if current in ('confirm-owner-entry','owner-relocation') and 'owner-welcome' in self.graph()[current]:
                    expected=self.graph()[current]
                if (current=='post-ready' and getattr(self,'resuming',False)
                        and self.s.get('saved')=='post-ready'
                        and self.s.get('footer_resume_year')!=self.s['year']):
                    self.resuming=False
                    match,frame=self.stable(('confirm-owner-entry','post-ready'),timeout=20)
                    if match=='post-ready':
                        # A confirmed still-open hub is safe to try once on
                        # explicit Resume. Never click again when the dialog
                        # is already open or when the checkpoint is not proven.
                        self.drain_archive(wait=True)
                        label=f'Post{self.cfg["display_base"]+self.s["year"]}'
                        saved_path=self.output/(label+'.fra')
                        expected_hash=self.s.get('checkpoint_hashes',{}).get(label)
                        sim.need(expected_hash and sim.sha(sim.stable_read(saved_path))==expected_hash,
                                 'Postseason checkpoint not verified; no recovery click was sent')
                        self.s['footer_resume_year']=self.s['year']
                        self.click((1788,1084),lambda f:self.known(f,'post-ready'),'post-ready')
                        match,frame=self.stable(expected,WAITS.get(current,32))
                else:
                    match,frame=self.stable(expected,WAITS.get(current,32))
                if match=='owner-welcome':
                    self.s['welcome_seen']=True
                if match=='camp' and current in ('confirm-start-season','confirm-new-season-after-fa'):
                    self.s.update(year=self.s['year']+1,flagged=False,owner_notices=[],staff_signatures=[])
                self.s.update(cursor=match,step='route',armed=None,saved=None)
                self.persist()
                continue
            stage=self.checkpoint(current)
            if stage and self.s.get('saved')!=current:
                self.s.update(step='save-entry',save=stage)
                self.persist()
                continue
            if current=='camp' and self.active()>=self.cfg['seasons']:
                break
            if current=='post-ready' and self.terminal():
                break
            wanted=self.graph()[current]
            sim.need(bool(wanted),f'No transition was authorized after {current}')
            ready=self.stable((current,))
            staff_signature=None
            if current=='training-staff':
                staff_signature=self.staff_signature(ready[1])
                history=self.s.setdefault('staff_signatures',[])
                sim.need(staff_signature and staff_signature not in history and len(history)<8,
                         'Staffing warning must identify a new role before CPU Sign')
                history.append(staff_signature)
            if current=='post-ready':
                xy=(1788,1084)
            else:
                xy=self.refs[current].button
            self.s.update(expected=list(wanted),step='waiting')
            # Persist the waiting step in the same write as the arm, after
            # validation. If pre-press explicitly fails the caller may retry.
            try:
                self.click(xy,lambda f:(self.staff_signature(f)==staff_signature
                                       if staff_signature else self.known(f,current)),current)
            except Wait:
                if not self.s.get('armed'):
                    if staff_signature:
                        self.s['staff_signatures'].remove(staff_signature)
                    self.s.update(step='route')
                    self.persist()
                raise
            except (OSError,ValueError):
                if not self.s.get('armed'):
                    self.s.update(step='route')
                    self.persist()
                raise
        self.drain_archive(wait=True)
        self.s.update(step='complete',armed=None)
        self.persist()
        previous=self.s.get('scratch')
        if previous:
            final=self.save_dir/previous['name']
            if re.fullmatch(r'FS[A-Z]{7}\.fra',final.name) and final.resolve()==final:
                try:
                    if final.is_file() and sim.sha(sim.stable_read(final))==previous['sha256']:
                        final.unlink()
                except OSError as exc:
                    print(f'Nonblocking: final scratch cleanup deferred ({exc}).',flush=True)
        print(f'Complete. Checkpoints: {self.output}',flush=True)

    def pause(self,error):
        serial=uuid.uuid4().hex[:8]
        frame_info={}
        if self.last is not None:
            target=self.run/'Last Pause.png'
            sim.need(target.resolve()==target,'Pause screenshot path was redirected')
            temporary=self.run/(f'.pause-{serial}.tmp')
            data=png(self.last)
            try:
                sim.publish(temporary,data)
                os.replace(temporary,target)
            finally:
                temporary.unlink(missing_ok=True)
            frame_info={'screenshot':target.name,'screenshot_sha256':sim.sha(data)}
        sim.record(self.run/(f'pause-{serial}.json'),
                   {'reason':str(error),'state':self.s,**frame_info})
        print(f'Paused: {error}',flush=True)


def resolve_seed(save_dir, shown_name, requested=None):
    sim.need(bool(re.fullmatch(r'[A-Za-z0-9 _-]{1,30}',shown_name)) and bool(compact(shown_name)),
             'Could not read the Current File name. Save at Training Camp and try again.')
    sim.need(save_dir.is_dir() and save_dir.resolve()==save_dir,'Game save folder is redirected')
    observed=compact(shown_name)
    possible={observed}
    # Madden's default franchiseNN can appear as franchiseOO to Windows OCR.
    # Treat O/0 as interchangeable only in that native two-digit suffix, and
    # refuse to guess if multiple real files match.
    default=re.fullmatch(r'FRANCHISE([0-9O]{2})',observed)
    if default:
        possible.add('FRANCHISE'+default[1].replace('O','0'))
        possible.add('FRANCHISE'+default[1].replace('0','O'))
    matches=[p for p in save_dir.glob('*.fra')
             if re.fullmatch(r'[A-Za-z0-9 _-]{1,30}',p.stem) and compact(p.stem) in possible]
    sim.need(len(matches)==1,'Current File does not match exactly one saved franchise. Save at Training Camp and try again.')
    slot=matches[0]
    sim.need(slot.resolve()==slot and slot.is_file(),'Invalid or redirected franchise file')
    sim.need(requested is None or requested.casefold()==slot.stem.casefold(),
             'The open franchise does not match the optional --slot override')
    return slot


class SeedDiscovery(Driver):
    """Use verified menu navigation only; no game saves or sim during discovery."""
    def __init__(self,game,ocr,refs):
        self.refs=refs
        self.ocr=ocr
        self.owner=None
        self.last=None
        self.w=probe.Window(game)
        self.s={'cursor':'camp','step':'save-entry','armed':None}
    def persist(self):
        pass


def verify_current_seed(save_dir,requested,ocr,frame,fresh):
    # An unreadable frame can settle without changing the selected file.
    # Require two reads of the same unique disk file, never guess by mtime.
    confirmed=None
    problem=None
    for attempt in range(5):
        if attempt:
            frame=fresh()
        try:
            seen=resolve_seed(save_dir,ocr.current_name(frame),requested)
        except ValueError as exc:
            problem=exc
            continue
        if confirmed is not None:
            sim.need(seen==confirmed,'Current File changed during detection')
            return seen
        confirmed=seen
    raise Wait('Could not verify Current File twice; no Save click was sent. '
               + (str(problem) if problem else 'Try again with the saved franchise open.'))


def initial(game,run,args,ocr):
    refs=rules()
    pins=sim.build_pins(game)
    ref_pin=reference_pin()
    print('Focus Madden within 25 seconds, with the saved franchise open at Training Camp.',flush=True)
    discovery=SeedDiscovery(game,ocr,refs)
    form=discovery.open_save_form()
    sim.need(not ocr.unsaved(form),'This franchise is unsaved. Save it at Training Camp, then try again.')
    save_dir=game/'Saves'/'Saved'
    slot=verify_current_seed(save_dir,args.slot,ocr,form,
                             lambda:discovery.stable(('file-screen',))[1])
    data=sim.stable_read(slot)
    first_year=phase(data)['SEYR']
    facts=audit(data,'Camp',first_year)
    seasons=args.seasons if args.seasons is not None else 30-first_year
    sim.need(1<=seasons<=30-first_year,'Requested seasons exceed Madden\'s 30-year limit')
    sim.need('overwrite-confirm' in refs,'The reviewed overwrite dialog is missing')
    cfg={'game':str(game),'slot':slot.stem,'seed_sha256':sim.sha(data),'pins':pins,
         'save_mode':'overwrite-current','checkpoint_only':True,'overwrite_pin':sim.sha(sim.stable_read(OVERWRITE)),
         'display_base':args.base_year,'first_year':first_year,'options':facts['options_raw'],
         'reference_pin':ref_pin,'detail':args.detail,'seasons':seasons,
         'finish_offseason':not args.stop_before_final_offseason,'franchise_sim_storage':True}
    run.mkdir()
    output=sim.archive_directory(run,cfg,create=True)
    sim.record(run/'run.json',cfg)
    return cfg,{'cursor':'camp','step':'save-done','save':'Camp','year':first_year,
                'armed':None,'working_sha':sim.sha(data),'seed_archived':True,
                'target': route.absolute_target(discovery.owner)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,default=PROJECT/'MaddenNext27')
    p.add_argument('--slot',help='Optional: require this exact seed name after auto-detection')
    p.add_argument('--seasons',type=int,help='By default, run the remaining career seasons')
    p.add_argument('--base-year',type=int,default=2026)
    p.add_argument('--detail',choices=['all','selected','off','lean'],default='selected',
                   help='lean: save Camp, Reg and Post only; simulate the offseason normally')
    p.add_argument('--stop-before-final-offseason',action='store_true')
    p.add_argument('--run',type=Path)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--check-refs',action='store_true')
    p.add_argument('--summarize',action='store_true',help='Generate Finance.csv from a saved run; no game input')
    args=p.parse_args()
    d=None
    status=0
    try:
        if args.check_refs:
            refs=rules()
            for k,ref in refs.items():
                sim.need(ref.matches(ref.image),f'Invalid screen reference: {k}')
            print(f'{len(refs)} reviewed screen references loaded.')
            return
        game=args.game.resolve()
        sim.need(game.is_relative_to(PROJECT) and game.is_dir() and not HERE.is_relative_to(game),
                 'Use the Madden test install inside the project.')
        root=REFS/'Runs'
        sim.need(root.resolve()==root,'Runs directory is redirected')
        root.mkdir(exist_ok=True)
        if args.summarize:
            archive_root=game/'Saves'/'FranchiseSim'
            sim.need(archive_root.is_dir() and archive_root.resolve()==archive_root,'No FranchiseSim output folder found')
            choices=[p for p in sorted(archive_root.glob('Run-*'),reverse=True)
                     if p.resolve()==p and p.is_dir() and any(p.glob('*.fra'))]
            folder=(args.run.resolve() if args.run else (choices[0] if choices else None))
            sim.need(folder is not None and folder.parent==archive_root,'Select a saved FranchiseSim run')
            run_config=root/folder.name/'run.json'
            base=sim.jsonread(run_config)['display_base'] if run_config.is_file() else args.base_year
            report,seasons,count=annual_finance.write_report(folder,base,audit)
            print(f'Wrote {report} ({seasons} seasons, {count} checkpoints).')
            return
        if args.resume and args.run is None:
            candidates=[]
            for folder in sorted(root.glob('Run-*'),reverse=True):
                if folder.resolve()==folder and (folder/'state.json').is_file():
                    if sim.jsonread(folder/'state.json')['step']!='complete':
                        candidates.append(folder)
            sim.need(bool(candidates),'There is no unfinished run to resume')
            args.run=candidates[0]
        run=(args.run or root/(time.strftime('Run-%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])).resolve()
        sim.need(run.parent==root,'Use a run directly under the simulator Runs directory')
        if args.resume:
            cfg=sim.jsonread(run/'run.json')
            state=sim.jsonread(run/'state.json')
            sim.need(state['step']!='complete','This run is already complete')
            sim.need(cfg['game']==str(game),'Resume must use the original install')
            seed=game/'Saves'/'Saved'/(cfg['slot']+'.fra')
            if cfg.get('save_mode')=='overwrite-current':
                sim.need(sim.sha(sim.stable_read(OVERWRITE))==cfg['overwrite_pin'],
                         'Overwrite screen reference changed')
                pending=(bool(state.get('pending_archive')) or state['step']=='save-written' or
                         (state['step']=='save-confirm-overwrite' and
                          state.get('armed')=='confirm current save overwrite'))
                if not pending:
                    sim.need(slot_fingerprint(seed)[0][2]==state['working_sha'],
                             'Current save changed outside this run')
            else:
                sim.need(sim.sha(sim.stable_read(seed))==cfg['seed_sha256'],'Original seed changed')
            sim.need(sim.build_pins(game)==cfg['pins'],'Game build changed')
            sim.need(reference_pin()==cfg['reference_pin'],'Screen references changed since this run began')
        # Windows drops this lock when the launcher closes or the process dies.
        # This prohibits a separate Resume command from racing the existing run.
        import msvcrt
        with (root/'controller.lock').open('a+b') as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as exc:
                raise ValueError('Another full simulator process is already active') from exc
            with OCR() as ocr:
                if not args.resume:
                    cfg,state=initial(game,run,args,ocr)
                d=Driver(game,run,cfg,state,ocr)
                d.resuming=args.resume
                if not args.resume:
                    sim.publish(run/'Resume This Run.cmd',(
                        '@echo off\r\n"' + sys.executable + '" -B "' + str(HERE/'full_simulator.py')
                        + '" --game "' + str(game) + '" --run "%~dp0." --resume\r\npause\r\n'
                    ).encode('ascii'))
                d.persist()
                if state['step']=='report':
                    # Older runs that reached the former report stage have
                    # already finished saving. No implicit reporting on resume.
                    d.s.update(step='complete',armed=None)
                    d.persist()
                    print(f'Complete. Checkpoints: {d.output}',flush=True)
                else:
                    print(f'Detected Training Camp save: {cfg["slot"]}.' if not args.resume
                          else 'Focus the same Madden window without changing screens.',flush=True)
                    d.loop()
    except (OSError,ValueError,Wait,KeyError,TimeoutError) as exc:
        status=2
        if d:
            d.pause(exc)
        else:
            print(f'Paused: {exc}',flush=True)
    return status


if __name__=='__main__':
    sys.exit(main())
