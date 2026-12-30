"""Run the standalone Madden franchise finance audit in the verified 16:9 layout."""
import argparse
from collections import Counter, OrderedDict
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

import progression_wire as wire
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
# Reuse a stable observation only within the current live route handoff.
# These states still need the full wait (and popup handling) before input.
ROUTE_HANDOFF_MAX_AGE = .5
OCR_CACHE_LIMIT = 24
PAUSE_IMAGE_LIMIT = 8
SEASON_HUBS = ('preseason-hub','regular-hub')
PLAYOFF_HUBS = {'wild-card':'playoff-sim-menu','super-bowl':'super-bowl-sim-menu',
                'pro-bowl':'pro-bowl-sim-menu'}
SIMULATE_HUBS = {'preseason-hub':'simulate-menu','regular-hub':'regular-sim-menu',
                 **PLAYOFF_HUBS}
SEASON_ACTIONS = {*SEASON_HUBS, 'simulate-menu','regular-sim-menu',
                  'simulate-entire-preseason','simulate-entire-regular',
                  'trade-deadline','advance-to-regular'}
RECHECK_ROUTE = {*SEASON_ACTIONS, 'owner-hub', 'training-staff', 'post-ready'}
ROSTER_WARNING = (587,360,1458,791)
ROSTER_CPU_SIGN = (1024,733)
SIMULATE_TAB = (587,151,714,181)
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
    'BeforeMarket': 'before_market',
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
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8',
            creationflags=subprocess.CREATE_NO_WINDOW)
        self.results=queue.Queue()
        self.crop_cache=OrderedDict()
        self.metrics=Counter()
        self.filename_ocr={}
        def listen():
            try:
                for line in self.p.stdout:
                    self.results.put(line)
            except (UnicodeError, OSError) as exc:
                self.results.put(exc)
            finally:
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
    def read(self,frame,box,scale=2,flip=False,mask=False):
        crop=frame.crop(box)
        im=(route.Reference.white_mask(crop) if mask else crop).convert('L')
        # Still capture and validate each frame. Identical input to the OCR
        # engine need not cross the PowerShell pipe again. Different pixels
        # (including a cursor or changed name) always get a fresh read.
        key=(im.size,scale,flip,hashlib.sha256(im.tobytes()).digest())
        if key in self.crop_cache:
            self.metrics['ocr_cache_hits']+=1
            self.crop_cache.move_to_end(key)
            return self.crop_cache[key]
        if flip:
            im = ImageOps.invert(im)
        im = ImageOps.autocontrast(im)
        im = im.resize((im.width*scale,im.height*scale),Image.Resampling.BICUBIC).convert('RGB')
        started=time.monotonic()
        self.metrics['ocr_requests']+=1
        self.p.stdin.write(base64.b64encode(png(im)).decode('ascii')+'\n')
        self.p.stdin.flush()
        try:
            response=self.results.get(timeout=12)
        except queue.Empty as exc:
            raise Wait('Windows OCR did not respond in 12 seconds') from exc
        self.metrics['ocr_worker_s']+=time.monotonic()-started
        if isinstance(response, Exception):
            raise Wait(f'Windows OCR response could not be read: {response}') from response
        sim.need(bool(response),'Windows OCR did not return a result')
        rows = json.loads(response)
        sim.need(isinstance(rows,list),f'Windows OCR failed: {rows}')
        if any(row['text'].strip() for row in rows):
            self.crop_cache[key]=rows
            if len(self.crop_cache)>OCR_CACHE_LIMIT:
                self.crop_cache.popitem(last=False)
        return rows
    def has(self,frame,box,phrase):
        return compact(phrase) in compact(' '.join(r['text'] for r in self.read(frame,box)))
    def exact_name(self,frame,name):
        # Read only the tightly cropped filename. Whitespace inserted by OCR
        # between letters is harmless; punctuation and substituted letters
        # still fail. Never accept a fuzzy match.
        for box,scale,masked in (((812,218,1080,245),2,False),
                                 ((812,218,1080,245),3,True),
                                 ((812,218,1080,245),3,False),
                                 (FIELD,2,False),
                                 ((800,205,1410,253),3,False), ((800,205,1410,253),4,False), (FIELD,4,False), (FIELD,5,False), ((800,205,1410,253),5,False), ((800,205,1410,253),6,False)):
            try:
                text=''.join(c for row in self.read(frame,box,scale,mask=masked)
                             for c in row['text'] if not c.isspace()).upper()
            except json.JSONDecodeError:
                continue
            getattr(self,'filename_ocr',{})[f'filename-{scale}-{int(masked)}']=text[:80]
            if text==name:
                return True
        return False
    def overwrite_name(self,frame,name):
        expected=normalize_name(name)
        rows=self.read(frame,(690,490,1355,530),2)
        rendered=normalize_name(' '.join(r['text'] for r in rows))
        return rendered in (expected,expected+'?')

    def current_names(self,frame):
        # Only the Current File line, never the selected list entry.
        # A mistyped but readable first result must not suppress the mask.
        seen=set()
        # Different output resolutions change the name's glyph extents.
        # Every alternative remains strictly on the Current File value row,
        # never the editable Save As field or selected list entry.
        for box,masked,scale in (((809,272,1397,305),False,2),
                                 ((809,272,1397,305),True,3),
                                 ((809,272,1397,305),False,3),
                                 ((810,268,1200,312),False,2),
                                 ((810,268,1200,312),False,3),
                                 ((809,268,1397,315),False,3)):
            name=' '.join(r['text'] for r in self.read(frame,box,scale,mask=masked)).strip()
            getattr(self,'filename_ocr',{})[f'current-{scale}-{int(masked)}']=name[:80]
            if (re.fullmatch(r'[A-Za-z0-9 _-]{1,30}',name)
                    and compact(name) and compact(name) not in seen):
                seen.add(compact(name))
                yield name

    def current_name(self,frame):
        return next(self.current_names(frame),'')

    def unsaved(self,frame):
        # Native 800x600 may blur the small row labels. Use independent
        # narrower crops at the default OCR scale if the broad read misses.
        return (any('UNSAVED' in compact(r['text'])
                    for r in self.read(frame,(935,479,1500,950),1)) or
                any('UNSAVED' in compact(r['text'])
                    for r in self.read(frame,(935,479,1500,530),3)))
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
    return send_pointer_click(window,target,checked,button,predicate)


def send_pointer_click(window,target,checked,button,predicate):
    """Use real pointer input for controls that can ignore posted presses."""
    if window.click_target(target,button)!=checked:
        raise probe.BeforePress('Madden control moved before the click')
    _,x,y=checked
    left,top,_,_=target[2]
    move=window.u.SetCursorPos
    move.argtypes=(C.c_int,C.c_int)
    move.restype=W.BOOL
    if not move(left+x,top+y):
        raise probe.BeforePress('Could not position the pointer over the Madden control')
    time.sleep(.18)
    if window.current()!=target or not predicate(window.sample(target)):
        raise probe.BeforePress('The Madden screen changed while hovering')
    pos=W.POINT()
    if (not window.u.GetCursorPos(C.byref(pos)) or (pos.x,pos.y)!=(left+x,top+y)
            or window.click_target(target,button)!=checked):
        raise probe.BeforePress('The verified Madden control is no longer under the pointer')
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
        raise OSError('Windows did not confirm the click')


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
    # The club watermark behind the TV icon varies by team and theme.
    # Compare white title/icon and invariant message glyphs, plus the
    # existing exact Continue label. Do not relax unrelated modal checks.
    tv=refs['tv-contract']
    tv.body=replace(tv.body,glyphs=True,anchors=(
        ((873,371,1181,412),30),((982,451,1067,513),30),
        ((770,576,1282,610),45)))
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


def _progression_hash(raw):
    h=1469598103934665603
    for byte in raw:
        h=((h^byte)*1099511628211)&0xffffffffffffffff
    return h

def _progression_save_hash(raw):
    expected=(_progression_hash(raw)^len(raw))
    expected=(expected+0x9e3779b97f4a7c15)&0xffffffffffffffff
    expected=((expected^(expected>>30))*0xbf58476d1ce4e5b9)&0xffffffffffffffff
    expected=((expected^(expected>>27))*0x94d049bb133111eb)&0xffffffffffffffff
    return expected^(expected>>31)

def _valid_progression_ledger(ledger, expected, version=None):
    return wire.valid(ledger,expected,version,hash_fn=_progression_hash)


def progression_path(source,version=None,*,write=False):
    short,long,legacy=wire.companion_names(source)
    if isinstance(version,str):version=version.encode('ascii')+b'\0'
    if write:
        return short if version==wire.V3 else long
    if source.parent.name.casefold()=='saved':
        if version==wire.V3:return short
        if version in (wire.V1,wire.V2):
            return long if long.exists() or not legacy.exists() else legacy
    entries=[p for p in (short,long,legacy) if p.is_file()]
    if entries:
        return wire.archive_companion(source,version=version)
    return short if version==wire.V3 else long


def read_progression_ledger(source,data,required=False,version=None):
    paths=wire.companion_names(source)
    if source.parent.name.casefold()=='saved' and version==wire.V3:paths=paths[:1]
    elif source.parent.name.casefold()=='saved' and version in (wire.V1,wire.V2):paths=paths[1:]
    elif source.parent.name.casefold()=='saved' and paths[0].exists():paths=paths[:1];version=wire.V3
    if not required and not any(p.exists() for p in paths):return None
    expected=_progression_save_hash(data)
    deadline=time.monotonic()+10
    while True:
        try:
            entries=[p for p in paths if p.exists()]
            raws=[sim.stable_read(p) for p in entries]
            if raws and all(x==raws[0] for x in raws) and _valid_progression_ledger(raws[0],expected,version):
                return raws[0]
        except (OSError, ValueError):
            pass
        if time.monotonic()>=deadline:
            raise Wait('Replacement progression companion missing, stale, ambiguous or incompatible. Verify the replacement module is ACTIVE in MaddenMods.log and save again; do not resume from an unmatched checkpoint')
        time.sleep(.1)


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
        self.performance=Counter()
        self.session_start=time.monotonic()
        self.last_action_check={}
        self.last_screen_check={}
        self.last_dispatched_action=None

    def write_performance(self):
        if not hasattr(self,'performance'):
            return
        # Observability cannot block a save or change a resume receipt.
        path=self.run/'Performance.json'
        tmp=self.run/('.metrics-'+uuid.uuid4().hex+'.tmp')
        try:
            sim.need(path.resolve()==path,'Performance path was redirected')
            counts=dict(self.performance)
            counts.update(self.ocr.metrics)
            counts['session_elapsed_s']=time.monotonic()-self.session_start
            sim.record(tmp,{'year_index':self.s['year'],'cursor':self.s['cursor'],
                            'step':self.s['step'],
                            'latest_session':{k:round(v,3) for k,v in counts.items()}})
            os.replace(tmp,path)
        except (OSError,ValueError) as exc:
            print(f'Simulator metrics not written: {exc}',flush=True)
        finally:
            tmp.unlink(missing_ok=True)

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
        if screen=='offseason-hub' and self.cfg.get('paired_before_market'):
            return 'BeforeMarket'
        label=AT.get(screen)
        detail=self.cfg['detail']
        if label=='Camp' and self.cfg.get('fresh_trial71_gate') and self.s['year']==1:
            return 'Camp'
        if detail=='reg-post' and label not in ('Reg','Post'):
            return None
        if detail=='lean' and label not in ('Camp','Reg','Post'):
            return None
        return label
    def terminal(self):
        return self.s['year']==29 or (self.active()+1>=self.cfg['seasons'] and not self.cfg['finish_offseason'])
    def graph(self):
        welcome=self.s['year']==0 and not self.s.get('welcome_seen') and 'owner-welcome' in self.refs
        return timeline(self.detailed(),self.terminal(),welcome)

    def owner_notice(self,frame):
        native=route.owner_notice(frame,self.refs['owner-relocation'].image)
        if native:
            return native
        # Remote 800x600 D3D uses the same informational relocation text
        # and single OK button; keep all exact labels and black anchors.
        if ((self.native_host_raster(frame) or
             (self.remote_lowres() and frame.size==probe.SIZE and
              self.w.class_name(self.owner[0])=='D3D Window'))
                and self.native_black(frame,((800,520),(1240,520),(810,600),(1238,600)))):
            boxes=((600,395,1460,450),(600,455,1460,505),(600,505,1460,565))
            lines=tuple(self.ocr_text(frame,box) for box in boxes)
            if (self.ocr_text(frame,(90,95,900,150))=='OWNERMENUOWNERSBOX' and
                re.fullmatch(r'THE[A-Z]+HAVERELOCATED',lines[0]) and
                re.fullmatch(r'TO[A-Z]+ANDBECOME',lines[1]) and
                re.fullmatch(r'THE[A-Z]+',lines[2]) and
                self.native_labels(frame,(((930,625,1120,675),('OK','0K')),))):
                return (1024,646),sim.sha('|'.join(lines).encode('ascii'))
        if not (self.remote_lowres() or self.native_host_raster(frame)):
            return None
        # This specific one-button coach departure notice is informational.
        # Never dismiss a staffing decision or accept a mixed-button modal.
        r,g,b=frame.getpixel((110,104))
        if not (60<r<125 and r>g+30 and frame.getpixel((740,778))==(0,0,0)):
            return None
        message=self.ocr_text(frame,(450,625,1600,670))
        if (self.ocr_text(frame,(90,99,865,145))=='OWNERMENUOWNERSBOX'
                and self.ocr_text(frame,(477,429,704,474))=='HEADCOACH'
                and self.ocr_text(frame,(1135,371,1471,411)) in ('SEASONRECORD','SEASONRECORD00')
                and re.fullmatch(r'[A-Z0-9]+COACH[A-Z0-9]+HAS(?:RESIGNED|RETIRED|BEENFIRED)',message)
                and self.ocr_text(frame,(960,760,1090,802)) in ('OK','0K')):
            return (1024,780),sim.sha(message.encode('ascii'))
        return None

    def file_tab(self,frame):
        if any(self.refs[k].matches(frame) for k in ('file-tab','file-tab-gray','file-tab-dark') if k in self.refs):
            return True
        # Fixed-windowed capture after leaving File Management may retain a
        # gray hover/focus tint in the File tab. Confirm its exact caption
        # and an undimmed neighbouring Settings tab; the caller must also
        # verify the underlying hub before permitting a click.
        if self.remote_lowres():
            r,g,b=frame.getpixel((1650,39))
            a,c,e=frame.getpixel((1680,34))
            return (r>120 and r>g+40 and
                    (a>110 and (a>c+30 or max(a,c,e)-min(a,c,e)<12)) and
                    compact(' '.join(row['text'] for row in self.ocr.read(frame,(1737,32,1813,73),3)))=='FILE')
        if self.native_host_raster(frame):
            # Sofia/HD borderless raster: verify the active Settings/File strip
            # at the same normalized coordinates, with both exact captions.
            r,g,b=frame.getpixel((1650,39))
            a,c,e=frame.getpixel((1680,34))
            return (r>120 and r>g+40 and r>b+40 and
                    a>110 and (a>c+30 or max(a,c,e)-min(a,c,e)<12) and
                    self.ocr_text(frame,(1459,35,1670,69))=='SETTINGS' and
                    self.ocr_text(frame,(1737,32,1813,73))=='FILE')
        return False

    def native_host_raster(self,frame):
        # Only a verified Madden native presentation window (never another app
        # or arbitrary desktop image) may use the independent raster fallback.
        owner=getattr(self,'owner',None)
        w=getattr(self,'w',None)
        if not owner or w is None or frame.size!=probe.SIZE:
            return False
        l,t,r,b=owner[2]
        return (r-l>=800 and b-t>=576 and 1.25<=(r-l)/(b-t)<=2.4 and
                w.class_name(owner[0])=='Madden05NativePresentation')

    @staticmethod
    def native_red(frame,point,minimum=45):
        r,g,b=frame.getpixel(point)
        return r>minimum and r>g+30 and r>b+30

    @staticmethod
    def native_black(frame,points):
        return all(max(frame.getpixel(xy))<=22 for xy in points)

    def native_labels(self,frame,labels):
        # Exact complete tokens, independently read at two scales. Only
        # explicitly listed OCR variants are accepted (e.g. native OK/0K).
        for box,expected in labels:
            expected=(expected,) if isinstance(expected,str) else expected
            if not any(compact(' '.join(row['text'] for row in self.ocr.read(frame,box,scale))) in expected
                       for scale in (2,3)):
                return False
        return True

    def remote_lowres(self):
        owner=getattr(self,'owner',None)
        return bool(owner and getattr(getattr(self,'w',None),'remote_windowed',False)
                    and owner[2][2]-owner[2][0]==800 and owner[2][3]-owner[2][1]==600)

    def matches_ref(self,frame,name):
        ref=self.refs[name]
        if ref.matches(frame):
            return True
        if self.native_host_raster(frame) and (self.native_modal_reference(frame,name) or
                                                self.native_detailed_reference(frame,name)):
            return True
        # Verified remote D3D 800x600 depth chart has a different raster.
        # Require the same five exact labels and the red title anchor.
        if (name == 'depth-chart' and self.remote_lowres() and frame.size == probe.SIZE
                and self.w.class_name(self.owner[0]) == 'D3D Window'
                and self.native_detailed_reference(frame,name)):
            return True
        if not self.remote_lowres() or frame.size!=probe.SIZE:
            return False
        # Windowed 800x600 uses a different font raster. Never relax a
        # non-text image anchor, action location, or schedule checkmark.
        # A small pixel disagreement can pass only with exact matching
        # OCR from the pinned reference and live frame in that same box.
        if isinstance(ref,ScheduleReference):
            if None in ref.progress or tuple(ref.mark(frame,box) for box in ref.marks)!=ref.progress:
                return False
        body=ref.body if isinstance(ref,FormReference) else ref
        for err,(box,tol) in zip(body.errors(frame),body.anchors):
            if err<=tol:
                continue
            if err>tol+(15 if body.glyphs else 12):
                return False
            expected=self.ocr_text(body.image,box)
            if len(expected)<4 or self.ocr_text(frame,box)!=expected:
                return False
        if isinstance(ref,FormReference):
            for box,expected_mask in ref.labels:
                observed=dark_label_mask(frame.crop(box))
                union=ImageChops.lighter(observed,expected_mask).histogram()[255]
                diff=ImageChops.difference(observed,expected_mask).histogram()[255]
                if not union or diff>union*.50:
                    return False
                if diff>union*.23:
                    # Wider crop remains inside the verified button and
                    # prevents small glyphs touching an OCR crop boundary.
                    x1,y1,x2,y2=box
                    crop=(max(0,x1-30),max(0,y1-8),min(probe.SIZE[0],x2+30),min(probe.SIZE[1],y2+8))
                    def labels(image):
                        return {compact(' '.join(r['text'] for r in self.ocr.read(image,crop,scale)))
                                for scale in (2,3)}
                    if not any(len(t)>=2 for t in labels(ref.image)&labels(frame)):
                        return False
        return True

    def native_detailed_reference(self,frame,name):
        # Detailed optional offseason path: exact header, controls, and all
        # existing native completion checkmarks; never substitute a year stage.
        schedule={'schedule-before-rfa':((410,574,820,609),'RESTRICTEDFREEAGENTS'),
                  'schedule-before-resign':((410,670,820,707),'RESIGNPLAYERS'),
                  'schedule-before-ufa':((1295,574,1730,609),'FREEAGENTSIGNING'),
                  'schedule-fa-open':((1295,670,1730,707),'REORDERDEPTHCHARTS'),
                  'schedule-fa-complete':((1295,764,1730,810),'STARTNEWSEASON')}
        if name in schedule:
            ref=self.refs[name]
            return (isinstance(ref,ScheduleReference) and None not in ref.progress and
                    tuple(ref.mark(frame,box) for box in ref.marks)==ref.progress and
                    self.native_red(frame,(110,104),minimum=125) and
                    self.native_red(frame,(1650,39),minimum=125) and
                    self.native_labels(frame,(((90,95,900,150),'OFFSEASONSCHEDULE'),schedule[name])))
        hubs={
            'rfa-player-hub':(((90,95,1090,150),'RESTRICTEDFREEAGENTS'),((120,146,445,190),'TEAMMANAGEMENT'),((420,146,745,190),'OFFERCONTRACT'),((230,1050,650,1108),'OFFSEASONSCHEDULE')),
            'resign-player-hub':(((90,95,1090,150),'RESIGNPLAYERS'),((120,146,445,190),'TEAMMANAGEMENT'),((420,146,745,190),'SIGNPLAYER'),((230,1050,650,1108),'OFFSEASONSCHEDULE')),
            'depth-chart':(((90,95,1090,150),'DEPTHCHART'),((230,1050,650,1108),'OFFSEASONSCHEDULE'),((1750,475,1970,550),'REORDER'),((1750,735,1970,810),'ASSIGN'),((1380,1050,1830,1108),'NEXTSEASON')),
        }
        return (name in hubs and self.native_red(frame,(110,104),minimum=125) and
                self.native_labels(frame,hubs[name]))

    def native_modal_reference(self,frame,name):
        # Profile-specific text identities and controls, at existing normalized
        # native geometry. Do not accept a generic warning or another modal.
        if name=='tv-contract':
            # Informational native TV offer: exact title, invariant TV pictogram,
            # earned/amount/term lines and sole Continue (no offer selection).
            body=self.refs[name].body
            return (replace(body,anchors=body.anchors[1:2]).matches(frame) and
                    self.native_black(frame,((800,520),(1240,520),(810,680),(1238,680))) and
                    self.native_labels(frame,(((800,365,1250,420),'TVCONTRACT'),
                    ((700,570,1350,614),'ALOCALTVCONTRACTWORTH'),((880,702,1168,752),'CONTINUE'))) and
                    re.fullmatch(r'THE[A-Z]+HAVEEARNED',self.ocr_text(frame,(700,530,1350,575))) is not None and
                    re.fullmatch(r'[0-9][0-9O]*MAYEARFOR[0-9]+YEARS?',self.ocr_text(frame,(700,610,1350,660))) is not None)
        labels={
            'preseason-confirm':(((900,365,1150,420),'WARNING'),((760,450,1300,505),'ADVANCETOTHEPRESEASON'),((920,558,1130,601),'YES'),((920,645,1130,688),'NO')),
            'simulate-menu':(((910,297,1140,345),'SIMULATE'),((880,444,1170,483),'SIMULATEGAME'),((880,530,1170,568),'SIMULATEWEEK'),((840,615,1210,650),'SIMULATEPRESEASON'),((880,700,1170,740),'CANCEL')),
            'regular-sim-menu':(((910,297,1140,345),'SIMULATE'),((880,444,1170,483),'SIMULATEGAME'),((880,530,1170,568),'SIMULATEWEEK'),((860,615,1190,650),'SIMULATESEASON'),((880,700,1170,740),'CANCEL')),
            'playoff-sim-menu':(((910,297,1140,345),'SIMULATE'),((880,444,1170,483),'SIMULATEGAME'),((880,530,1170,568),'SIMULATEROUND'),((840,615,1210,650),'SIMULATEPLAYOFFS'),((880,700,1170,740),'CANCEL')),
            'simulate-entire-preseason':(((700,418,1350,463),'SIMULATEENTIREPRESEASON'),((925,525,1125,566),'YES'),((925,614,1125,654),'NO')),
            'simulate-entire-regular':(((700,418,1350,463),'SIMULATEENTIREREGULARSEASON'),((925,525,1125,566),'YES'),((925,614,1125,654),'NO')),
            'simulate-entire-playoffs':(((700,418,1350,463),'SIMULATEENTIREPLAYOFFS'),((925,525,1125,566),'YES'),((925,614,1125,654),'NO')),
            'advance-to-regular':(((720,370,1330,420),'ADVANCETOREGULARSEASON'),((800,485,1246,525),'YES'),((800,570,1246,610),'NO'),((800,654,1246,700),'PLAYERPROGRESSION')),
            'trade-deadline':(((700,462,1350,520),'THETRADINGDEADLINEISWEEK6'),((600,525,1450,575),'THERECANBENOTRADINGAFTERTHEDEADLINE'),((930,634,1120,677),('OK','0K'))),
            'confirm-owner-entry':(((780,390,1275,435),'ADVANCETOOWNERMODE'),((880,440,1170,491),'OFFSEASON'),((925,550,1125,595),'YES'),((925,632,1125,685),'NO')),
            'post-no':(((780,390,1275,435),'ADVANCETOOWNERMODE'),((880,440,1170,491),'OFFSEASON'),((925,550,1125,595),'YES'),((925,632,1125,685),'NO')),
            'coach-vacancies':(((825,420,1230,475),'LETCPUFILLALLOPEN'),((850,482,1210,530),'COACHPOSITIONS'),((930,589,1120,634),'YES'),((930,675,1120,720),'NO')),
            'confirm-offseason':(((650,388,1410,434),'AREYOUSUREYOUWANTTOADVANCE'),((800,444,1250,490),'TOTHEOFFSEASON'),((910,550,1140,600),'YES'),((910,635,1140,685),'NO')),
            'training-staff':(((910,285,1140,340),'WARNING'),((925,542,1125,590),'USERSIGN'),((925,630,1125,682),'CPUSIGN'),((925,717,1125,765),'CANCEL')),
            'overwrite-confirm':(((900,330,1150,384),'OVERWRITE'),((750,420,1300,475),'DOYOUWANTTOOVERWRITE'),((960,585,1090,635),'YES'),((960,675,1090,725),('NO','N0'))),
        }
        prior={'confirm-start-season':'STARTOFNEWSEASON','confirm-new-season-after-fa':'STARTOFNEWSEASON',
               'confirm-enter-rfa':'RESTRICTEDFREEAGENTS','confirm-enter-resign':'RESIGNPLAYERS',
               'confirm-enter-ufa':'FREEAGENTSIGNING','confirm-depth-chart':'REORDERDEPTHCHARTS'}
        if name in prior:
            labels[name]=(((700,430,1350,470),'THISWILLSKIPALLOFFSEASONTASKS'),((700,489,1350,530),'PRIORTO'+prior[name]),((880,590,1160,635),'ACCEPT'),((880,675,1160,720),'CANCEL'))
        if name not in labels:
            return False
        # The dark modal body must be present at symmetric non-text positions.
        # Narrow staffing/vacancy modals have a separate verified interior.
        pts=((800,520),(1240,520),(810,600),(1238,600))
        if name in ('training-staff','coach-vacancies'):
            pts=((770,520),(1278,520),(770,600),(1278,600))
        if name=='advance-to-regular':
            pts=((680,550),(1368,550),(730,640),(1318,640))
        return (self.native_black(frame,pts) and self.native_labels(frame,labels[name]))

    def known(self,frame,name):
        if name=='camp' and self.remote_lowres():
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            # The native 800x600 raster changes italic header antialiasing.
            # Require the two unaffected image anchors AND both exact labels.
            return (replace(ref,anchors=ref.anchors[1:]).matches(frame) and
                    self.ocr_text(frame,(92,102,674,140))=='SELECTDRILLPLAYER' and
                    self.ocr_text(frame,(1470,657,1877,687))=='SKIPTRAININGCAMP')
        if name=='camp' and self.native_host_raster(frame):
            ref=self.refs[name]
            if ref.matches(frame):
                return True
            # The old text rasters differ at full native display resolution;
            # preserve the non-text drill artwork anchor and all exact labels.
            r,g,b=frame.getpixel((110,104))
            a,c,e=frame.getpixel((1470,657))
            return (r>125 and r>g+40 and r>b+40 and
                    min(a,c,e)>100 and max(a,c,e)-min(a,c,e)<15 and
                    replace(ref,anchors=ref.anchors[1:2]).matches(frame) and
                    self.ocr_text(frame,(90,95,820,150)) in ('SELECTDRILLPLAYER','SELECTDRILLIPLAYER') and
                    self.ocr_text(frame,(1470,657,1877,687))=='SKIPTRAININGCAMP' and
                    self.ocr_text(frame,(126,146,420,185))=='TEAMMANAGEMENT' and
                    self.ocr_text(frame,(423,146,705,185))=='STORYLINECENTRAL')
        if name in ('file-screen','file-done') and self.native_host_raster(frame):
            # Actual Sofia 2560x1440 frame and four alpha archived forms:
            # the toolbar is absent, the Franchise field/table/three controls
            # are fixed, and the header remains undimmed. Never accept a modal.
            if self.refs[name].matches(frame):
                return True
            return (self.native_red(frame,(110,104),minimum=125) and
                    self.native_black(frame,((1650,39),(1680,34),(650,470),(1400,470))) and
                    self.native_labels(frame,(((90,95,820,150),'FILEMANAGEMENT'),
                        ((590,205,810,250),'SAVEFILEAS'),((590,265,810,309),'CURRENTFILE'),
                        ((802,399,970,442),'FRANCHISE'),((1350,1054,1580,1102),'SAVE'),
                        ((310,1054,525,1102),'DONE'),((1670,1054,1900,1102),'DELETE'))))
        if name=='file-screen' and self.remote_lowres():
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            return (replace(ref.body,anchors=ref.body.anchors[1:]).matches(frame) and
                    self.ocr_text(frame,(92,102,674,140))=='FILEMANAGEMENT' and
                    self.ocr_text(frame,(632,215,806,246))=='SAVEFILEAS' and
                    self.ocr_text(frame,(590,265,806,309))=='CURRENTFILE' and
                    self.ocr_text(frame,(1350,1054,1580,1102))=='SAVE' and
                    self.ocr_text(frame,(310,1054,525,1102))=='DONE' and
                    self.ocr_text(frame,(1670,1054,1900,1102))=='DELETE')
        if name=='file-done' and self.remote_lowres():
            # Match the full form and exact Done control, not a tooltip or modal.
            return self.known(frame,'file-screen') and self.ocr_text(frame,(310,1054,525,1102))=='DONE'
        if name=='ufa-player-hub' and (self.remote_lowres() or self.native_host_raster(frame)):
            if self.matches_ref(frame,name):
                return True
            # The 800x600 text is wider and left-shifted in the 30-day badge.
            # Only the exact entry screen, not a later day or modal, qualifies.
            labels=(((95,100,710,145),'FREEAGENTSIGNING'),
                    ((243,1055,610,1104),'OFFSEASONSCHEDULE'),
                    ((418,149,627,188),'ADVANCEDAY'),
                    ((627,149,818,188),'SIGNPLAYER'),
                    ((1190,145,1620,192),'30DAYSREMAINING'))
            red=lambda pt: frame.getpixel(pt)[0]>125 and frame.getpixel(pt)[0]>frame.getpixel(pt)[1]+40
            return (red((110,104)) and red((440,157)) and red((1200,159)) and
                    all(any(compact(' '.join(r['text'] for r in self.ocr.read(frame,box,scale)))==label
                            for scale in (2,3,5)) for box,label in labels))
        if name=='same-year-pro-bowl':
            year=self.cfg['display_base']+self.s['year']
            return (self.known(frame,'pro-bowl') and not self.known(frame,'post-ready') and
                    self.ocr_text(frame,(1440,411,1930,450))==f'{year}SEASONPROBOWL')
        if name=='same-year-regular-week-one':
            year=self.cfg['display_base']+self.s['year']
            return (self.known(frame,'regular-hub') and
                    self.ocr_text(frame,(1440,411,1930,450))==f'{year}SEASONWEEK1')
        if name.startswith('file-ready:'):
            hub=name.split(':',1)[1]
            return self.file_tab(frame) and self.known(frame,hub)
        if name in SEASON_HUBS:
            modal='simulate-menu' if name=='preseason-hub' else 'regular-sim-menu'
            if (self.roster_warning_shape(frame) or self.matches_ref(frame,modal)
                    or (name=='preseason-hub' and self.matches_ref(frame,'tv-contract'))):
                return False
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            if self.remote_lowres() or self.native_host_raster(frame):
                stage='PRESEASON' if name=='preseason-hub' else 'SEASON'
                phase=self.ocr_text(frame,(1440,411,1930,450))
                red=lambda xy:frame.getpixel(xy)[0]>125 and frame.getpixel(xy)[0]>frame.getpixel(xy)[1]+40
                if (self.ocr_text(frame,(96,104,387,140))=='PLAYWEEK'
                        and (self.ocr_text(frame,(575,145,725,187))=='SIMULATE'
                             or compact(' '.join(r['text'] for r in self.ocr.read(frame,(575,145,725,187),3)))=='SIMULATE')
                        and self.ocr_text(frame,(1467,202,1930,245))=='GAMEOFTHEWEEK'
                        and re.fullmatch(r'[0-9]{4}'+stage+r'WEEK1',phase)
                        and red((110,104)) and red((583,157))):
                    return True
            # Simulate changes fill on hover. Keep the exact Play Week
            # header and season/week checks, but verify the caption rather
            # than comparing the button's fill to one reference image.
            if not replace(ref,anchors=ref.anchors[:1]).matches(frame):
                return False
            if not replace(ref,anchors=ref.anchors[1:2]).matches(frame):
                if self.ocr_text(frame,SIMULATE_TAB)!='SIMULATE':
                    return False
                # A disabled gray tab is not an actionable hub.
                if not any(r>g+12 and r>b+12 for r,g,b in
                           (frame.getpixel(xy) for xy in ((583,157),(720,177),(590,155)))):
                    return False
            stage='PRESEASON' if name=='preseason-hub' else 'SEASON'
            return re.fullmatch(r'[0-9]{4}'+stage+r'WEEK1',
                                self.ocr_text(frame,(1440,411,1930,450))) is not None
        if name in ('super-bowl-sim-menu','pro-bowl-sim-menu'):
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            # The dim overlay can shade the underlying round text differently.
            # Retain the modal title geometry and require both exact round
            # labels plus the two expected button captions.
            if not replace(ref.body,anchors=ref.body.anchors[:1]).matches(frame):
                if not (self.remote_lowres() or self.native_host_raster(frame)):
                    return False
                # At 800x600 the native modal title raster differs from the
                # reviewed reference. Keep strict geometry, title and all
                # four round/button OCR checks before authorizing input.
                def red(xy):
                    r,g,b=frame.getpixel(xy)
                    return r>40 and r>g+30 and r>b+30
                if not (red((720,420)) and red((1320,420))
                        and all(max(frame.getpixel(xy))<15 for xy in
                                ((750,468),(1300,468),(750,670),(1024,480)))
                        and self.ocr_text(frame,(910,397,1140,435))=='SIMULATE'):
                    return False
            year=self.cfg['display_base']+self.s['year']
            round_name='SUPERBOWL' if name=='super-bowl-sim-menu' else 'PROBOWL'
            return (self.ocr_text(frame,(350,208,565,248))==round_name and
                    self.ocr_text(frame,(1440,411,1930,450))==f'{year}SEASON{round_name}' and
                    (self.ocr_text(frame,(916,539,1130,572))=='SIMULATEGAME' or
                     (self.native_host_raster(frame) and self.native_labels(frame,(((870,526,1178,586),'SIMULATEGAME'),)))) and
                    self.ocr_text(frame,(906,621,1146,664))=='CANCEL')
        if name in PLAYOFF_HUBS:
            modal=PLAYOFF_HUBS[name]
            if (self.roster_warning_shape(frame) or self.known(frame,modal)
                    or (name=='pro-bowl' and self.matches_ref(frame,'post-no'))):
                return False
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            if self.remote_lowres() or self.native_host_raster(frame):
                round_name={'wild-card':'WILDCARD','super-bowl':'SUPERBOWL','pro-bowl':'PROBOWL'}[name]
                year=self.cfg['display_base']+self.s['year']
                red=lambda xy:frame.getpixel(xy)[0]>125 and frame.getpixel(xy)[0]>frame.getpixel(xy)[1]+40
                if (self.ocr_text(frame,(96,104,387,140))=='PLAYWEEK'
                        and (self.ocr_text(frame,(575,145,725,187))=='SIMULATE'
                             or compact(' '.join(r['text'] for r in self.ocr.read(frame,(575,145,725,187),3)))=='SIMULATE')
                        and self.ocr_text(frame,(345,202,565,250))==round_name
                        and (self.ocr_text(frame,(1440,411,1930,450))==f'{year}SEASON{round_name}'
                             or (self.native_host_raster(frame) and self.native_labels(frame,(((1440,411,1930,450),f'{year}SEASON{round_name}'),))))
                        and self.ocr_text(frame,(1467,202,1930,245))=='GAMEOFTHEWEEK'
                        and red((110,104)) and red((583,157))):
                    return True
            # Both round labels must still agree; only the tab fill may vary.
            if not replace(ref,anchors=ref.anchors[1:]).matches(frame):
                return False
            return (self.ocr_text(frame,SIMULATE_TAB)=='SIMULATE' and
                    any(r>g+12 and r>b+12 for r,g,b in
                        (frame.convert('RGB').getpixel(xy) for xy in ((583,157),(720,177),(590,155)))))
        if name=='schedule-select' and (self.remote_lowres() or self.native_host_raster(frame)):
            if self.matches_ref(frame,name):
                return True
            r,g,b=frame.getpixel((110,104))
            return (r>125 and r>g+40
                    and self.ocr_text(frame,(90,102,908,146))=='PRESEASONSCHEDULESELECT'
                    and self.ocr_text(frame,(760,333,1290,378))=='CHOOSE4MOREOPPONENTS'
                    and self.ocr_text(frame,(1500,1060,1790,1107))=='PLAYWEEK'
                    and self.ocr_text(frame,(492,413,965,462)) in ('AFCNORTH','NFCNORTH')
                    and self.ocr_text(frame,(1090,413,1565,462)) in ('AFCEAST','NFCEAST'))
        if name=='owner-welcome' and (self.remote_lowres() or self.native_host_raster(frame)):
            if self.matches_ref(frame,name):
                return True
            return (self.native_labels(frame,(((700,271,1390,322),'WELCOMETOOWNERSBOX'),))
                    and self.ocr_text(frame,(440,349,1490,445))=='THISFEATUREINFRANCHISEMODELETSYOUBECOMETHEOWNEROFYOURFAVORITETEAM'
                    and self.ocr_text(frame,(605,640,1455,707))=='RENOVATEYOURSTADIUMORWORKWITHYOURCITYTOBUILDANEWONE'
                    and self.ocr_text(frame,(970,797,1080,841)) in ('OK','0K'))
        if name=='offseason-hub' and self.native_host_raster(frame):
            return (self.matches_ref(frame,name) or
                    (self.native_red(frame,(110,104),minimum=125) and
                     self.native_red(frame,(1650,39),minimum=125) and
                     self.native_labels(frame,(((90,95,900,150),'OFFSEASONSCHEDULE'),
                       ((1300,760,1720,805),'STARTNEWSEASON'),
                       ((1300,675,1720,705),'REORDERDEPTHCHARTS'),
                       ((420,575,815,605),'RESTRICTEDFREEAGENTS')))))
        if name=='owner-hub':
            ref=self.refs[name]
            if self.matches_ref(frame,name):
                return True
            if self.remote_lowres() or self.native_host_raster(frame):
                r,g,b=frame.getpixel((110,104))
                if (r>125 and r>g+40
                        and self.ocr_text(frame,(90,99,865,145))=='OWNERMENUOWNERSBOX'
                        and self.ocr_text(frame,(660,351,850,389))=='FANSUPPORT'
                        and self.ocr_text(frame,(975,212,1225,254))=='SEASONRECORD'
                        and (self.ocr_text(frame,(1450,1060,1777,1105))=='OFFSEASONSCHEDULE' or self.native_labels(frame,(((1390,1055,1820,1105),'OFFSEASONSCHEDULE'),)))):
                    return True
            # Footer lettering can vary with focus or its highlight. Keep the
            # two undimmed Owner Box anchors and verify the exact action.
            return (replace(ref,anchors=ref.anchors[:2]).matches(frame) and
                    self.ocr_text(frame,(1443,1067,1802,1101))=='OFFSEASONSCHEDULE')
        if name=='post-ready':
            # The year and score vary. Do not mistake the dimmed modal or
            # the unplayed Pro Bowl hub for the completed-game hub.
            ref=self.refs.get(name)
            if ref is None or self.matches_ref(frame,'post-no'):
                return False
            if self.matches_ref(frame,name):
                return True
            if self.remote_lowres() or self.native_host_raster(frame):
                year=self.cfg['display_base']+self.s['year']
                r,g,b=frame.getpixel((110,104))
                if (r>125 and r>g+40
                        and self.ocr_text(frame,(96,104,387,140))=='PLAYWEEK'
                        and self.ocr_text(frame,(345,202,565,250))=='PROBOWL'
                        and self.ocr_text(frame,(1440,411,1930,450))==f'{year}SEASONPROBOWL'
                        and self.ocr_text(frame,(1467,202,1930,245))=='GAMEOFTHEWEEK'
                        and self.ocr_text(frame,(1390,1055,1800,1104))=='ADVANCETOOFFSEASON'):
                    return True
            core=replace(ref,anchors=ref.anchors[:3])
            return core.matches(frame) and self.ocr.has(frame,(1406,1069,1773,1097),
                                                         'ADVANCE TO OFF-SEASON')
        return self.matches_ref(frame,name)

    def acquire_start(self):
        # Only called after explicit launch/resume, never in the active loop.
        previous=self.s.get('target')
        target=self.w.prepare(previous)
        if previous is not None:
            sim.need(target[:2]==tuple(previous[:2]),
                     'Resume requires the same Madden window and process')
        self.last=self.w.sample(target)  # Validate capture + actual dimensions first.
        self.owner=target
        current=route.absolute_target(target)
        if previous is not None and previous!=current:
            print(f'Madden window layout changed from {previous[2]} to {current[2]}; rechecking the saved screen.',flush=True)
            self.s['target']=current
            self.persist()
        return target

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
                        started=time.monotonic()
                        self.last=self.w.sample(target)
                        if hasattr(self,'performance'):
                            self.performance['captures']+=1
                            self.performance['capture_s']+=time.monotonic()-started
                        return self.last
                    except ValueError:
                        if self.w.current()==target:
                            raise
            time.sleep(.18)
        raise Wait('Madden did not regain focus')

    def ocr_text(self,frame,box):
        return compact(' '.join(row['text'] for row in self.ocr.read(frame,box)))

    @staticmethod
    def roster_warning_shape(frame):
        if frame.size!=probe.SIZE:
            return False
        # The two-button roster warning has a red title strip and opaque
        # black body. This cheap filter avoids OCR during ordinary sim frames.
        rgb=frame if frame.mode=='RGB' else frame.convert('RGB')
        def red(x,y):
            r,g,b=rgb.getpixel((x,y))
            return r>=45 and r>=g+30 and r>=b+30
        return (all(red(x,403) for x in (620,820,1180,1420))
                and all(max(rgb.getpixel((x,y)))<=22 for x,y in
                        ((620,560),(1420,560),(850,665),(1195,733))))

    def roster_warning(self,frame):
        if not self.roster_warning_shape(frame):
            return None
        rows=[compact(row['text']) for row in self.ocr.read(frame,ROSTER_WARNING)]
        if (not rows or rows[0]!='WARNING' or not any('HAVETOOFEW' in r for r in rows)
                or 'PLEASECHECKROSTERBREAKDOWN' not in rows
                or rows[-2:]!=['USERSIGN','CPUSIGN']):
            return None
        # Key the warning by both the text and the background fixture;
        # a new week can legitimately require the same position again.
        stage=self.ocr_text(frame,(1440,411,1960,451))
        match=re.search(r'[0-9]{4}(?:PRESEASON|SEASON)WEEK[0-9]{1,2}',stage)
        return ((match[0] if match else 'unknown-week'), '|'.join(rows))

    def handle_roster_warning(self,frame):
        warning=self.roster_warning(frame)
        if not warning:
            return False
        key=':'.join(warning)
        history=self.s.setdefault('roster_signatures',[])
        if key in history:
            return False
        if self.roster_warning(self.frame(30))!=warning:
            return False
        sim.need(len(history)<64,'Too many roster warnings during this season')
        prior=self.s.get('armed')
        history.append(key)
        try:
            self.click(ROSTER_CPU_SIGN,lambda f:self.roster_warning(f)==warning,'roster CPU Sign')
        except Wait:
            # click() only raises Wait if no press was delivered.
            history.remove(key)
            self.s['armed']=prior
            self.persist()
            raise
        self.s['armed']=prior
        self.persist()
        return True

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
            if (self.s['cursor'] in SEASON_ACTIONS
                    and self.s.get('step') in ('route','waiting')
                    and self.handle_roster_warning(frame)):
                expiry=time.monotonic()+timeout
                match,n=None,0
                continue
            started=time.monotonic()
            hits=[name for name in names if self.known(frame,name)]
            if hasattr(self,'performance'):
                self.performance['screen_checks']+=1
                self.performance['screen_check_s']+=time.monotonic()-started
                self.last_screen_check={'expected':list(names),'matched':hits}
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
                    notice=self.owner_notice(frame)
                    if notice:
                        xy,digest=notice
                        history=self.s.setdefault('owner_notices',[])
                        if digest not in history and self.owner_notice(self.frame(30))==notice:
                            sim.need(len(history)<24,'Too many consecutive Owner Mode notices')
                            history.append(digest)
                            self.click(xy,lambda f:self.owner_notice(f)==notice,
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
        failures=[]
        for attempt in range(3):
            self.last_action_check={'action':label,'attempt':attempt+1,'check':'focus/capture'}
            fresh=self.frame(30)
            self.last_action_check['check']='screen/control check'
            if predicate(fresh):
                self.last_action_check['check']='window integrity / mouse target'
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
                        elif label in SIMULATE_HUBS or label=='tv-contract':
                            send_pointer_click(self.w,self.owner,target,xy,predicate)
                        else:
                            self.w.send(self.owner,target,xy)
                    except probe.BeforePress:
                        self.last_action_check['check']='pre-press focus, geometry, or control changed'
                        self.s['armed']=None
                        self.persist()
                    else:
                        self.last_dispatched_action=label
                        if hasattr(self,'performance'):
                            self.performance['input_dispatches']+=1
                        return
            failures.append(self.last_action_check['check'])
            if attempt<2:
                time.sleep(.20)
        checks=', '.join(dict.fromkeys(failures))
        raise Wait(f'{label}: {checks} did not verify; no click was sent')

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
            if kind=='form':
                return frame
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

    def current_default_names(self,name):
        # Native default franchiseNN zero/O OCR confusion is only permitted
        # when the actual pinned slot is the unique matching on-disk file.
        # Scratch slots and arbitrary names never get an alias.
        expected=normalize_name(name)
        if not re.fullmatch(r'FRANCHISE[0-9]{2}',expected):
            return (expected,)
        # Uppercase native overwrite form also reads digit 1 as L or I at 800x600.
        # Permit only observed native suffix substitutions after checking the
        # pinned on-disk identity is unique.
        aliases=tuple(dict.fromkeys((expected,expected[:-2]+expected[-2:].replace('0','O'),
             expected[:-2]+expected[-2:].replace('1','L'),
             expected[:-2]+expected[-2:].replace('0','O').replace('1','L'),
             expected[:-2]+expected[-2:].replace('1','I'),
             expected[:-2]+expected[-2:].replace('0','O').replace('1','I'))))
        matches=[p for p in self.save_dir.glob('*.fra')
                 if normalize_name(p.stem) in aliases]
        if len(matches)!=1 or normalize_name(matches[0].stem)!=expected:
            return (expected,)
        return aliases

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
        # Every replacement-engine checkpoint must have a complete matching
        # pair, including the first one, and must stay on the seed's version.
        version=self.cfg.get('progression_ledger_version')
        pin=version.encode('ascii')+b'\0' if version else None
        ledger=read_progression_ledger(source,data,required=bool(version),version=pin)
        if ledger is not None:
            companion=progression_path(dest,ledger[:8],write=True)
            companion.parent.mkdir(exist_ok=True)
            sim.need(companion.parent.resolve()==companion.parent,'Progression archive folder was redirected')
            copies.append((companion,ledger))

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
        started=time.perf_counter()
        digest,flagged,hashes=job.result()
        if hasattr(self,'performance'):
            self.performance['checkpoint_copies']+=1
            self.performance['archive_blocking_s']+=time.perf_counter()-started
        prior_year=self.s['pending_archive']['year']
        self.s.update(working_sha=digest,save_sha=digest)
        if hashes:
            self.s.setdefault('checkpoint_hashes',{}).update(hashes)
        if flagged and prior_year==self.s['year']:
            self.s['flagged']=True
        del self.s['pending_archive']
        self.archive_future=None
        self.persist()
        self.write_performance()

    def save_overwrite(self):
        label=self.s['save']
        name=self.cfg['slot']
        slot=self.save_dir/(name+'.fra')
        form_opened=False
        if self.s['step'] in ('save-entry','save-menu'):
            self.open_save_form()
            form_opened=True
        if self.s['step']=='save-form' and self.s.get('armed')!='request current save overwrite':
            self.drain_archive(wait=True)
            prior,_=slot_fingerprint(slot)
            sim.need(prior[2]==self.s['working_sha'],
                     'The current save changed outside this run; no overwrite was sent')
            ready='file-ready:'+self.s['cursor']
            # An unopened or dismissed save form can recover from the exact
            # checkpoint hub only when no Save request is armed.
            if not form_opened and getattr(self,'resuming',False):
                match,_=self.stable(('file-screen',ready))
                if match==ready:
                    self.s.update(step='save-entry',armed=None)
                    self.persist()
                    self.open_save_form()
            elif not form_opened:
                self.stable(('file-screen',))
            def requested(f):
                self.last_action_check['check']='File Management screen'
                if not self.known(f,'file-screen'):
                    return False
                self.last_action_check['check']='Current File name'
                seen,_=current_seed_on_frame(self.save_dir,self.ocr,f)
                if seen!=slot or normalize_name(seen.stem)!=normalize_name(name):
                    return False
                self.last_action_check['check']='prefilled Save As filename'
                if not any(self.ocr.exact_name(f,v) for v in self.current_default_names(name)):
                    return False
                self.last_action_check['check']='existing save fingerprint'
                return slot_fingerprint(slot)[0]==prior
            self.s['overwrite_prior']=prior
            self.click(SAVE_BUTTON,requested,'request current save overwrite')
        observed_confirmation=False
        if self.s['step']=='save-form':
            # A pending Save click is only a request; only the matching
            # explicit modal permits the subsequent overwrite confirmation.
            self.stable(('overwrite-confirm',))
            self.s.update(step='save-confirm-overwrite',armed=None)
            self.persist()
            observed_confirmation=True
        if self.s['step']=='save-confirm-overwrite':
            if self.s.get('armed')!='confirm current save overwrite':
                if not observed_confirmation:
                    self.stable(('overwrite-confirm',))
                def authorized(f):
                    self.last_action_check['check']='overwrite confirmation screen'
                    if not self.known(f,'overwrite-confirm'):
                        return False
                    self.last_action_check['check']='overwrite confirmation filename'
                    if not any(self.ocr.overwrite_name(f,v) for v in self.current_default_names(name)):
                        return False
                    self.last_action_check['check']='existing save fingerprint'
                    return slot_fingerprint(slot)[0]==self.s['overwrite_prior']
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

    def paired_parity_gate(self):
        """A prospective branch advances only after its exact saved checkpoint passes."""
        gate=getattr(self,'cfg',{}).get('paired_parity')
        if not gate:
            return
        from paired_experiment import hash_file
        sim.need(gate['calibration'] in (70,71) and hash_file(Path(gate['bridge']))==gate['offline_sha256'],
                 'Pinned prospective parity bridge changed')
        checked=self.s.setdefault('verified_paired_parity',{})
        base=self.cfg['display_base']
        first=self.cfg['first_year']
        script=HERE.parents[1]/'Player Progression'/'Replacement Engine'/'live_progression_parity.py'
        # The normal archive is immutable and the journal is committed before this check.
        for key,digest in self.s.get('checkpoint_hashes',{}).items():
            match=re.fullmatch(r'(Reg|Post|Camp)([0-9]{4})',key)
            if not match or (gate.get('keys') and key not in gate['keys']):
                continue
            phase,display=match.groups(); year=int(display)-base
            if key in checked:
                sim.need(checked[key]==digest,'Previously verified checkpoint changed')
                continue
            dest=self.output/(key+'.fra')
            comp=progression_path(dest)
            sim.need(hash_file(dest)==digest,'Parity checkpoint hash disagrees with journal')
            if phase=='Camp':
                previous=self.output/(f'Post{int(display)-1}.fra')
                args=['--annual',str(previous),str(progression_path(previous)),str(dest),str(year-1)]
            else:
                previous=(Path(gate['seed_path']) if phase=='Reg' and year==first else
                    self.output/(('Camp' if phase=='Reg' else 'Reg')+display+'.fra'))
                prior_ledger=(Path(gate['ledger_path']) if phase=='Reg' and year==first else progression_path(previous))
                args=['--season',str(dest),str(comp),str(year),'--before-season',str(previous),str(prior_ledger)]
            folder=self.run/'Parity'
            folder.mkdir(exist_ok=True)
            sim.need(folder.resolve()==folder,'Parity output redirected')
            report=folder/(key+'.json')
            sim.need(not report.exists(),'Previous paired parity attempt retained; do not overwrite or bypass it')
            proc=subprocess.run([sys.executable,'-B',str(script),*args,'--cal',str(gate['calibration']),'--output',str(report),
                                 '--require-sync'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                text=True,encoding='utf-8',errors='replace',timeout=120,
                                creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            sim.record(folder/(key+'-result.json'),{'checkpoint':key,'save_sha256':digest,
                        'bridge_sha256':gate['offline_sha256'],'exit_code':proc.returncode,
                        'report':str(report),'output':proc.stdout})
            sim.need(proc.returncode==0 and report.is_file(),f'Paired Trial{gate["calibration"]} parity failed at {key}; no further input')
            checked[key]=digest
            self.persist()
            print(f'Paired Trial{gate["calibration"]} parity passed: {key}',flush=True)

    def loop(self):
        handoff=None
        while True:
            gate=getattr(self,'cfg',{}).get('paired_parity')
            if gate and (not gate.get('keys') or not set(gate['keys']).issubset(self.s.get('verified_paired_parity',{}))):
                self.drain_archive(wait=True)
                self.paired_parity_gate()
            elif getattr(self,'cfg',{}).get('paired_before_market'):
                self.drain_archive(wait=True)
            else:
                self.drain_archive()
            recent,handoff=handoff,None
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
                retry_key=f'{self.s["year"]}:{current}'
                if (current=='simulate-entire-preseason'
                        and self.s.get('armed')==current and expected==('advance-to-regular',)):
                    # The native handoff can already be at Week 1, including
                    # after an intervening screen. Accept only the exact
                    # expected year/week and never resend preseason input.
                    match,frame=self.stable((*expected,'same-year-regular-week-one'),
                                            timeout=WAITS[current])
                    if match=='same-year-regular-week-one':
                        match='regular-hub'
                elif (getattr(self,'resuming',False) and current=='super-bowl'
                        and self.s.get('armed')==current and expected==('super-bowl-sim-menu',)):
                    # The game may already have advanced while the driver was
                    # waiting for the menu. Accept an observed same-year
                    # successor; never reissue a Super Bowl input from it.
                    match,frame=self.stable((*expected,'same-year-pro-bowl',current),timeout=20)
                    if match=='same-year-pro-bowl':
                        match='pro-bowl'
                    elif match==current:
                        sim.need(self.s.get('simulate_resume_key')!=retry_key,
                                 'The Super Bowl menu already had one recovery attempt')
                        self.s['simulate_resume_key']=retry_key
                        self.click(self.refs[current].button,lambda f:self.known(f,current),current)
                        match,frame=self.stable((*expected,'same-year-pro-bowl'),WAITS.get(current,32))
                        if match=='same-year-pro-bowl':
                            match='pro-bowl'
                elif (getattr(self,'resuming',False) and current in SIMULATE_HUBS
                        and self.s.get('armed')==current and expected==(SIMULATE_HUBS[current],)
                        and self.s.get('simulate_resume_key')!=retry_key):
                    match,frame=self.stable((*expected,current),timeout=20)
                    if match==current:
                        # The unchanged hub proves the reversible menu did not open.
                        # Never run or retry the simulation itself from this branch.
                        self.s['simulate_resume_key']=retry_key
                        self.click(self.refs[current].button,lambda f:self.known(f,current),current)
                        match,frame=self.stable(expected,WAITS.get(current,32))
                elif (current=='post-ready' and getattr(self,'resuming',False)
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
                    self.s.update(year=self.s['year']+1,flagged=False,owner_notices=[],staff_signatures=[],roster_signatures=[])
                observed_at=time.monotonic()
                self.s.update(cursor=match,step='route',armed=None,saved=None)
                self.persist()
                handoff=(match,observed_at)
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
            # The preceding stable() already checked this screen three
            # times. Do not wait for another identical streak immediately.
            # click() still validates a fresh frame and window before input.
            continuous=(recent is not None and recent[0]==current
                        and current not in RECHECK_ROUTE
                        and time.monotonic()-recent[1]<=ROUTE_HANDOFF_MAX_AGE)
            # The preseason hub may settle before the queued contract appears.
            # Keep the exact TV form eligible until we actually open Simulate.
            screens=('tv-contract',current) if current=='preseason-hub' else (current,)
            if (current=='advance-to-regular' and self.s.get('armed') is None
                    and getattr(self,'resuming',False) and wanted==('regular-hub',)):
                # An unarmed saved route can still have missed the native
                # confirmation after simulation. Accept only exact same-year
                # regular Week 1; leave the usual Reg checkpoint path intact.
                screens=('same-year-regular-week-one',current)
            ready=None if continuous else self.stable(screens)
            if current=='advance-to-regular' and ready and ready[0]=='same-year-regular-week-one':
                self.s.update(cursor='regular-hub',step='route',armed=None,saved=None)
                self.persist()
                continue
            if current=='preseason-hub' and ready[0]=='tv-contract':
                self.s.update(cursor='tv-contract',step='route',armed=None,saved=None)
                self.persist()
                continue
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
                    # If the queued dialog appeared after the stable hub check,
                    # the failed pre-press sent nothing. Re-route only if verified.
                    if current=='preseason-hub' and self.last is not None and self.known(self.last,'tv-contract'):
                        continue
                raise
            except (OSError,ValueError):
                if not self.s.get('armed'):
                    self.s.update(step='route')
                    self.persist()
                raise
        self.drain_archive(wait=True)
        self.paired_parity_gate()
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
        self.write_performance()
        print(f'Complete. Checkpoints: {self.output}',flush=True)

    def pause(self,error):
        serial=uuid.uuid4().hex[:8]
        frame_info={}
        if self.last is not None:
            target=self.run/'Last Pause.png'
            evidence=self.run/f'Pause-{serial}.png'
            sim.need(target.resolve()==target,'Pause screenshot path was redirected')
            temporary=self.run/(f'.pause-{serial}.tmp')
            data=png(self.last)
            try:
                sim.publish(evidence,data)
                sim.publish(temporary,data)
                os.replace(temporary,target)
            finally:
                temporary.unlink(missing_ok=True)
            frame_info={'screenshot':evidence.name,'screenshot_sha256':sim.sha(data)}
            images=[p for p in self.run.glob('Pause-*.png')
                    if re.fullmatch(r'Pause-[0-9a-f]{8}\.png',p.name)
                    and p.is_file() and p.resolve()==p and p!=evidence]
            for old in sorted(images,key=lambda p:p.stat().st_mtime_ns,
                              reverse=True)[PAUSE_IMAGE_LIMIT-1:]:
                try:
                    old.unlink()
                except OSError as exc:
                    print(f'Simulator pause cleanup deferred: {exc}',flush=True)
        if hasattr(self,'performance'):
            self.performance['pauses']+=1
        self.write_performance()
        sim.record(self.run/(f'pause-{serial}.json'),
                   {'reason':str(error),'state':self.s,
                    'last_dispatched_input':getattr(self,'last_dispatched_action',None),
                    'action_check':getattr(self,'last_action_check',{}),
                    'screen_check':getattr(self,'last_screen_check',{}),
                    'filename_ocr':getattr(getattr(self,'ocr',None),'filename_ocr',{}),
                    **frame_info})
        print(f'Paused: {error}',flush=True)


class UnmatchedCurrentFile(ValueError):
    """The OCR text has no exact disk counterpart; try another rendering."""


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
    if not matches:
        raise UnmatchedCurrentFile(f'Current File read as {shown_name!r}, which does not match a saved franchise.')
    sim.need(len(matches)==1,'Current File matches more than one saved franchise. Use Save As with a distinct name.')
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


def current_seed_on_frame(save_dir,ocr,frame):
    matches=set()
    problem=None
    for name in ocr.current_names(frame):
        try:
            matches.add(resolve_seed(save_dir,name))
        except UnmatchedCurrentFile as exc:
            problem=exc
    sim.need(len(matches)<=1,'Current File OCR matched two different saves; no Save click was sent')
    return next(iter(matches),None),problem


def verify_current_seed(save_dir,requested,ocr,frame,fresh):
    # An unreadable frame can settle without changing the selected file.
    # Require two reads of the same unique disk file, never guess by mtime.
    confirmed=None
    problem=None
    for attempt in range(5):
        if attempt:
            frame=fresh()
        seen,frame_problem=current_seed_on_frame(save_dir,ocr,frame)
        if seen is None:
            problem=frame_problem or problem
            continue
        sim.need(requested is None or requested.casefold()==seen.stem.casefold(),
                 'The open franchise does not match the optional --slot override')
        if confirmed is not None:
            sim.need(seen==confirmed,'Current File changed during detection')
            return seen
        confirmed=seen
    raise Wait('Could not verify Current File twice; no Save click was sent. '
               + (str(problem) if problem else 'Try again with the saved franchise open.'))


def initial(game,run,args,ocr):
    refs=rules()
    pins=sim.build_pins(game)
    runtime=sim.runtime_pins(game)
    source=sim.source_revision(HERE.parents[2])
    ref_pin=reference_pin()
    print('Looking for the open Madden franchise at Training Camp (25 seconds).',flush=True)
    discovery=SeedDiscovery(game,ocr,refs)
    discovery.acquire_start()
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
         'runtime_pins':runtime,'source_revision':source,
         'save_mode':'overwrite-current','checkpoint_only':True,'overwrite_pin':sim.sha(sim.stable_read(OVERWRITE)),
         'display_base':args.base_year,'first_year':first_year,'options':facts['options_raw'],
         'reference_pin':ref_pin,'detail':args.detail,'seasons':seasons,
         'finish_offseason':not args.stop_before_final_offseason,'franchise_sim_storage':True,
         'archive_root':str(game.parent/'FranchiseSim')}
    # Pin the companion at the initial manually saved Training Camp. A
    # replacement DLL must never start a run with an absent companion.
    replacement=(game/'MaddenMods.dll').is_file() and 'replacement-progression'.encode('utf-16le') in (game/'MaddenMods.dll').read_bytes()
    version=getattr(args,'progression_ledger_version',None)
    if getattr(args,'_paired_context',None):
        planned=args._paired_context[0]['seed']['ledger_version']
        sim.need(version is None or version==planned,'Explicit ledger version disagrees with paired seed')
        version=planned
    version=wire.live_runtime_version(game,version)
    ledger=read_progression_ledger(slot,data,required=replacement,version=version)
    if ledger is not None:
        cfg['progression_ledger_version']=ledger[:7].decode('ascii')
    # Paired experiments bind the exact live seed, runtime and route.
    # Ordinary launches retain existing behavior.
    if getattr(args,'_paired_context',None):
        from paired_experiment import guard_cfg
        plan,path,arm=args._paired_context
        if plan.get('before_market'):
            cfg['paired_before_market']=True
        cfg['paired_experiment']=guard_cfg(cfg,plan,path,arm)
        branch=plan['arms'][arm]
        if arm=='challenger' and plan['mode']=='parent/challenger' and branch['calibration'] in (70,71):
            cfg['paired_parity']={k:branch[k] for k in ('calibration','bridge','offline_sha256')}
            cfg['paired_parity'].update(seed_path=str(path.parent/arm/'Saved'/(branch['slot']+'.fra')),
                                        ledger_path=str(path.parent/arm/'Progression'/(branch['slot']+('.progression' if plan['seed']['ledger_version']=='NPRT003' else '.fra.progression'))))
        sim.need(ledger is not None and sim.sha(ledger)==plan['seed']['ledger_sha256'],
                 'The paired seed companion changed during discovery')
    if getattr(args,'fresh_trial71_gate',None):
        folder=args.fresh_trial71_gate.resolve()
        sim.need(folder.is_relative_to(PROJECT) and not folder.is_relative_to(game),'Fresh diagnostic folder must be outside install')
        install=sim.jsonread(folder/'Installation.json')
        opening=sim.jsonread(folder/'OpeningSeed.json')
        from paired_experiment import hash_file
        bridge=folder.parent/'OfflineModel.dll'
        sim.need(install['calibration']==71 and install['run']==run.name and
                 args.slot.casefold()==opening['slot'].casefold() and
                 (first_year,seasons,args.base_year,args.detail,args.stop_before_final_offseason)==(0,15,2026,'reg-post',True),
                 'Fresh Trial71 diagnostic route mismatch')
        sim.need(all(hash_file(game/rel)==digest for rel,digest in (install['installed']|install['unchanged_database']).items()),
                 'Fresh Trial71 runtime pin mismatch')
        seed=folder/'OpeningCamp.fra'
        comp=folder/'OpeningCamp.fra.progression'
        sim.need(opening['management_cpu_six'] and ledger is not None and
                 hash_file(seed)==opening['seed_sha256']==sim.sha(data) and
                 hash_file(comp)==opening['ledger_sha256']==sim.sha(ledger) and
                 hash_file(bridge)==install['offline'],
                 'Fresh Trial71 opening pair or bridge pin mismatch')
        cfg['fresh_trial71_gate']=True
        cfg['paired_parity']={'calibration':71,'bridge':str(bridge),'offline_sha256':install['offline'],
                              'seed_path':str(seed),'ledger_path':str(comp),'keys':['Reg2026','Post2026','Camp2027']}
    run.mkdir()

    output=sim.archive_directory(run,cfg,create=True)
    sim.record(run/'run.json',cfg)
    # Close the seed discovery form without saving or archiving the opening Camp.
    return cfg,{'cursor':'camp','step':'save-done','save':'Camp','year':first_year,
                'armed':None,'working_sha':sim.sha(data),'seed_archived':True,
                'target': route.absolute_target(discovery.owner)}


def latest_unpaired_run(root):
    # A descriptive Run-* name need not sort by chronological order. Paired
    # runs can only be resumed with explicit original plan and arm; do not
    # let an old paused paired journal hijack the ordinary Resume menu.
    candidates=[]
    for folder in root.glob('Run-*'):
        state_path=folder/'state.json'
        cfg_path=folder/'run.json'
        if (folder.resolve()!=folder or not state_path.is_file() or not cfg_path.is_file()
                or state_path.resolve()!=state_path or cfg_path.resolve()!=cfg_path):
            continue
        if sim.jsonread(state_path)['step']=='complete' or sim.jsonread(cfg_path).get('paired_experiment'):
            continue
        candidates.append((state_path.stat().st_mtime_ns,folder.name,folder))
    sim.need(bool(candidates),'There is no unfinished ordinary run to resume; paired runs require their original plan and arm')
    return max(candidates)[2]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,default=PROJECT/'MaddenNext27')
    p.add_argument('--slot',help='Optional: require this exact seed name after auto-detection')
    p.add_argument('--seasons',type=int,help='By default, run the remaining career seasons')
    p.add_argument('--base-year',type=int,default=2026)
    p.add_argument('--detail',choices=['all','selected','off','lean','reg-post'],default='selected',
                   help='lean: save Camp, Reg and Post; reg-post: save Reg and Post only')
    p.add_argument('--stop-before-final-offseason',action='store_true')
    p.add_argument('--run',type=Path)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--paired-plan',type=Path,help='Optional verified matched-state experiment manifest')
    p.add_argument('--paired-arm',choices=['parent','challenger'])
    p.add_argument('--fresh-trial71-gate',type=Path,help='Pinned fresh Trial71 diagnostic (first Reg/Post and annual rollover)')
    p.add_argument('--progression-ledger-version',choices=['NPRT001','NPRT002','NPRT003'],help='Exact live writer wire version; normally resolved from approved runtime pin')
    p.add_argument('--check-refs',action='store_true')
    p.add_argument('--focus-check',action='store_true',help='Focus and capture Madden without sending game input')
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
        if args.paired_plan or args.paired_arm:
            sim.need(args.paired_plan and args.paired_arm and args.run and
                     not (args.focus_check or args.summarize or args.check_refs),
                     'Paired runs require an exact plan, arm and run path')
            import paired_experiment as paired
            plan,path=paired.guard_live(args.paired_plan,args.paired_arm,fresh=not args.resume)
            branch=plan['arms'][args.paired_arm]
            sim.need(game==Path(plan['game']) and args.run.resolve()==paired.RUNS/branch['run'],
                     'Unexpected paired game or run path')
            if not args.resume:
                sim.need((args.slot,args.seasons,args.detail,args.base_year,args.stop_before_final_offseason)==
                         (branch['slot'],2,plan['detail'],plan['display_base'],True),
                         'Paired launch options do not match the plan')
            args._paired_context=(plan,path,args.paired_arm)
        if args.focus_check:
            window=probe.Window(game)
            target=window.prepare()
            frame=window.sample(target)
            with OCR() as ocr:
                d=SeedDiscovery(game,ocr,rules())
                d.w=window;d.owner=target
                hits=[name for name in ('camp','file-screen') if d.known(frame,name)]
                stage=d.ocr_text(frame,(1440,411,1930,450))
                match=re.fullmatch(r'([0-9]{4})(?:PRESEASON|SEASON)(?:WEEK[0-9]{1,2}|WILDCARD|SUPERBOWL|PROBOWL)',stage)
                d.cfg={'display_base':args.base_year};d.s['year']=int(match[1])-args.base_year if match else -1
                hits.extend(name for name in ('preseason-hub','regular-hub','wild-card',
                            'super-bowl','pro-bowl','owner-hub') if d.known(frame,name))
            print(f'Madden focus and client geometry: {target[2]}, normalized {frame.size}. '
                  f'Verified franchise screen: {hits if hits else "none (rendering/route not verified)"}; no game input sent.',flush=True)
            return 0
        root=REFS/'Runs'
        sim.need(root.resolve()==root,'Runs directory is redirected')
        root.mkdir(exist_ok=True)
        if args.summarize:
            archive_roots=[p for p in (game.parent/'FranchiseSim',game/'Saves'/'FranchiseSim')
                           if p.is_dir() and p.resolve()==p]
            sim.need(bool(archive_roots),'No FranchiseSim output folder found')
            choices=sorted([p for archive_root in archive_roots for p in archive_root.glob('Run-*')
                            if p.resolve()==p and p.is_dir() and any(p.glob('*.fra'))],
                           key=lambda p:(p.name,p.parent==game.parent/'FranchiseSim'),reverse=True)
            folder=(args.run.resolve() if args.run else (choices[0] if choices else None))
            sim.need(folder is not None and folder.parent in archive_roots and folder.is_dir(),
                     'Select a saved FranchiseSim run')
            run_config=root/folder.name/'run.json'
            base=sim.jsonread(run_config)['display_base'] if run_config.is_file() else args.base_year
            report,seasons,count=annual_finance.write_report(folder,base,audit)
            print(f'Wrote {report} ({seasons} seasons, {count} checkpoints).')
            return
        if args.resume and args.run is None:
            args.run=latest_unpaired_run(root)
        run=(args.run or root/(time.strftime('Run-%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:6])).resolve()
        sim.need(run.parent==root,'Use a run directly under the simulator Runs directory')
        if args.resume:
            cfg=sim.jsonread(run/'run.json')
            state=sim.jsonread(run/'state.json')
            sim.need(not cfg.get('paired_experiment') or getattr(args,'_paired_context',None),
                     'Paired resume requires its original plan and arm')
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
            if 'runtime_pins' in cfg:
                sim.need(sim.runtime_pins(game)==cfg['runtime_pins'],'Madden runtime or configuration changed')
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
                    paired_args = (' --paired-plan "'+str(args._paired_context[1])+
                                   '" --paired-arm "'+args._paired_context[2]+'"'
                                   if getattr(args,'_paired_context',None) else '')
                    sim.publish(run/'Resume This Run.cmd',(
                        '@echo off\r\n"' + sys.executable + '" -B "' + str(HERE/'full_simulator.py')
                        + '" --game "' + str(game) + '" --run "%~dp0." --resume' + paired_args + '\r\npause\r\n'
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
                          else 'Refocusing the same Madden window without changing screens.',flush=True)
                    if args.resume:
                        d.acquire_start()
                    else:
                        # SeedDiscovery already acquired it; refuse a different
                        # game or changed viewport before the first route action.
                        d.frame(25)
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
