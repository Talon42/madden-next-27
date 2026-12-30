from pathlib import Path
import sys
from unittest import TestCase, mock, skipUnless
import tempfile
from PIL import Image
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Tools'))
import full_simulator as full
import career_simulator as career
recorded=root/'Run Data'/'Runs'/'Run-20261224-120000-Trial71-Native30'


def driver():
    d=career.CareerDriver.__new__(career.CareerDriver)
    d.cfg={'detail':'reg-post','finish_offseason':False,'first_year':0,'seasons':30,
           'save_mode':'overwrite-current','slot':'Disposable','display_base':2026}
    d.s={'year':29,'step':'waiting','cursor':'pro-bowl-sim-menu','armed':'pro-bowl-sim-menu',
         'expected':['post-no'],'working_sha':'reg','checkpoint_hashes':{'Reg2055':'reg'}}
    d.owner=(100,200,(0,0,800,600))
    d.ocr=mock.Mock()
    d.persist=mock.Mock()
    d.frame=mock.Mock(return_value=object())
    d.click=mock.Mock()
    d._prior_unchanged=mock.Mock(return_value=(Path('Disposable.fra'),'reg'))
    d._evidence=mock.Mock(return_value={'file':'evidence.png','sha256':'abc'})
    d._wait_prompt=mock.Mock(return_value=object())
    d._finalize=mock.Mock()
    return d


class NativeTerminalTest(TestCase):
    def test_only_final_reg_post_remaining_career_is_eligible(self):
        d=driver()
        self.assertTrue(career.eligible(d.cfg))
        self.assertTrue(d._terminal_entry())
        self.assertTrue(career.eligible(dict(d.cfg,detail='all')))
        self.assertFalse(career.eligible(dict(d.cfg,detail='all',seasons=15)))
        for change in [{'seasons':15},{'detail':'lean'},{'finish_offseason':True},{'save_mode':'scratch'}]:
            self.assertFalse(career.eligible(dict(d.cfg,**change)))
        d.cfg.update(first_year=15,seasons=15)
        self.assertTrue(career.eligible(d.cfg))
        d.s['year']=28
        self.assertFalse(d._terminal_entry())

    def test_native_notice_then_save_have_durable_arm_before_each_press(self):
        d=driver()
        presses=[]
        def click(xy,predicate,name):
            presses.append((xy,d.s[career.STAGE]['stage'],d.s['step']))
        d.click.side_effect=click
        with mock.patch.object(career,'native_notice',return_value=True):
            d._terminal_finish()
        self.assertEqual(presses,[(career.CONTINUE,'continue-armed','waiting'),
                                 (career.SAVE_YES,'save-armed','save-written')])
        self.assertEqual(d.s[career.STAGE]['slot'],'Disposable')
        self.assertEqual(d.s[career.STAGE]['prior_sha'],'reg')
        d._finalize.assert_called_once()

    def test_resume_continue_waits_for_successor_not_repeating_continue(self):
        d=driver()
        d.s[career.STAGE]={'stage':'continue-armed','slot':'Disposable','prior_sha':'reg','year':29,
                          'owner':[100,200]}
        d._terminal_finish()
        self.assertEqual(d.click.call_count,1)
        self.assertEqual(d.click.call_args.args[0],career.SAVE_YES)
        d._finalize.assert_called_once()

    def test_ambiguous_continue_resume_never_clicks(self):
        d=driver(); d.s[career.STAGE]={'stage':'continue-armed'}
        d._wait_prompt.side_effect=full.Wait('uncertain')
        with self.assertRaises(full.Wait):
            d._terminal_finish()
        d.click.assert_not_called();d._finalize.assert_not_called()

    def test_resume_save_armed_reads_disk_only_no_second_save(self):
        d=driver(); d.s[career.STAGE]={'stage':'save-armed'}
        d.s['step']='save-written'
        d._terminal_finish()
        d.click.assert_not_called();d._wait_prompt.assert_not_called()
        d._finalize.assert_called_once()

    def test_wrong_notice_keeps_input_unarmed_and_never_clicks(self):
        d=driver()
        with mock.patch.object(career,'native_notice',return_value=False):
            with self.assertRaises(ValueError):
                d._terminal_finish()
        d.click.assert_not_called()
        self.assertNotIn(career.STAGE,d.s)

    def test_terminal_save_without_continue_evidence_refuses_legacy_no(self):
        d=driver()
        with mock.patch.object(career,'native_notice',return_value=False),mock.patch.object(career,'native_save_prompt',return_value=True):
            with self.assertRaises(full.Wait):
                d.known(object(),'post-no')
        d.click.assert_not_called()

    def test_verified_reg_pair_changes_before_save_rejected(self):
        d=driver()
        d._prior_pair=mock.Mock(return_value=(Path('Disposable.fra'),'reg',b'NPRT002\0',b'ledger'))
        with mock.patch.object(full,'slot_fingerprint',return_value=((1,2,'other'),b'raw')):
            with self.assertRaises(ValueError):
                career.CareerDriver._prior_unchanged(d)
        with mock.patch.object(full,'slot_fingerprint',return_value=((1,2,'reg'),b'raw')),mock.patch.object(full,'read_progression_ledger',return_value=b'other'):
            with self.assertRaises(ValueError):
                career.CareerDriver._prior_unchanged(d)

    def test_resume_command_is_bound_only_for_eligible_run(self):
        temp=root/'Build Output'/'30-year Reg Post Menu Change'
        with tempfile.TemporaryDirectory(dir=temp) as td:
            run=Path(td);cmd=run/'Resume This Run.cmd'
            legacy=str(Path(full.__file__).resolve()); wrapper=str(Path(career.__file__).resolve())
            raw=f'@echo off\r\n"python.exe" -B "{legacy}" --run "%~dp0." --resume\r\n'.encode('ascii')
            cmd.write_bytes(raw)
            d=driver();d.run=run
            with mock.patch.object(full.Driver,'persist'):
                career.CareerDriver.persist(d)
            self.assertIn(wrapper.encode('ascii'),cmd.read_bytes())
            self.assertNotIn(legacy.encode('ascii'),cmd.read_bytes())
            d.cfg['seasons']=15; d._terminal_resume_bound=False
            cmd.write_bytes(raw)
            with mock.patch.object(full.Driver,'persist'):
                career.CareerDriver.persist(d)
            self.assertEqual(cmd.read_bytes(),raw)

    def test_native_finalization_archives_post_and_never_advances(self):
        d=driver();d.cfg['options']={'OOWN':1};d.output=Path('NothingWritten')
        rec={'stage':'save-armed'}
        d.s['checkpoint_hashes']={label+str(y):'hash' for y in range(2026,2056)
                                  for label in ('Reg','Post') if (label,y)!=('Post',2055)}
        d.s['checkpoint_hashes']['Reg2055']='reg'
        d._prior_pair=mock.Mock(return_value=(Path('Disposable.fra'),'reg',b'NPRT002\0',b'ledger'))
        def archive(slot,label,data):
            self.assertEqual(label,'Post');self.assertEqual(data,b'new')
            d.s['checkpoint_hashes']['Post2055']='post'
            return 'post'
        d.archive=mock.Mock(side_effect=archive);d.paired_parity_gate=mock.Mock();d.write_performance=mock.Mock()
        with mock.patch.object(full,'slot_fingerprint',return_value=((1,2,'post'),b'new')),mock.patch.object(full,'audit',return_value={'options_raw':d.cfg['options']}),mock.patch.object(full,'read_progression_ledger',return_value=b'ledger'),mock.patch.object(full,'phase',return_value={'SEYR':29}):
            career.CareerDriver._finalize(d,rec)
        self.assertEqual(d.s['step'],'complete')
        self.assertEqual(d.s['working_sha'],'post')
        self.assertEqual(len(d.s['checkpoint_hashes']),60)
        d.click.assert_not_called()

    @skipUnless((recorded/'NativeThirtyYearsCompleted2055.png').is_file(),'requires observed year-30 screen fixture')
    def test_observed_native_dialogs_exact_ocr_and_wrong_year_negative(self):
        notice=Image.open(recorded/'NativeThirtyYearsCompleted2055.png')
        save=Image.open(recorded/'NativeFinalSavePrompt2055.png')
        main=Image.open(recorded/'NativeFinalSaveResult2055.png')
        with full.OCR() as o:
            self.assertTrue(career.native_notice(o,notice,2055))
            self.assertFalse(career.native_notice(o,notice,2054))
            self.assertFalse(career.native_notice(o,save,2055))
            self.assertTrue(career.native_save_prompt(o,save))
            self.assertFalse(career.native_save_prompt(o,notice))
            self.assertFalse(career.native_save_prompt(o,main))

