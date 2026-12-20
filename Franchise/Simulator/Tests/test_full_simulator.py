from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

from io import BytesIO
from pathlib import Path
from unittest import TestCase, mock
from PIL import Image
import full_simulator as full


class RouteTest(TestCase):
    def test_foreground_tv_contract_blocks_preseason_hub_and_save(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        tv=d.refs['tv-contract'].image
        self.assertTrue(d.known(tv,'tv-contract'))
        self.assertFalse(d.known(tv,'preseason-hub'))
        self.assertFalse(d.known(tv,'file-ready:preseason-hub'))
        hub=d.refs['preseason-hub'].image
        self.assertTrue(d.known(hub,'preseason-hub'))
        self.assertFalse(d.known(hub,'tv-contract'))
        # Reproduce the overlapping background anchors from the live stall.
        d.refs['preseason-hub']=mock.Mock()
        d.refs['preseason-hub'].matches.return_value=True
        self.assertTrue(d.known(tv,'tv-contract'))
        self.assertFalse(d.known(tv,'preseason-hub'))

    def test_year_and_offseason_split(self):
        for mode in (True, False):
            graph = full.timeline(mode, False)
            self.assertEqual(graph['pro-bowl-sim-menu'], ('post-no',))
            self.assertEqual(graph['post-no'], ('post-ready',))
            self.assertEqual(graph['post-ready'], ('confirm-owner-entry',))
            self.assertEqual(graph['confirm-offseason'],
                             ('schedule-before-rfa',) if mode else ('offseason-hub',))
            self.assertEqual(graph['confirm-start-season'], ('camp',))
            for nexts in graph.values():
                self.assertTrue(set(nexts).issubset(graph))
        graph = full.timeline(True, False)
        self.assertEqual(graph['depth-chart'], ('schedule-fa-complete',))
        self.assertEqual(full.AT['schedule-fa-complete'], 'AfterFA')
        self.assertEqual(graph['confirm-new-season-after-fa'], ('camp',))
        self.assertEqual(full.timeline(True, True)['post-ready'], ())

    def test_audit_uses_real_year_and_schedule(self):
        saved = full.PROJECT/'MaddenNext27'/'Saves'/'Saved'
        cases = [('CampProbe','Camp'), ('CampAutoPre','Pre'), ('CampAutoReg','Reg'),
                 ('CampAutoEnd','Post'), ('CampAutoNext','Camp')]
        for name, label in cases:
            path=saved/(name+'.fra')
            if not path.exists():
                self.skipTest('Local integration saves were removed')
            data=path.read_bytes()
            raw=full.phase(data)['SEYR']
            with self.subTest(name=name):
                self.assertEqual(full.audit(data,label,raw)['year'],raw)
                with self.assertRaises(ValueError):
                    full.audit(data,label,raw+1)
        with self.assertRaises(ValueError):
            full.audit(data,'AfterFA',raw)

    def test_transitions_require_different_screens(self):
        refs=full.rules()
        edges=full.timeline(True,False)
        for start,endings in edges.items():
            if start not in refs:
                continue
            for end in endings:
                if end not in refs:
                    continue
                with self.subTest(start=start,end=end):
                    self.assertFalse(refs[end].matches(refs[start].image))
        before=refs['schedule-fa-open']
        after=refs['schedule-fa-complete']
        self.assertFalse(before.matches(after.image))
        self.assertFalse(after.matches(before.image))

    def test_foreground_and_resume_policy(self):
        self.assertEqual(full.route.FOCUS_GRACE,30)
        # The final name must consist only of ASCII letters and must vary
        # by phase and year so no Overwrite dialog needs to be accepted.
        d=full.Driver.__new__(full.Driver)
        d.run=Path('Run-Audit')
        names=set()
        for year in range(30):
            for label in full.CHECKPOINTS:
                d.s={'year':year,'save':label}
                name=d.filename()
                self.assertRegex(name,r'^FS[A-Z]{7}$')
                self.assertNotIn(name,names)
                names.add(name)

    def test_save_confirmation_does_not_click_without_expected_file(self):
        d=full.Driver.__new__(full.Driver)
        d.s={'year':0,'save':'AfterFA','step':'save-written','armed':'write scratch save'}
        d.cfg={}
        d.run=Path('Run-Audit')
        d.save_dir=full.PROJECT/'MaddenNext27'/'Saves'/'Saved'
        d.click=mock.Mock()
        with mock.patch('full_simulator.time.monotonic',side_effect=[0,30]):
            with self.assertRaises(full.Wait):
                d.save()
        d.click.assert_not_called()

    def test_detailed_trial_archives_the_ordered_checkpoint_names(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'first_year':1,'seasons':1,'finish_offseason':True,'detail':'all'}
        d.s={'cursor':'start','step':'route','year':1,'armed':None}
        d.owner=(10,20,(0,0,2048,1152))
        d.refs=full.rules()
        d.persist=lambda:None
        d.output=Path('TestOutput')
        d.save_dir=Path('TestOutput')
        d.click=mock.Mock()
        d.stable=lambda names,*_: (names[-1],None)
        played=[]
        def save():
            played.append((d.s['save'],d.s['year']))
            d.s.update(step='route',saved=d.s['cursor'])
        d.save=save
        d.loop()
        self.assertEqual(played,[('Camp',1),('Pre',1),('Reg',1),('Post',1),
                                 ('RFA',1),('ReSign',1),('BeforeFA',1),('AfterFA',1),('Camp',2)])
        self.assertEqual(d.s['step'],'complete')

    def test_lean_full_career_archives_only_three_checkpoints(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'first_year':0,'seasons':30,'finish_offseason':True,'detail':'lean'}
        d.s={'cursor':'start','step':'route','year':0,'armed':None,'flagged':True}
        d.owner=(10,20,(0,0,2048,1152))
        d.refs=full.rules()
        d.persist=lambda:None
        d.output=Path('TestOutput')
        d.save_dir=Path('TestOutput')
        d.click=mock.Mock()
        d.stable=lambda names,*_: (names[-1],None)
        played=[]
        def save():
            played.append((d.s['save'],d.s['year']))
            d.s.update(step='route',saved=d.s['cursor'],flagged=True)
        d.save=save
        self.assertFalse(d.detailed())
        self.assertIsNone(d.checkpoint('preseason-hub'))
        self.assertIsNone(d.checkpoint('rfa-player-hub'))
        d.loop()
        self.assertEqual(played,[(label,year) for year in range(30)
                                 for label in ('Camp','Reg','Post')])
        self.assertEqual(d.s['step'],'complete')

    def test_other_modes_preserve_preseason_checkpoint(self):
        d=full.Driver.__new__(full.Driver)
        for mode in ('all','selected','off'):
            d.cfg={'detail':mode}
            self.assertEqual(d.checkpoint('preseason-hub'),'Pre')
            self.assertEqual(d.checkpoint('regular-hub'),'Reg')

    def test_last_career_year_stops_before_rollover(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'first_year':0,'seasons':30,'finish_offseason':True,'detail':'all'}
        d.s={'cursor':'post-ready','step':'route','year':29,'armed':None,
             'saved':'post-ready'}
        d.persist=lambda:None
        d.output=Path('TestOutput')
        d.click=mock.Mock()
        d.loop()
        self.assertEqual(d.s['step'],'complete')
        d.click.assert_not_called()


    def test_detects_current_name_and_rejects_unmatched_or_ambiguous(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            d=Path(td).resolve()
            (d/'New League.fra').write_bytes(b'seed')
            (d/'franchise00.fra').write_bytes(b'seed')
            self.assertEqual(full.resolve_seed(d,'NewLeague').stem,'New League')
            self.assertEqual(full.resolve_seed(d,'franchiseOO').stem,'franchise00')
            for name in ('NotSaved','C:/New League',''):
                with self.assertRaises(ValueError):
                    full.resolve_seed(d,name)
            (d/'franchiseOO.fra').write_bytes(b'a different save')
            with self.assertRaises(ValueError):
                full.resolve_seed(d,'franchiseOO')
            with self.assertRaises(ValueError):
                full.resolve_seed(d,'New League','CampProbe')

    def test_current_file_retries_blank_without_guessing_or_switching_saves(self):
        ocr=mock.Mock()
        first,second=Path('TestRun.fra'),Path('Other.fra')
        ocr.current_name.side_effect=['','TestRun','','TestRun']
        with mock.patch('full_simulator.resolve_seed',
                        side_effect=[ValueError('blank'),first,ValueError('blank'),first]):
            self.assertEqual(full.verify_current_seed(Path('.'),None,ocr,object(),object),first)
        ocr.current_name.side_effect=['TestRun','Other']
        with mock.patch('full_simulator.resolve_seed',side_effect=[first,second]),self.assertRaises(ValueError):
            full.verify_current_seed(Path('.'),None,ocr,object(),object)

    def test_recognizes_saved_blue_and_unsaved_red_file_forms(self):
        refs=full.rules()
        red=full.DETAIL.parent/'fresh-unsaved.png'
        if not red.is_file():
            self.skipTest('Local unsaved-franchise screenshot is not installed')
        with Image.open(red) as im, full.OCR() as ocr:
            self.assertTrue(refs['file-screen'].matches(im.convert('RGB')))
            self.assertTrue(ocr.unsaved(im))
            self.assertFalse(ocr.unsaved(refs['file-screen'].image))
            self.assertEqual(full.compact(ocr.current_name(refs['file-screen'].image)),'CAMPAUTOPRE')

    def test_transition_rechecks_without_duplicate_press(self):
        d=full.Driver.__new__(full.Driver)
        d.owner=(1,2,(0,0,2048,1152))
        d.s={'armed':None}
        d.w=mock.Mock()
        d.w.integrity.return_value=0x2000
        d.persist=mock.Mock()
        d.frame=mock.Mock(side_effect=[False,False,True])
        with mock.patch('full_simulator.time.sleep'):
            d.click((200,200),bool,'advance')
        self.assertEqual(d.frame.call_count,3)
        d.w.send.assert_called_once()
        self.assertEqual(d.s['armed'],'advance')

    def test_uncertain_press_is_not_repeated(self):
        d=full.Driver.__new__(full.Driver)
        d.owner=(1,2,(0,0,2048,1152))
        d.s={'armed':None}
        d.w=mock.Mock()
        d.w.integrity.return_value=0x2000
        d.w.send.side_effect=OSError('delivery unknown')
        d.persist=mock.Mock()
        d.frame=mock.Mock(return_value=True)
        with self.assertRaises(OSError):
            d.click((200,200),bool,'advance')
        d.w.send.assert_called_once()
        self.assertEqual(d.s['armed'],'advance')

    def test_real_overwrite_dialog_and_prefilled_save(self):
        refs=full.rules()
        if 'overwrite-confirm' not in refs:
            self.skipTest('Local overwrite screenshot not installed')
        prompt=refs['overwrite-confirm'].image
        self.assertFalse(refs['file-screen'].matches(prompt))
        for label in ('confirm-start-season','confirm-depth-chart','file-screen'):
            self.assertFalse(refs['overwrite-confirm'].matches(refs[label].image))
        with Image.open(full.OVERWRITE.parent/'prefilled.png') as form, full.OCR() as ocr:
            self.assertEqual(full.normalize_name(ocr.current_name(form)),'TESTRUN')
            self.assertTrue(ocr.exact_name(form,'TESTRUN'))
            self.assertTrue(ocr.overwrite_name(prompt,'TestRun'))
            self.assertFalse(ocr.overwrite_name(prompt,'TestRunn'))

    def test_current_slot_writes_once_then_archives_changed_bytes(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'save_mode':'overwrite-current','slot':'TestRun'}
        d.s={'save':'Pre','cursor':'preseason-hub','step':'save-form','year':0,
             'working_sha':'old','armed':None}
        d.save_dir=Path('KnownSaves')
        d.persist=mock.Mock()
        d.stable=lambda names,**_: (names[0], names[0])
        d.known=lambda f,name:f==name
        d.ocr=mock.Mock()
        d.ocr.current_name.return_value='TestRun'
        d.ocr.exact_name.return_value=True
        d.ocr.overwrite_name.return_value=True
        d.archive=mock.Mock(return_value='new')
        pressed=[]
        def click(xy,condition,label):
            frame='file-screen' if xy==full.SAVE_BUTTON else 'overwrite-confirm'
            self.assertTrue(condition(frame))
            pressed.append((xy,label))
            d.s['armed']=label
        d.click=click
        before=[1,10,'old']
        after=[2,11,'new']
        with mock.patch('full_simulator.slot_fingerprint',
                        side_effect=[(before,b'old'),(before,b'old'),(after,b'new')]):
            d.save()
            d.drain_archive(wait=True)
        self.assertEqual([xy for xy,label in pressed],[full.SAVE_BUTTON,full.OVERWRITE_YES])
        d.archive.assert_called_once_with(Path('KnownSaves')/'TestRun.fra','Pre',data=b'new')
        self.assertEqual(d.s['working_sha'],'new')

    def test_pending_overwrite_never_repeats_yes(self):
        d=full.Driver.__new__(full.Driver)
        prior=[1,10,'old']
        d.cfg={'save_mode':'overwrite-current','slot':'TestRun'}
        d.s={'save':'Pre','cursor':'preseason-hub','step':'save-confirm-overwrite','year':0,
             'armed':'confirm current save overwrite','overwrite_prior':prior}
        d.persist=mock.Mock()
        d.save_dir=Path('KnownSaves')
        d.stable=mock.Mock(return_value=('file-screen',None))
        d.click=mock.Mock()
        with mock.patch('full_simulator.slot_fingerprint',return_value=(prior,b'old')), \
             mock.patch('full_simulator.time.monotonic',side_effect=[0,41]):
            d.save()
            with self.assertRaises(full.Wait):
                d.drain_archive(wait=True)
        d.click.assert_not_called()

    def test_annual_finance_report_from_real_saves(self):
        import csv
        import shutil
        import tempfile
        saves=full.PROJECT/'MaddenNext27'/'Saves'/'Saved'
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            out=Path(td).resolve()
            for slot,label in [('CampAutoPre','Pre'),('CampAutoReg','Reg'),
                               ('CampAutoEnd','Post'),('CampAutoNext','Camp')]:
                source=saves/(slot+'.fra')
                if not source.is_file():
                    self.skipTest('Local integration saves were removed')
                year=2026+full.phase(source.read_bytes())['SEYR']
                shutil.copyfile(source,out/(f'{label}{year}.fra'))
            report,years,count=full.annual_finance.write_report(out,2026,full.audit)
            self.assertEqual((report.name,years,count),('Finance.csv',2,4))
            with report.open(encoding='utf-8-sig',newline='') as f:
                first,second=csv.DictReader(f)
            self.assertEqual(first['status'],'complete')
            self.assertEqual(first['saved_checkpoints'],'Pre; Reg; Post')
            self.assertEqual(first['annual_owner_clubs'],'32')
            self.assertEqual(second['status'],'partial')
            self.assertEqual(second['saved_checkpoints'],'Camp')
            self.assertEqual(list(out.glob('*.json')),[])

    def test_sim_completion_does_not_generate_finance_report(self):
        for opts in ({'checkpoint_only':True},{'annual_report':True}):
            d=full.Driver.__new__(full.Driver)
            d.cfg={'first_year':0,'seasons':30,'finish_offseason':True,'detail':'all',**opts}
            d.s={'cursor':'post-ready','step':'route','year':29,'armed':None,
                 'saved':'post-ready'}
            d.persist=mock.Mock()
            d.output=Path('TestOutput')
            with mock.patch('full_simulator.annual_finance.write_report') as report:
                d.loop()
            report.assert_not_called()
            self.assertEqual(d.s['step'],'complete')

    def test_file_tab_accepts_real_gray_and_red_hubs_but_not_dialogs(self):
        refs=full.rules()
        if 'file-tab-gray' not in refs:
            self.skipTest('Local gray toolbar reference unavailable')
        d=full.Driver.__new__(full.Driver)
        d.refs=refs
        self.assertTrue(d.known(refs['file-tab-gray'].image,'file-ready:preseason-hub'))
        self.assertTrue(d.known(refs['preseason-hub'].image,'file-ready:preseason-hub'))
        with full.OCR() as ocr:
            d.ocr=ocr
            self.assertFalse(d.known(refs['file-tab-gray'].image,'file-ready:regular-hub'))
        self.assertFalse(d.known(refs['file-screen'].image,'file-ready:preseason-hub'))
        self.assertFalse(d.known(refs['overwrite-confirm'].image,'file-ready:preseason-hub'))

    def test_pending_copy_does_not_block_done_but_blocks_new_overwrite(self):
        from concurrent.futures import Future
        d=full.Driver.__new__(full.Driver)
        d.cfg={'save_mode':'overwrite-current','slot':'TestRun'}
        d.s={'save':'Pre','cursor':'preseason-hub','step':'save-done','year':0,
             'pending_archive':{'label':'Pre','year':0},'seed_archived':True}
        d.run=Path('Run-Speed')
        d.save_dir=Path('KnownSaves').resolve()
        d.persist=mock.Mock()
        d.stable=mock.Mock(return_value=('preseason-hub',None))
        d.frame=mock.Mock(return_value='file-done')
        d.known=lambda frame,key:frame==key
        d.click=mock.Mock()
        d.archive_future=Future()
        d.save()
        self.assertEqual(d.s['step'],'route')
        self.assertIn('pending_archive',d.s)
        self.assertEqual(d.click.call_args.args[0],full.DONE_BUTTON)
        d.s.update(save='Reg',cursor='regular-hub',step='save-form')
        d.archive_future.set_exception(full.Wait('preceding save failed'))
        with self.assertRaises(full.Wait):
            d.save()
        self.assertEqual(d.click.call_count,1)

    def test_done_ignores_highlighted_save_but_not_dialogs(self):
        refs=full.rules()
        self.assertTrue(refs['file-done'].matches(refs['file-screen'].image))
        self.assertFalse(refs['file-done'].matches(refs['overwrite-confirm'].image))
        self.assertFalse(refs['file-done'].matches(refs['preseason-hub'].image))
        frame=full.GRAY_FILE.with_name('highlighted-save.png')
        if frame.is_file():
            with Image.open(frame) as raw:
                im=raw.convert('RGB')
                self.assertTrue(refs['file-screen'].matches(im))
                self.assertTrue(refs['file-done'].matches(im))

    def test_form_button_checks_ignore_fill_changes_but_reject_wrong_labels(self):
        refs=full.rules()
        for key,box in [('file-screen',(1422,1065,1520,1091)),
                        ('file-done',(360,1065,475,1091)),
                        ('overwrite-confirm',(979,597,1070,625))]:
            ref=refs[key]
            with self.subTest(key=key):
                highlighted=ref.image.copy()
                crop=highlighted.crop(box).point(lambda n:min(n+32,255))
                highlighted.paste(crop,box[:2])
                self.assertTrue(ref.matches(highlighted))
                highlighted.paste((150,150,150),box)
                self.assertFalse(ref.matches(highlighted))

    def test_all_known_popup_labels_are_fill_independent(self):
        refs=full.rules()
        for name in full.POPUP_BUTTON_ANCHORS:
            ref=refs[name]
            for box,_ in ref.labels:
                with self.subTest(popup=name,box=box):
                    frame=ref.image.copy()
                    frame.paste(frame.crop(box).point(lambda x:min(255,x+26)),box[:2])
                    self.assertTrue(ref.matches(frame))
                    frame.paste((150,150,150),box)
                    self.assertFalse(ref.matches(frame))

    def test_pause_screenshots_are_replaced_not_accumulated(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            d=full.Driver.__new__(full.Driver)
            d.run=Path(td).resolve()
            d.s={}
            d.last=Image.new('RGB',(30,30),'red')
            d.pause('one')
            d.last=Image.new('RGB',(30,30),'blue')
            d.pause('two')
            images=list(d.run.glob('*.png'))
            self.assertEqual([x.name for x in images],['Last Pause.png'])
            with Image.open(images[0]) as result:
                self.assertEqual(result.getpixel((0,0)),(0,0,255))

    def test_completed_pro_bowl_is_not_the_unplayed_hub_or_owner_modal(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        if 'post-ready' not in d.refs:
            self.skipTest('Local completed Pro Bowl reference unavailable')
        with full.OCR() as ocr:
            d.ocr=ocr
            self.assertTrue(d.known(d.refs['post-ready'].image,'post-ready'))
            self.assertFalse(d.known(d.refs['pro-bowl'].image,'post-ready'))
            self.assertFalse(d.known(d.refs['post-no'].image,'post-ready'))
        self.assertEqual(full.AT['post-ready'],'Post')
        self.assertEqual(full.timeline(True,False)['post-ready'],('confirm-owner-entry',))

    def test_completed_pro_bowl_uses_real_footer_press(self):
        d=full.Driver.__new__(full.Driver)
        d.owner=(1,2,(0,0,2048,1152))
        d.s={'armed':None}
        d.w=mock.Mock()
        d.w.integrity.return_value=0x2000
        d.persist=mock.Mock()
        d.frame=mock.Mock(return_value=True)
        with mock.patch('full_simulator.send_footer_click') as send:
            d.click((1788,1084),bool,'post-ready')
        send.assert_called_once()
        d.w.send.assert_not_called()

    def test_owner_welcome_is_an_optional_first_year_step(self):
        first=full.timeline(True,False,True)
        later=full.timeline(True,False,False)
        self.assertIn('owner-welcome',first['confirm-owner-entry'])
        self.assertIn('owner-hub',first['confirm-owner-entry'])
        self.assertIn('owner-welcome',first['owner-relocation'])
        self.assertNotIn('owner-welcome',later['confirm-owner-entry'])
        self.assertEqual(first['owner-welcome'],('owner-relocation','owner-hub'))
        refs=full.rules()
        if 'owner-welcome' not in refs:
            self.skipTest('Local Owner welcome reference missing')
        welcome=refs['owner-welcome']
        self.assertTrue(welcome.matches(welcome.image))
        self.assertFalse(welcome.matches(refs['owner-relocation'].image))
        self.assertFalse(welcome.matches(refs['owner-hub'].image))
        self.assertFalse(welcome.matches(refs['confirm-owner-entry'].image))
        hover=welcome.image.copy()
        box=(976,804,1073,832)
        hover.paste(hover.crop(box).point(lambda x:min(x+27,255)),box[:2])
        self.assertTrue(welcome.matches(hover))

    def test_offseason_player_hubs_ignore_the_animation_and_file_tab(self):
        refs=full.rules()
        names=('rfa-player-hub','resign-player-hub','ufa-player-hub','depth-chart')
        for name in names:
            frame=refs[name].image.copy()
            frame.paste((145,20,21),(1676,31,1818,73))
            self.assertEqual([k for k in names if refs[k].matches(frame)],[name])
        path=full.OWNER_WELCOME.parent/'rfa-empty.png'
        if path.is_file():
            with Image.open(path) as im:
                frame=im.convert('RGB')
            self.assertEqual([k for k in names if refs[k].matches(frame)],['rfa-player-hub'])
            frame.paste((140,140,140),(282,1069,604,1097))
            self.assertFalse(refs['rfa-player-hub'].matches(frame))

    def test_schedule_recognition_uses_milestones_not_the_background(self):
        refs=full.rules()
        schedules={k:v for k,v in refs.items() if isinstance(v,full.ScheduleReference)}
        for key,ref in schedules.items():
            self.assertEqual([k for k,v in schedules.items() if v.matches(ref.image)],[key])
        opening=full.OWNER_WELCOME.parent/'offseason-opening.png'
        if opening.is_file():
            with Image.open(opening) as im:
                frame=im.convert('RGB')
            self.assertEqual([k for k,v in schedules.items() if v.matches(frame)],
                             ['schedule-before-rfa'])
            self.assertEqual(schedules['schedule-before-rfa'].button,(615,594))
            frame.paste((37,49,61),full.ScheduleReference.marks[0])
            self.assertFalse(any(v.matches(frame) for v in schedules.values()))

    def test_cpu_sign_recognizes_staff_roles_and_never_retries_same_warning(self):
        path=full.OWNER_WELCOME.parent/'owner-cpu-sign-oc.png'
        if not path.is_file():
            self.skipTest('Local Offensive Coordinator warning missing')
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        with Image.open(path) as im:
            offense=im.convert('RGB')
        trainer=d.refs['training-staff'].image
        confirm=d.refs['confirm-offseason'].image
        self.assertNotEqual(d.staff_signature(trainer),d.staff_signature(offense))
        self.assertEqual(d.refs['training-staff'].button,(1024,658))
        without_cpu=offense.copy()
        without_cpu.paste((144,144,144),(942,642,1106,670))
        self.assertIsNone(d.staff_signature(without_cpu))
        self.assertIsNone(d.staff_signature(confirm))
        d.s={'cursor':'training-staff','step':'waiting','armed':'training-staff',
             'staff_signatures':[d.staff_signature(trainer)]}
        d.owner=(1,2,())
        d.persist=mock.Mock()
        d.frame=mock.Mock(side_effect=[trainer,offense,offense,offense,confirm,confirm,confirm])
        def click(xy,verified,label):
            self.assertEqual((xy,label),((1024,658),'CPU Sign'))
            self.assertTrue(verified(offense))
            self.assertFalse(verified(trainer))
        d.click=mock.Mock(side_effect=click)
        with mock.patch('full_simulator.time.sleep'):
            self.assertEqual(d.stable(('confirm-offseason',))[0],'confirm-offseason')
        d.click.assert_called_once()

    def test_centered_owner_notice_stack_from_welcome_resume(self):
        refs=full.rules()
        path=full.OWNER_WELCOME.parent/'owner-coach-resigned.png'
        if not path.is_file() or 'owner-welcome' not in refs:
            self.skipTest('Local Owner notice evidence missing')
        with Image.open(path) as im:
            coach=im.convert('RGB')
        stock=refs['owner-relocation'].image
        hub=refs['owner-hub'].image
        welcome=refs['owner-welcome'].image
        self.assertEqual(full.route.owner_notice(coach,stock)[0],(1024,782))
        for name in ('owner-hub','training-staff','coach-vacancies',
                     'confirm-offseason','confirm-owner-entry'):
            with self.subTest(name=name):
                self.assertIsNone(full.route.owner_notice(refs[name].image,stock))

        # The welcome click may still be settling on Resume; never repeat it.
        # Each newly observed informational notice is clicked once, even if
        # it remains visible for several frames. The bare hub ends the loop.
        d=full.Driver.__new__(full.Driver)
        d.refs=refs
        d.owner=(1,2,())
        d.s={'cursor':'owner-welcome','step':'waiting','armed':'owner-welcome'}
        d.persist=mock.Mock()
        d.frame=mock.Mock(side_effect=[welcome,coach,coach,coach,stock,stock,hub,hub,hub])
        pressed=[]
        def click(xy,predicate,label):
            self.assertTrue(predicate(coach if not pressed else stock))
            pressed.append((xy,label))
        d.click=click
        with mock.patch('full_simulator.time.sleep'):
            self.assertEqual(d.stable(('owner-hub',))[0],'owner-hub')
        self.assertEqual(pressed,[((1024,782),'Owner Mode OK'),
                                  ((1024,647),'Owner Mode OK')])

    def test_regular_week_one_ignores_year_but_keeps_stage_and_controls(self):
        refs=full.rules()
        d=full.Driver.__new__(full.Driver)
        d.refs=refs
        d.ocr=mock.Mock()
        changed=refs['regular-hub'].image.copy()
        changed.paste((0,0,0),(1440,411,1930,450))
        self.assertFalse(refs['regular-hub'].matches(changed))
        for text,accepted in (('2046 Season - Week 1',True),
                              ('2046 Preseason - Week 1',False),
                              ('2046 Season - Week 18',False),
                              ('2046 Season - Wild Card',False)):
            with self.subTest(text=text):
                d.ocr.read.return_value=[{'text':text}]
                self.assertEqual(d.known(changed,'regular-hub'),accepted)
        d.ocr.reset_mock()
        self.assertFalse(d.known(refs['regular-sim-menu'].image,'regular-hub'))
        d.ocr.read.assert_not_called()

    def test_late_owner_notice_before_hub_click(self):
        refs=full.rules()
        path=full.OWNER_WELCOME.parent/'owner-coach-resigned.png'
        if not path.is_file():
            self.skipTest('Local Owner notice evidence missing')
        with Image.open(path) as im:
            coach=im.convert('RGB')
        stock=refs['owner-relocation'].image
        hub=refs['owner-hub'].image
        d=full.Driver.__new__(full.Driver)
        d.refs=refs
        d.owner=(1,2,())
        d.s={'cursor':'owner-hub','step':'route','armed':None}
        d.persist=mock.Mock()
        d.frame=mock.Mock(side_effect=[coach,coach,coach,stock,stock,hub,hub,hub])
        pressed=[]
        def click(xy,predicate,label):
            self.assertTrue(predicate(coach if not pressed else stock))
            self.assertFalse(predicate(hub))
            pressed.append((xy,label))
        d.click=click
        with mock.patch('full_simulator.time.sleep'):
            self.assertEqual(d.stable(('owner-hub',))[0],'owner-hub')
        self.assertEqual(pressed,[((1024,782),'Owner Mode OK'),
                                  ((1024,647),'Owner Mode OK')])
        self.assertEqual(len(d.s['owner_notices']),2)
        self.assertIsNone(d.s['armed'])

    def test_post_pro_bowl_after_save_ignores_file_highlight(self):
        refs=full.rules()
        if 'file-tab-dark' not in refs:
            self.skipTest('Local post-save highlight reference missing')
        d=full.Driver.__new__(full.Driver)
        d.refs=refs
        with full.OCR() as ocr:
            d.ocr=ocr
            frame=refs['file-tab-dark'].image
            self.assertFalse(refs['file-tab'].matches(frame))
            self.assertTrue(d.known(frame,'post-ready'))
            d.file_tab=mock.Mock(return_value=False)
            self.assertTrue(d.known(frame,'post-ready'))
