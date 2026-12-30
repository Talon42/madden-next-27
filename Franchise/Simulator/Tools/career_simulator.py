"""Maintained launcher adapter: exact native year-30 terminal save only.

The frozen full_simulator.py driver handles every normal screen, session,
checkpoint, and resume. This adapter never presses End Franchise; it handles
the native 30-year Congratulations -> Save Current Franchise -> Main Menu
handoff, not an ordinary postseason or an arbitrary save dialog.
"""
from pathlib import Path
import hashlib
import os
import uuid
import sys
import time
import full_simulator as full


NOTICE_TEXT='CONGRATULATIONSYOUHAVECOMPLETED30YEARSOFAFRANCHISECONTINUE'
SAVE_TEXT='SAVEFRANCHISESAVETHECURRENTFRANCHISEANYSAVEDGAMESWILLBEOVERWRITTENYESNOCANCEL'
CONTINUE=(1024,655)
SAVE_YES=(1024,569)
STAGE='native_terminal_pending'


class NativeTerminalNotice(Exception):
    pass


def _text(ocr,frame,box):
    return full.compact(' '.join(x['text'] for x in ocr.read(frame,box,3)))


def _red_strip(frame,y,xs):
    if frame.size!=full.probe.SIZE:
        return False
    rgb=frame if frame.mode=='RGB' else frame.convert('RGB')
    return all((lambda c: c[0]>=45 and c[0]>=c[1]+30 and c[0]>=c[2]+30)(rgb.getpixel((x,y))) for x in xs)


def native_notice(ocr,frame,display_year):
    return (_red_strip(frame,402,(650,800,1250,1410))
            and _text(ocr,frame,(620,380,1440,730))==NOTICE_TEXT
            and _text(ocr,frame,(880,635,1170,680))=='CONTINUE'
            and _text(ocr,frame,(345,202,565,250))=='PROBOWL'
            and _text(ocr,frame,(1440,411,1930,450))==f'{display_year}SEASONPROBOWL'
            and _text(ocr,frame,(1390,1055,1800,1104))=='ENDFRANCHISE')


def native_save_prompt(ocr,frame):
    # This modal hides the left edge of the underlying season-year label.
    # It is only usable after a verified exact-year native notice was armed.
    return (_red_strip(frame,317,(510,715,1350,1540))
            and _text(ocr,frame,(485,290,1560,775))==SAVE_TEXT
            and _text(ocr,frame,(900,548,1148,592))=='YES'
            and _text(ocr,frame,(900,635,1148,679))=='NO'
            and _text(ocr,frame,(900,720,1148,765))=='CANCEL'
            and _text(ocr,frame,(345,202,565,250))=='PROBOWL'
            and _text(ocr,frame,(1390,1055,1800,1104))=='ENDFRANCHISE')


def eligible(cfg):
    return (cfg.get('detail') in ('reg-post','all') and not cfg.get('finish_offseason')
            and cfg.get('first_year',-1)+cfg.get('seasons',0)==30
            and cfg.get('save_mode')=='overwrite-current')


class CareerDriver(full.Driver):
    def persist(self):
        super().persist()
        # New 30-year runs must also Resume This Run through this adapter.
        # Do not change generated commands for any other mode or completed history.
        if eligible(self.cfg) and not getattr(self,'_terminal_resume_bound',False):
            path=self.run/'Resume This Run.cmd'
            legacy=str(Path(full.__file__).resolve()).encode('ascii')
            new=str(Path(__file__).resolve()).encode('ascii')
            if path.is_file():
                raw=full.sim.stable_read(path)
                if raw.count(legacy)==1:
                    # Existing generated command requires an atomic replace,
                    # not the archive publisher (which refuses overwrite).
                    temp=path.with_name('.resume-'+uuid.uuid4().hex+'.tmp')
                    updated=raw.replace(legacy,new)
                    try:
                        with temp.open('xb') as out:
                            out.write(updated)
                            out.flush()
                            os.fsync(out.fileno())
                        full.sim.need(full.sim.stable_read(path)==raw and
                                      temp.read_bytes()==updated,'Resume command changed')
                        os.replace(temp,path)
                    finally:
                        temp.unlink(missing_ok=True)
                else:
                    full.sim.need(raw.count(new)==1,'Unexpected resume command; no native terminal action')
                self._terminal_resume_bound=True

    def _terminal_entry(self):
        s=self.s
        return (eligible(self.cfg) and s.get('year')==29
                and s.get('step')=='waiting' and s.get('cursor')=='pro-bowl-sim-menu'
                and s.get('armed')=='pro-bowl-sim-menu' and s.get('expected')==['post-no']
                and not s.get(STAGE))

    def known(self,frame,name):
        if name=='post-no' and self._terminal_entry():
            if native_notice(self.ocr,frame,self.cfg['display_base']+29):
                # Never mislabel the notice as a normal No prompt.
                raise NativeTerminalNotice()
            if native_save_prompt(self.ocr,frame):
                raise full.Wait('Native terminal Save dialog lacks verified Continue receipt; no input sent.')
        return super().known(frame,name)

    def _prior_pair(self,receipt=None):
        label=f'Reg{self.cfg["display_base"]+29}'
        source=self.save_dir/(self.cfg['slot']+'.fra')
        digest=self.s.get('checkpoint_hashes',{}).get(label)
        full.sim.need(digest and self.s.get('working_sha')==digest,
                      'No verified preceding final regular-season slot')
        archived=self.output/(label+'.fra')
        raw=full.sim.stable_read(archived)
        full.sim.need(full.sim.sha(raw)==digest,'Final regular-season archive changed')
        full.sim.need(full.audit(raw,'Reg',29)['options_raw']==self.cfg['options'],
                      'Final regular-season franchise options changed')
        version=self.cfg.get('progression_ledger_version')
        pin=version.encode('ascii')+b'\0' if version else None
        archived_ledger=full.read_progression_ledger(archived,raw,required=bool(version),version=pin)
        full.sim.need(not self.s.get('pending_archive'),'Previous checkpoint copy remains pending')
        # Same native window/process as the already verified current slot.
        full.sim.need(self.owner is not None and self.s.get('target')
                      and list(self.owner[:2])==list(self.s['target'][:2]),
                      'Native terminal must retain exact game window and process')
        if receipt:
            full.sim.need(receipt['slot']==self.cfg['slot'] and receipt['prior_sha']==digest
                          and receipt['year']==29 and receipt['owner']==list(self.owner[:2]),
                          'Native terminal receipt no longer identifies this slot/process')
        return source,digest,pin,archived_ledger

    def _prior_unchanged(self,receipt=None):
        source,digest,pin,archived_ledger=self._prior_pair(receipt)
        fp,raw=full.slot_fingerprint(source)
        full.sim.need(fp[2]==digest,'Current slot changed before terminal save')
        ledger=full.read_progression_ledger(source,raw,required=bool(pin),version=pin)
        full.sim.need(ledger==archived_ledger,'Current slot companion changed before terminal save')
        return source,digest

    def _evidence(self,name,frame):
        path=self.run/(name+'.png')
        full.sim.need(path.resolve()==path,'Terminal evidence path redirected')
        if not path.exists():
            frame.save(path)
        return {'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

    def _wait_prompt(self,timeout=25):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            frame=self.frame(5)
            if native_save_prompt(self.ocr,frame):
                return frame
            time.sleep(.15)
        raise full.Wait('Native Continue was armed; expected exact final save dialog not verified. No action retried.')

    def _finalize(self,rec):
        source,digest,pin,_=self._prior_pair(rec)
        end=time.monotonic()+45
        raw=None
        while time.monotonic()<end:
            try:
                fp,candidate=full.slot_fingerprint(source)
                if fp[2]!=digest:
                    facts=full.audit(candidate,'Post',29)
                    full.sim.need(facts['options_raw']==self.cfg['options'],
                                  'Native final save options changed')
                    full.read_progression_ledger(source,candidate,required=bool(pin),version=pin)
                    raw=candidate
                    break
            except OSError:
                pass
            time.sleep(.2)
        if raw is None:
            raise full.Wait('Native final save may have been dispatched; no verified Post save appeared. Save will not be retried.')
        # No more game input even if the native save already returned to Main Menu.
        self.s['cursor']='native-terminal-save'
        final=self.archive(source,'Post',data=raw)
        self.paired_parity_gate()
        primary={kb+str(self.cfg['display_base']+y)
                 for y in range(self.cfg['first_year'],30) for kb in ('Reg','Post')}
        full.sim.need(primary.issubset(self.s.get('checkpoint_hashes',{})),
                      'Required final career checkpoints missing; not marking complete')
        rec.update(stage='complete',final_sha=final,final_phase=full.phase(raw))
        self.s.update(step='complete',armed=None,expected=None,saved='native-terminal-save',
                      save=None,working_sha=final,save_sha=final)
        self.persist()
        self.write_performance()
        print(f'Complete. Native year-30 Post saved: {self.output}',flush=True)

    def _terminal_finish(self):
        full.sim.need(eligible(self.cfg) and self.s.get('year')==29,
                      'Not an eligible native year-30 terminal route')
        rec=self.s.get(STAGE)
        if rec is None:
            full.sim.need(self._terminal_entry(),'Unverified terminal entry')
            frame=self.frame(5)
            full.sim.need(native_notice(self.ocr,frame,self.cfg['display_base']+29),
                          'Exact native 30-year completion notice not verified')
            _,digest=self._prior_unchanged()
            rec={'stage':'continue-armed','slot':self.cfg['slot'],'prior_sha':digest,
                 'year':29,'owner':list(self.owner[:2]),'notice':self._evidence('NativeTerminalNotice',frame)}
            self.s[STAGE]=rec
            self.persist()
            self.click(CONTINUE,lambda f:native_notice(self.ocr,f,self.cfg['display_base']+29)
                       and bool(self._prior_unchanged(rec)),'native terminal Continue')
        if rec['stage']=='continue-armed':
            # On resume only the proved successor is legal; never repeat Continue.
            frame=self._wait_prompt()
            self._prior_unchanged(rec)
            rec.update(stage='save-armed',save_prompt=self._evidence('NativeTerminalSavePrompt',frame))
            # Legacy resume preflight treats save-written as pending data and
            # permits a changed slot only in that guarded transaction.
            self.s['step']='save-written'
            self.persist()
            self.click(SAVE_YES,lambda f:native_save_prompt(self.ocr,f)
                       and bool(self._prior_unchanged(rec)),'native terminal Save Yes')
        full.sim.need(rec['stage']=='save-armed','Unexpected native terminal stage')
        self._finalize(rec)

    def loop(self):
        if self.s.get(STAGE):
            return self._terminal_finish()
        try:
            return super().loop()
        except NativeTerminalNotice:
            return self._terminal_finish()


if __name__=='__main__':
    full.Driver=CareerDriver
    sys.exit(full.main())

