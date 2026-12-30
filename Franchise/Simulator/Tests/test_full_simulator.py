from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))

from io import BytesIO, TextIOWrapper
from pathlib import Path
from unittest import TestCase, mock
from PIL import Image
import full_simulator as full


class OCRPipeTest(TestCase):
    def worker(self, data):
        def launch(*args, **kwargs):
            return mock.Mock(stdin=mock.Mock(), stdout=TextIOWrapper(
                BytesIO(data), encoding=kwargs['encoding']))
        return mock.patch.object(full.subprocess, 'Popen', side_effect=launch)

    def test_utf8_response_and_following_line(self):
        first = 'SKIP TRAINING CAMP \u0161'
        data = ('[{"text":"' + first + '","words":[]}]\n[]\n').encode('utf-8')
        frame = Image.new('RGB', (10, 10))
        with self.worker(data), full.OCR() as ocr:
            self.assertEqual(ocr.read(frame, (0, 0, 10, 10))[0]['text'], first)
            frame.putpixel((4, 4), (255, 255, 255))
            self.assertEqual(ocr.read(frame, (0, 0, 10, 10)), [])

    def test_identical_ocr_pixels_reuse_result_but_changed_pixels_do_not(self):
        data=b'[{"text":"Save","words":[]}]\n[{"text":"Load","words":[]}]\n'
        first=Image.new('RGB',(15,15))
        repeat=first.copy()
        repeat.putpixel((14,14),(255,255,255))
        changed=repeat.copy()
        changed.putpixel((7,7),(255,255,255))
        box=(0,0,10,10)
        with self.worker(data), full.OCR() as ocr:
            self.assertEqual(ocr.read(first,box)[0]['text'],'Save')
            self.assertEqual(ocr.read(repeat,box)[0]['text'],'Save')
            self.assertEqual(ocr.p.stdin.write.call_count,1)
            self.assertEqual(ocr.read(changed,box)[0]['text'],'Load')
            self.assertEqual(ocr.p.stdin.write.call_count,2)

    def test_bad_response_encoding_fails_without_timeout(self):
        frame = Image.new('RGB', (10, 10))
        with self.worker(b'\x9a\n'), full.OCR() as ocr:
            with self.assertRaisesRegex(full.Wait, 'response could not be read'):
                ocr.read(frame, (0, 0, 10, 10))


class NativeResolutionRecognitionTest(TestCase):
    def test_native_host_fallback_is_window_and_geometry_scoped(self):
        d=full.Driver.__new__(full.Driver)
        d.owner=(1,2,(0,0,2560,1440));d.w=mock.Mock()
        d.w.class_name.return_value='Madden05NativePresentation'
        frame=Image.new('RGB',full.probe.SIZE)
        self.assertTrue(d.native_host_raster(frame))
        d.w.class_name.return_value='D3D Window'
        self.assertFalse(d.native_host_raster(frame))
        d.w.class_name.return_value='Madden05NativePresentation'
        d.owner=(1,2,(0,0,640,480))
        self.assertFalse(d.native_host_raster(frame))

    def test_depth_chart_remote_exact_text_fallback_is_scoped(self):
        d=full.Driver.__new__(full.Driver)
        d.refs={'depth-chart':mock.Mock(), 'resign-player-hub':mock.Mock()}
        for ref in d.refs.values():
            ref.matches.return_value=False
        d.owner=(1,2,(0,0,800,600));d.w=mock.Mock()
        d.w.remote_windowed=True;d.w.class_name.return_value='D3D Window'
        d.native_detailed_reference=mock.Mock(return_value=True)
        frame=Image.new('RGB',full.probe.SIZE)
        self.assertTrue(d.matches_ref(frame,'depth-chart'))
        d.native_detailed_reference.return_value=False
        d.remote_lowres=mock.Mock(side_effect=[True,False])
        self.assertFalse(d.matches_ref(frame,'depth-chart'))
        d.native_detailed_reference.return_value=True
        d.remote_lowres=mock.Mock(return_value=False)
        self.assertFalse(d.matches_ref(frame,'resign-player-hub'))
    def test_reference_native_modal_text_distinguishes_neighboring_actions(self):
        refs=full.rules();d=full.Driver.__new__(full.Driver);d.refs=refs
        with full.OCR() as ocr:
            d.ocr=ocr
            cases=('simulate-entire-preseason','simulate-entire-regular',
                   'simulate-entire-playoffs','regular-sim-menu','playoff-sim-menu')
            for expected in cases:
                frame=refs[expected].image
                for other in cases:
                    self.assertEqual(d.native_modal_reference(frame,other),other==expected)
            self.assertFalse(d.native_modal_reference(Image.new('RGB',full.probe.SIZE),'simulate-entire-regular'))

    def test_native_detailed_preserves_exact_existing_completion_marks(self):
        refs=full.rules();d=full.Driver.__new__(full.Driver);d.refs=refs
        names=('schedule-before-rfa','schedule-before-resign','schedule-before-ufa',
               'schedule-fa-open','schedule-fa-complete')
        with full.OCR() as ocr:
            d.ocr=ocr
            for expected in names:
                for other in names:
                    self.assertEqual(d.native_detailed_reference(refs[expected].image,other),other==expected)

    def test_actual_alpha_high_res_startup_if_local_evidence_exists(self):
        folder=Path(__file__).resolve().parents[1]/'Build Output'/'SIM056 Simulator Detection Review'
        camp=folder/'Current.png';form=folder/'FileManagement Actual.png'
        if not camp.is_file() or not form.is_file():
            self.skipTest('Local actual alpha screenshots are not distributed')
        d=full.Driver.__new__(full.Driver);d.refs=full.rules();d.owner=(1,2,(0,0,2560,1440));d.w=mock.Mock();d.w.class_name.return_value='Madden05NativePresentation';d.w.remote_windowed=False
        with full.OCR() as ocr:
            d.ocr=ocr;c=Image.open(camp).convert('RGB');f=Image.open(form).convert('RGB')
            self.assertTrue(d.known(c,'file-ready:camp'));self.assertTrue(d.known(f,'file-screen'))
            self.assertFalse(d.known(f,'camp'));self.assertFalse(d.known(c,'file-screen'))
            self.assertIn('SIM056',list(ocr.current_names(f)))


class FocusStartupTest(TestCase):
    def test_native_host_resizes_but_legacy_stays_strict(self):
        ref=full.rules()['camp'].image
        for size in ((1280,720),(1280,800),(1024,768),(800,600)):
            with self.subTest(size=size):
                resized=ref.resize(size,Image.Resampling.BILINEAR)
                image=full.probe.normalized(resized,native_host=True)
                self.assertEqual(image.size,full.probe.SIZE)
                # All unmodified checks must still positively recognize Camp.
                self.assertTrue(full.rules()['camp'].matches(image))
        with self.assertRaises(ValueError):
            full.probe.normalized(Image.new('RGB',(1024,768)))
        with self.assertRaises(ValueError):
            full.probe.normalized(Image.new('RGB',(640,480)),native_host=True)

    def test_explicit_resume_accepts_same_window_new_bounds(self):
        d=full.Driver.__new__(full.Driver)
        old=[1,2,[0,0,2560,1440]]
        current=(1,2,(0,0,1280,800))
        d.s={'target':old,'armed':'existing action','step':'waiting'}
        d.w=mock.Mock()
        d.w.prepare.return_value=current
        d.w.sample.return_value=Image.new('RGB',full.probe.SIZE)
        d.persist=mock.Mock()
        self.assertEqual(d.acquire_start(),current)
        self.assertEqual(d.owner,current)
        self.assertEqual(d.s['target'],[1,2,[0,0,1280,800]])
        self.assertEqual(d.s['armed'],'existing action')
        self.assertEqual(d.s['step'],'waiting')
        d.persist.assert_called_once()
        d.w.sample.assert_called_once_with(current)
        d.w.send.assert_not_called()

    def test_explicit_resume_rejects_different_window(self):
        d=full.Driver.__new__(full.Driver)
        d.s={'target':[1,2,[0,0,2560,1440]]}
        d.w=mock.Mock()
        d.w.prepare.return_value=(3,2,(0,0,1280,800))
        with self.assertRaisesRegex(ValueError,'same Madden window'):
            d.acquire_start()
        d.w.sample.assert_not_called()
        d.w.send.assert_not_called()

    def test_acquire_activates_only_unique_candidate(self):
        w=full.probe.Window.__new__(full.probe.Window)
        target=(1,2,(0,0,1280,800))
        w.current=mock.Mock(side_effect=[None,target])
        w.owners=mock.Mock(return_value=[10])
        w.activate=mock.Mock()
        self.assertEqual(w.acquire([1,2,[0,0,2560,1440]],timeout=2),target)
        w.activate.assert_called_once_with(10)

    def test_already_focused_does_not_activate(self):
        w=full.probe.Window.__new__(full.probe.Window)
        target=(1,2,(0,0,1280,800))
        w.current=mock.Mock(return_value=target)
        w.owners=mock.Mock()
        w.activate=mock.Mock()
        self.assertEqual(w.acquire(timeout=2),target)
        w.activate.assert_not_called()
        w.owners.assert_not_called()


    def test_default_suffix_alias_requires_unique_saved_slot(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            d=full.Driver.__new__(full.Driver);d.save_dir=Path(td)
            (d.save_dir/'franchise00.fra').write_bytes(b'test')
            self.assertEqual(d.current_default_names('franchise00'),('FRANCHISE00','FRANCHISEOO'))
            self.assertEqual(d.current_default_names('TestSim'),('TESTSIM',))
            (d.save_dir/'franchiseOO.fra').write_bytes(b'other')
            self.assertEqual(d.current_default_names('franchise00'),('FRANCHISE00',))
            (d.save_dir/'franchise01.fra').write_bytes(b'test')
            self.assertIn('FRANCHISEOI',d.current_default_names('franchise01'))
            self.assertIn('FRANCHISEOL',d.current_default_names('franchise01'))
            (d.save_dir/'franchiseOI.fra').write_bytes(b'other')
            self.assertEqual(d.current_default_names('franchise01'),('FRANCHISE01',))

    def test_monitor_off_full_season_route_captures(self):
        root=full.REFS/'Runs'/'Run-20261223-094000-Trial50'
        files={'owner-welcome':'Pause-c9f5b8b4.png','owner-hub':'Pause-b9ad0c99.png',
               'schedule-select':'Pause-4636cc57.png'}
        notices=['Pause-2160e66d.png','Pause-ad4335ba.png']
        others=notices+['Pause-d6c9d552.png']
        if not all((root/n).is_file() for n in list(files.values())+others):
            self.skipTest('Local full-season monitor-off captures unavailable')
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td, full.OCR() as o:
            d=full.Driver.__new__(full.Driver);d.refs=full.rules();d.ocr=o
            d.owner=(1,2,(0,0,800,600));d.w=mock.Mock(remote_windowed=True)
            d.s={'year':0};d.cfg={'display_base':2026};d.save_dir=Path(td)
            for name,pic in files.items():
                with Image.open(root/pic) as f:
                    frame=f.convert('RGB');self.assertTrue(d.known(frame,name),name)
                    for other in files:
                        if other!=name:self.assertFalse(d.known(frame,other),(name,other))
            for pic in notices:
                with Image.open(root/pic) as f:
                    self.assertIsNotNone(d.owner_notice(f.convert('RGB')),pic)
            self.assertIsNone(d.owner_notice(d.refs['training-staff'].image))
            self.assertIsNone(d.owner_notice(d.refs['owner-hub'].image))
            with Image.open(root/'Pause-d6c9d552.png') as f:
                (d.save_dir/'franchise01.fra').write_bytes(b'test')
                (d.save_dir/'franchise00.fra').write_bytes(b'other')
                self.assertTrue(any(o.overwrite_name(f,n) for n in d.current_default_names('franchise01')))
                self.assertFalse(any(o.overwrite_name(f,n) for n in d.current_default_names('franchise00')))

    def test_remote_actual_low_resolution_checks(self):
        root=full.PROJECT/'Madden Mods'/'Franchise'/'Player Progression'/'Build Output'/'ReplacementProgressionTrial'/'Trial50'
        # PROJECT points at Madden 05. Retain actual live capture checks when
        # test artifacts exist; do not version large screenshots.
        files={'camp':'RemoteCamp.png','file-screen':'RemoteFileForm.png',
               'preseason-confirm':'RemoteCurrent.png','preseason-hub':'RemoteCurrent2.png',
               'simulate-menu':'RemoteCurrent3.png','simulate-entire-preseason':'RemoteCurrent4.png',
               'wild-card':'RemoteCurrent5.png','post-ready':'RemoteCurrent6.png'}
        if not all((root/n).is_file() for n in files.values()):
            self.skipTest('Local monitor-off captures unavailable')
        d=full.Driver.__new__(full.Driver);d.refs=full.rules()
        d.owner=(1,2,(0,0,800,600));d.w=mock.Mock(remote_windowed=True)
        d.s={'year':0};d.cfg={'display_base':2026}
        with full.OCR() as o:
            d.ocr=o
            for expected,name in files.items():
                with Image.open(root/name) as frame:
                    frame=full.probe.normalized(frame,native_host=True) if frame.size!=full.probe.SIZE else frame.convert('RGB')
                    self.assertTrue(d.known(frame,expected),expected)
                    for other in files:
                        if other!=expected:
                            self.assertFalse(d.known(frame,other),(expected,other))
            d.w.remote_windowed=False
            with Image.open(root/'RemoteCamp.png') as frame:
                self.assertFalse(d.known(full.probe.normalized(frame,native_host=True),'camp'))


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

    def test_tv_contract_watermark_does_not_affect_recognition(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        tv=d.refs['tv-contract']
        frame=tv.image.copy().convert("RGB")
        # Simulate a different team logo behind the television icon.
        # Its dark pixels may vary substantially; bright icon glyphs stay.
        for y in range(451,513):
            for x in range(982,1067):
                if max(frame.getpixel((x,y)))<100:
                    frame.putpixel((x,y),(90,78,65))
        self.assertTrue(d.known(frame,'tv-contract'))
        self.assertFalse(d.known(frame,'preseason-hub'))
        self.assertFalse(d.known(frame,'file-ready:preseason-hub'))
        # The message wording is an independent guard: title/icon/button
        # alone must not authorize a click on a different modal.
        frame.paste((0,0,0),(770,576,1282,610))
        self.assertFalse(d.known(frame,'tv-contract'))
        # Preserve the actual positive captures when the local evidence
        # exists; tests are still useful if raw run screenshots were removed.
        for capture in (
            full.REFS/'Runs'/'Run-20261222-192210-27790'/'Pause-b9403b31.png',
            full.REFS/'Remote Trial 20261221-105028'/'tv-contract.png',
        ):
            if capture.is_file():
                with self.subTest(capture=capture.name), Image.open(capture) as actual:
                    self.assertTrue(d.known(actual.convert('RGB'),'tv-contract'))
                    self.assertFalse(d.known(actual.convert('RGB'),'preseason-hub'))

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

    def test_launcher_lean_fifteen_stops_after_post_without_offseason(self):
        launcher=(Path(full.__file__).resolve().parents[1]/'Run Franchise Sim.cmd').read_text()
        self.assertIn('choice /C 12345',launcher)
        self.assertLess(launcher.index('if errorlevel 5 goto lean15'),
                        launcher.index('if errorlevel 4 goto lean'))
        self.assertIn('set "NEW_MODE=--detail lean"\ngoto launch_new\n:lean15',launcher)
        args=launcher.split('\n:lean15\n',1)[1].split('set "NEW_MODE=',1)[1].split('"',1)[0].split()
        self.assertEqual(args,['--detail','reg-post','--seasons','15','--stop-before-final-offseason'])
        for first_year in (0,5):
            with self.subTest(first_year=first_year):
                d=full.Driver.__new__(full.Driver)
                d.cfg={'first_year':first_year,'seasons':int(args[3]),
                       'finish_offseason':False,'detail':args[1]}
                d.s={'cursor':'start','step':'route','year':first_year,'armed':None}
                d.owner=(10,20,(0,0,2048,1152))
                d.refs=full.rules()
                d.persist=mock.Mock()
                d.output=Path('TestOutput')
                d.save_dir=Path('TestOutput')
                d.click=mock.Mock()
                d.stable=lambda names,*_: (names[-1],None)
                archived=[]
                def save():
                    archived.append((d.s['save'],d.s['year']))
                    d.s.update(step='route',saved=d.s['cursor'])
                d.save=save
                d.loop()
                self.assertEqual(archived,[(label,year) for year in range(first_year, first_year+15)
                                           for label in ('Reg','Post')])
                self.assertEqual((d.s['step'],d.s['cursor']),('complete','post-ready'))
                offseason_years=[call.args[-1] for call in d.click.call_args_list
                                 if call.args[-1]=='post-ready']
                self.assertEqual(len(offseason_years),14)

    def test_stable_handoff_skips_only_repeat_waits_and_keeps_fresh_predicates(self):
        def run(no_reuse):
            d=full.Driver.__new__(full.Driver)
            d.cfg={'first_year':0,'seasons':15,'finish_offseason':False,'detail':'lean'}
            d.s={'cursor':'start','step':'route','year':0,'armed':None}
            d.owner=(10,20,(0,0,2048,1152))
            d.refs=full.rules()
            d.known=lambda frame,key:frame==key
            d.staff_signature=lambda frame:'staffing' if frame=='training-staff' else None
            d.persist=mock.Mock()
            d.output=Path('TestOutput')
            d.save_dir=Path('TestOutput')
            d.stable=mock.Mock(side_effect=lambda names,*_,**__: (names[-1],names[-1]))
            clicks=[]
            saves=[]
            def click(xy,predicate,label):
                self.assertFalse(predicate('unexpected'))
                self.assertTrue(predicate(label))
                clicks.append(label)
            def save():
                saves.append((d.s['year'],d.s['save']))
                d.s.update(step='route',saved=d.s['cursor'])
            d.click=click
            d.save=save
            checks=full.RECHECK_ROUTE | set(d.refs) if no_reuse else full.RECHECK_ROUTE
            with mock.patch.object(full,'RECHECK_ROUTE',checks):
                d.loop()
            return clicks,saves,d.stable.call_args_list
        prior,modified=run(True),run(False)
        self.assertEqual(prior[:2],modified[:2])
        self.assertEqual(len(prior[1]),45)
        removed=len(prior[2])-len(modified[2])
        self.assertGreaterEqual(removed,180)
        for state in full.RECHECK_ROUTE:
            with self.subTest(state=state):
                self.assertEqual(sum(c.args==((state,),) for c in prior[2]),
                                 sum(c.args==((state,),) for c in modified[2]))

    def test_tv_contract_can_arrive_after_preseason_hub_was_accepted(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'first_year':0,'seasons':15,'detail':'lean'}
        d.s={'cursor':'preseason-hub','step':'route','year':5,'armed':None}
        d.refs=full.rules()
        d.known=lambda frame,name:frame==name
        d.persist=d.drain_archive=mock.Mock()
        d.checkpoint=lambda _:None
        presses=[]
        def stable(names,*args,**kwargs):
            target='preseason-hub' if presses else 'tv-contract'
            self.assertIn(target,names)
            return target,target
        def click(xy,predicate,label):
            self.assertTrue(predicate(label))
            presses.append(label)
            if label=='tv-contract':
                self.assertEqual(xy,d.refs[label].button)
            else:
                self.assertEqual(label,'preseason-hub')
                self.assertFalse(predicate('tv-contract'))
                raise RuntimeError('preseason recovered')
        d.stable=stable
        d.click=click
        with self.assertRaisesRegex(RuntimeError,'preseason recovered'):
            d.loop()
        self.assertEqual(presses,['tv-contract','preseason-hub'])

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
        ocr.current_names.side_effect=[[],['TestRun'],[],['TestRun']]
        with mock.patch('full_simulator.resolve_seed',side_effect=[first,first]):
            self.assertEqual(full.verify_current_seed(Path('.'),None,ocr,object(),object),first)
        ocr.current_names.side_effect=[['TestRun'],['Other']]
        with mock.patch('full_simulator.resolve_seed',side_effect=[first,second]),self.assertRaises(ValueError):
            full.verify_current_seed(Path('.'),None,ocr,object(),object)

    def test_current_file_uses_second_exact_ocr_rendering_without_guessing(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            d=Path(td).resolve()
            seed=d/'SimTest.fra'
            seed.write_bytes(b'seed')
            frame=Image.new('RGB',(2048,1152))
            ocr=full.OCR.__new__(full.OCR)
            ocr.read=mock.Mock(side_effect=[
                [{'text':'SlmTest'}],[{'text':'SimTest'}],[{'text':'SlmTest'}],[],[],[],
                [{'text':'SlmTest'}],[{'text':'SlmTest'}],[{'text':'Sim Test'}],[],[],[],
            ])
            self.assertEqual(full.verify_current_seed(d,'SimTest',ocr,frame,lambda:frame),seed)
            self.assertEqual(ocr.read.call_count,12)
            # Native high-resolution alternate crops remain current-file-only,
            # and can recover exact names only; no fuzzy substitutions.
            ocr=full.OCR.__new__(full.OCR)
            ocr.read=mock.Mock(side_effect=[[],[],[{'text':'SlmTest'}],
                                            [{'text':'SimTest'}],[],[]]*2)
            self.assertEqual(full.verify_current_seed(d,'SimTest',ocr,frame,lambda:frame),seed)
            self.assertEqual(ocr.read.call_count,12)
            ocr=mock.Mock()
            ocr.current_names.return_value=['SlmTest']
            with self.assertRaisesRegex(full.Wait,'no Save click was sent'):
                full.verify_current_seed(d,None,ocr,frame,lambda:frame)
            (d/'SlmTest.fra').write_bytes(b'another seed')
            ocr.current_names.return_value=['SlmTest','SimTest']
            with self.assertRaisesRegex(ValueError,'two different saves'):
                full.verify_current_seed(d,'SimTest',ocr,frame,lambda:frame)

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
        d.stable=mock.Mock(side_effect=lambda names,**_: (names[0],names[0]))
        d.known=lambda f,name:f==name
        d.ocr=mock.Mock()
        d.last_action_check={}
        d.ocr.current_names.return_value=['Typo','TestRun']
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
        with mock.patch('full_simulator.resolve_seed',
                        side_effect=[full.UnmatchedCurrentFile('Typo'),d.save_dir/'TestRun.fra']), \
             mock.patch('full_simulator.slot_fingerprint',
                        side_effect=[(before,b'old'),(before,b'old'),(before,b'old'),(after,b'new')]):
            d.save()
            d.drain_archive(wait=True)
        self.assertEqual([xy for xy,label in pressed],[full.SAVE_BUTTON,full.OVERWRITE_YES])
        self.assertEqual(sum(c.args==(('overwrite-confirm',),)
                             for c in d.stable.call_args_list),1)
        d.archive.assert_called_once_with(Path('KnownSaves')/'TestRun.fra','Pre',data=b'new')
        self.assertEqual(d.s['working_sha'],'new')

    def test_newly_opened_save_form_reuses_stability_but_still_requires_fresh_click(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'save_mode':'overwrite-current','slot':'TestRun'}
        d.s={'save':'Reg','cursor':'regular-hub','step':'save-entry','year':0,
             'working_sha':'old','armed':None}
        d.save_dir=Path('KnownSaves')
        d.stable=mock.Mock()
        d.open_save_form=mock.Mock(side_effect=lambda:d.s.update(step='save-form'))
        d.click=mock.Mock(side_effect=full.Wait('stop at fresh click check'))
        with mock.patch('full_simulator.slot_fingerprint',return_value=([1,10,'old'],b'old')):
            with self.assertRaisesRegex(full.Wait,'stop at fresh click check'):
                d.save()
        d.open_save_form.assert_called_once()
        d.stable.assert_not_called()
        self.assertEqual(d.click.call_args.args[0],full.SAVE_BUTTON)

    def test_preseason_resume_requires_expected_year_and_week_one(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'display_base':2026}
        d.s={'year':5}
        d.known=mock.Mock(wraps=d.known)
        frame=object()
        verify=d.known._mock_wraps
        for text,hub,expected in [('2031SEASONWEEK1',True,True),
                                  ('2031SEASONWEEK12',True,False),
                                  ('2030SEASONWEEK1',True,False),
                                  ('2031PRESEASONWEEK1',True,False),
                                  ('2031SEASONWEEK1',False,False)]:
            d.known.return_value=hub
            d.ocr_text=mock.Mock(return_value=text)
            self.assertEqual(verify(frame,'same-year-regular-week-one'),expected)

    def test_latest_unpaired_resume_uses_save_state_time_not_run_name(self):
        def folder(name,mtime,step='route',paired=False):
            f=mock.MagicMock(name=name)
            f.name=name
            f.resolve.return_value=f
            state,cfg=mock.MagicMock(),mock.MagicMock()
            f.__truediv__.side_effect=lambda path: state if path=='state.json' else cfg
            for item in (state,cfg):
                item.resolve.return_value=item
                item.is_file.return_value=True
            state.stat.return_value.st_mtime_ns=mtime
            data[state]={'step':step}
            data[cfg]={'paired_experiment':paired}
            return f
        data={}
        old=folder('Run-Z-old',100)
        latest=folder('Run-20261228-090127-26032',300)
        paired=folder('Run-Z-paired',400,paired=True)
        complete=folder('Run-Z-complete',500,step='complete')
        missing=folder('Run-Z-missing',600)
        (missing/'run.json').is_file.return_value=False
        root=mock.Mock()
        root.glob.return_value=[old,latest,paired,complete,missing]
        with mock.patch.object(full.sim,'jsonread',side_effect=data.__getitem__):
            self.assertIs(full.latest_unpaired_run(root),latest)
            root.glob.return_value=[paired,complete,missing]
            with self.assertRaisesRegex(ValueError,'no unfinished ordinary run'):
                full.latest_unpaired_run(root)

    def test_preseason_direct_week_one_handoff_is_read_only_and_resumes_checkpoint(self):
        for cursor,step,armed,expected,resume in (
                ('advance-to-regular','route',None,['advance-to-regular'],True),
                ('simulate-entire-preseason','waiting','simulate-entire-preseason',
                 ['advance-to-regular'],False),
                ('simulate-entire-preseason','waiting','simulate-entire-preseason',
                 ['advance-to-regular'],True)):
            with self.subTest(cursor=cursor,resume=resume):
                d=full.Driver.__new__(full.Driver)
                d.s={'cursor':cursor,'step':step,'armed':armed,'year':8,'expected':expected}
                d.resuming=resume
                d.cfg={'display_base':2026}
                d.graph=mock.Mock(return_value={'advance-to-regular':('regular-hub',)})
                d.drain_archive=mock.Mock()
                d.persist=mock.Mock()
                d.click=mock.Mock()
                def stable(names,*args,**kwargs):
                    self.assertIn('same-year-regular-week-one',names)
                    return 'same-year-regular-week-one',object()
                d.stable=mock.Mock(side_effect=stable)
                d.checkpoint=mock.Mock(side_effect=lambda current:
                    'Reg' if current=='regular-hub' else None)
                d.save=mock.Mock(side_effect=full.Wait('stop before any save input'))
                with self.assertRaisesRegex(full.Wait,'stop before any save input'):
                    d.loop()
                d.click.assert_not_called()
                self.assertEqual((d.s['cursor'],d.s['step'],d.s['armed'],d.s['save']),
                                 ('regular-hub','save-entry',None,'Reg'))
                self.assertEqual(d.s['year'],8)

    def test_preseason_route_does_not_offer_week_one_without_explicit_resume(self):
        d=full.Driver.__new__(full.Driver)
        d.s={'cursor':'advance-to-regular','step':'route','armed':None,'year':8}
        d.resuming=False
        d.cfg={}
        d.graph=mock.Mock(return_value={'advance-to-regular':('regular-hub',)})
        d.drain_archive=mock.Mock()
        d.persist=mock.Mock()
        d.click=mock.Mock()
        d.checkpoint=mock.Mock(return_value=None)
        d.stable=mock.Mock(side_effect=full.Wait('no matching modal'))
        with self.assertRaisesRegex(full.Wait,'no matching modal'):
            d.loop()
        d.stable.assert_called_once_with(('advance-to-regular',))
        d.click.assert_not_called()
        self.assertEqual(d.s['cursor'],'advance-to-regular')

    def test_owner_hub_footer_fallback_requires_owner_anchors_and_exact_action(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        ref=d.refs['owner-hub']
        frame=ref.image.copy()
        footer,_=ref.anchors[2]
        frame.paste('black',footer)
        self.assertFalse(ref.matches(frame))
        d.ocr_text=mock.Mock(return_value='OFFSEASONSCHEDULE')
        self.assertTrue(d.known(frame,'owner-hub'))
        d.ocr_text=mock.Mock(return_value='OFFSEASONSCHEDULEOTHER')
        self.assertFalse(d.known(frame,'owner-hub'))
        d.ocr_text=mock.Mock(return_value='OFFSEASONSCHEDULE')
        frame.paste('black',ref.anchors[0][0])
        self.assertFalse(d.known(frame,'owner-hub'))

    def test_bowl_menu_fallback_requires_exact_year_round_and_both_buttons(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        d.cfg={'display_base':2026}
        d.s={'year':0}
        for name,round_name in (('super-bowl-sim-menu','SUPERBOWL'),
                                ('pro-bowl-sim-menu','PROBOWL')):
            ref=d.refs[name]
            frame=ref.body.image.copy()
            box,_=ref.body.anchors[1]
            frame.paste('black',box)
            self.assertFalse(ref.matches(frame))
            verified={(350,208,565,248):round_name,
                      (1440,411,1930,450):f'2026SEASON{round_name}',
                      (916,539,1130,572):'SIMULATEGAME',
                      (906,621,1146,664):'CANCEL'}
            d.ocr_text=lambda f,b:verified[b]
            self.assertTrue(d.known(frame,name))
            for key in list(verified):
                previous=verified[key]
                verified[key]='MISMATCH'
                self.assertFalse(d.known(frame,name))
                verified[key]=previous

    def test_super_bowl_resume_only_accepts_the_expected_unplayed_pro_bowl(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'display_base':2026}
        d.s={'year':5}
        frame=object()
        verify=d.known
        for caption,hub,played,ok in (
                ('2031SEASONPROBOWL',True,False,True),
                ('2030SEASONPROBOWL',True,False,False),
                ('2031SEASONSUPERBOWL',True,False,False),
                ('2031SEASONPROBOWL',False,False,False),
                ('2031SEASONPROBOWL',True,True,False)):
            d.known=mock.Mock(side_effect=lambda f,name: hub if name=='pro-bowl' else played)
            d.ocr_text=mock.Mock(return_value=caption)
            self.assertEqual(verify(frame,'same-year-pro-bowl'),ok)

    def test_super_bowl_resume_does_not_replay_input_from_the_pro_bowl(self):
        d=full.Driver.__new__(full.Driver)
        d.s={'cursor':'super-bowl','step':'waiting','armed':'super-bowl','year':0,
             'expected':['super-bowl-sim-menu']}
        d.resuming=True
        d.drain_archive=mock.Mock()
        d.stable=mock.Mock(return_value=('same-year-pro-bowl',object()))
        d.persist=mock.Mock()
        d.click=mock.Mock()
        d.checkpoint=mock.Mock(side_effect=full.Wait('stop at next route'))
        with self.assertRaisesRegex(full.Wait,'stop at next route'):
            d.loop()
        d.click.assert_not_called()
        self.assertEqual((d.s['cursor'],d.s['step'],d.s['armed']),('pro-bowl','route',None))

    def test_resume_reopens_the_exact_checkpoint_hub_only_before_save(self):
        d=full.Driver.__new__(full.Driver)
        d.cfg={'save_mode':'overwrite-current','slot':'TestRun'}
        d.s={'save':'Reg','cursor':'regular-hub','step':'save-form','year':0,
             'working_sha':'old','armed':None}
        d.resuming=True
        d.save_dir=Path('KnownSaves')
        d.persist=mock.Mock()
        d.stable=mock.Mock(return_value=('file-ready:regular-hub',None))
        d.open_save_form=mock.Mock(side_effect=full.Wait('stop before any save input'))
        d.click=mock.Mock()
        with mock.patch('full_simulator.slot_fingerprint',return_value=([1,10,'old'],b'old')):
            with self.assertRaisesRegex(full.Wait,'stop before any save input'):
                d.save()
        d.stable.assert_called_once_with(('file-screen','file-ready:regular-hub'))
        d.open_save_form.assert_called_once()
        self.assertEqual(d.s['step'],'save-entry')
        d.click.assert_not_called()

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

    def test_pause_screenshots_keep_bounded_evidence_with_matching_hashes(self):
        import tempfile
        with tempfile.TemporaryDirectory(dir=full.REFS) as td:
            d=full.Driver.__new__(full.Driver)
            d.run=Path(td).resolve()
            d.s={}
            d.last=Image.new('RGB',(30,30),'red')
            d.pause('one')
            d.last=Image.new('RGB',(30,30),'blue')
            d.pause('two')
            for record in d.run.glob('pause-*.json'):
                item=full.sim.jsonread(record)
                p=d.run/item['screenshot']
                self.assertEqual(full.sim.sha(p.read_bytes()),item['screenshot_sha256'])
                with Image.open(p) as frame:
                    self.assertEqual(frame.getpixel((0,0)),
                                     (255,0,0) if item['reason']=='one' else (0,0,255))
            with mock.patch.object(full,'PAUSE_IMAGE_LIMIT',2):
                d.pause('three')
                d.pause('four')
            self.assertEqual(len(list(d.run.glob('Pause-*.png'))),2)
            with Image.open(d.run/'Last Pause.png') as result:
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

    def test_simulate_hubs_use_real_pointer_not_posted_click(self):
        d=full.Driver.__new__(full.Driver)
        d.owner=(1,2,(0,0,2048,1152))
        d.s={'armed':None}
        d.w=mock.Mock()
        d.w.integrity.return_value=0x2000
        d.persist=mock.Mock()
        d.frame=mock.Mock(return_value=True)
        for label in full.SIMULATE_HUBS:
            with mock.patch('full_simulator.send_pointer_click') as send:
                d.click((649,166),bool,label)
                send.assert_called_once()
        d.w.send.assert_not_called()

    def test_dim_playoff_tab_requires_both_round_labels_and_a_live_control(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        d.ocr_text=mock.Mock(return_value='SIMULATE')
        for name,menu in full.PLAYOFF_HUBS.items():
            ref=d.refs[name]
            frame=ref.image.copy().convert('RGB')
            box=full.SIMULATE_TAB
            frame.paste(frame.crop(box).point(lambda n:n//2),box[:2])
            self.assertFalse(ref.matches(frame))
            self.assertTrue(d.known(frame,name))
            self.assertFalse(d.known(d.refs[menu].image,name))
            frame.paste((50,50,50),(575,151,725,182))
            self.assertFalse(d.known(frame,name))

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

    def test_season_roster_cpu_sign_once_per_warning_and_week(self):
        d=full.Driver.__new__(full.Driver)
        d.s={'cursor':'simulate-entire-preseason','step':'waiting','armed':'simulate-entire-preseason'}
        frame=Image.new('RGB',full.probe.SIZE)
        frame.paste((49,0,0),(590,380,1457,418))
        d.ocr=mock.Mock()
        labels=['Warning','Coach J.MINTER','Your Ravens have too few','Guards',
                'Please check roster breakdown.','USER SIGN','CPU SIGN']
        week='2027 Preseason - Week 1'
        d.ocr.read.side_effect=lambda f,b:[{'text':t} for t in
            (labels if b==full.ROSTER_WARNING else [week])]
        self.assertIsNotNone(d.roster_warning(frame))
        d.frame=mock.Mock(return_value=frame)
        def press(xy,predicate,label):
            self.assertEqual(xy,full.ROSTER_CPU_SIGN)
            self.assertTrue(predicate(frame))
            d.s['armed']=label
        d.click=mock.Mock(side_effect=press)
        d.persist=mock.Mock()
        self.assertTrue(d.handle_roster_warning(frame))
        self.assertEqual(d.s['armed'],'simulate-entire-preseason')
        self.assertFalse(d.handle_roster_warning(frame))
        week='2027 Season - Week 9'
        self.assertTrue(d.handle_roster_warning(frame))
        labels[-1]='USER SIGN'
        self.assertFalse(d.handle_roster_warning(frame))
        self.assertEqual(d.click.call_count,2)

    def test_simulate_tab_hover_is_not_a_hub_mismatch(self):
        d=full.Driver.__new__(full.Driver)
        d.refs=full.rules()
        d.ocr=mock.Mock()
        for name,caption in (('preseason-hub','PRESEASON'),('regular-hub','SEASON')):
            ref=d.refs[name]
            frame=ref.image.copy().convert('RGB')
            box=full.SIMULATE_TAB
            frame.paste(frame.crop(box).point(lambda x:min(x+58,255)),box[:2])
            self.assertFalse(ref.matches(frame))
            d.ocr.read.side_effect=lambda f,b:[{
                'text':'SIMULATE' if b==box else f'2046 {caption} WEEK 1'}]
            self.assertTrue(d.known(frame,name))
            other='regular-hub' if name=='preseason-hub' else 'preseason-hub'
            self.assertFalse(d.known(frame,other))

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

class ProgressionLedgerTest(TestCase):
    def test_seed_hash_version_and_checksum(self):
        native=b'game-save-at-checkpoint'
        header=bytearray(808)
        header[:8]=b'NPRT002\0'
        expected=full._progression_save_hash(native)
        header[8:16]=expected.to_bytes(8,'little')
        ledger=bytes(header)+full._progression_hash(header).to_bytes(8,'little')
        self.assertTrue(full._valid_progression_ledger(ledger,expected,b'NPRT002\0'))
        self.assertFalse(full._valid_progression_ledger(ledger,expected,b'NPRT001\0'))
        self.assertFalse(full._valid_progression_ledger(ledger,expected+1))
        corrupt=bytearray(ledger);corrupt[25]^=1
        self.assertFalse(full._valid_progression_ledger(corrupt,expected))
        self.assertFalse(full._valid_progression_ledger(ledger[:-1],expected))
    def test_progression_paths(self):
        root=Path("Saves")
        self.assertEqual(full.progression_path(root/"Saved"/"Test.fra"),
                         root/"Progression"/"Test.fra.progression")
        run=root/"FranchiseSim"/"Run-test"
        self.assertEqual(full.progression_path(run/"Reg2026.fra"),
                         run/"Progression"/"Reg2026.fra.progression")
    def test_missing_companion_is_retried_and_fails_closed(self):
        source=Path('Saves/Saved/Test.fra')
        companion=mock.Mock()
        companion.exists.return_value=True
        native=b'game-save'
        with mock.patch.object(full,'progression_path',return_value=companion), \
             mock.patch.object(full.sim,'stable_read',side_effect=ValueError('Missing or linked file')), \
             mock.patch.object(full.time,'monotonic',side_effect=[0,11]):
            with self.assertRaisesRegex(full.Wait,'replacement module is ACTIVE'):
                full.read_progression_ledger(source,native,required=True)
