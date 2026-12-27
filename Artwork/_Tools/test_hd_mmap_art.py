"""Regression: shared HD texture archive, incremental exact member preservation."""
from pathlib import Path
import contextlib,io,tempfile,unittest
from PIL import Image
import artwork_pipeline as art
import hd_mmap_art as hd
from export_originals import export

class SharedHdWorkflow(unittest.TestCase):
    def test_shared_archive_edit_omission_rollback(self):
        stockpath=art.REPO/'Borderless Window/Game/data0/UIS_LIB_COMMON.dat'
        if not stockpath.is_file():self.skipTest('Local stock game assets required')
        stock=stockpath.read_bytes();target='data0/UIS_LIB_COMMON.dat';base=art.ART/art.BUILD_DATA
        with tempfile.TemporaryDirectory(prefix='HD-UI-fixture-',dir=base) as td:
            root=Path(td)
            def j(path,val):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(art.dump(val))
            rows=[];sources=[]
            for i,part in [(40,'UI/Arrows'),(41,'Franchise/Glyphs')]:
                blob=hd.member(stock,i);w,h=art.info(blob)[:2];name=f'{i}.png'
                row=dict(file=name,archive=target,member=i,width=w,height=h,replacementWidth=w*4,replacementHeight=h*4,palette='native-alpha',nativeMemberSha256=art.digest(blob));rows.append(row)
                j(root/part/'TextureIndex.json',dict(schema=1,folder=part,archiveSha256={Path(target).name:art.digest(stock)},textures=[row]))
                png=root/part/'Replacements'/name;png.parent.mkdir();im=Image.new('RGBA',(w*4,h*4));im.putpixel((10,10),(200,40,40,255));im.save(png);sources.append(png)
            j(root/'UI/TextureIndex.json',dict(folder='UI',name='Shared HD',adapter='terf-indexed-mmap-hd',subIndexes=['UI/Arrows/TextureIndex.json','Franchise/Glyphs/TextureIndex.json']))
            j(root/'TextureIndex.json',dict(schema=2,packs={'ui-artwork':{'index':'UI/TextureIndex.json'}}))
            cached=art.stock_dir(root,'ui-artwork')/Path(target).name;cached.parent.mkdir(parents=True);cached.write_bytes(stock)
            p=art.assemble(root)['ui-artwork'];first=p['archives'][target]
            self.assertEqual([i for i in range(len(art.members(stock)))if hd.member(stock,i)!=hd.member(first,i)],[40,41])
            with contextlib.redirect_stdout(io.StringIO()):
                art.stage(root,True);g0,_=art.committed.locate(root,art)
                art.stage(root,True);self.assertEqual(art.committed.locate(root,art)[0],g0)
                source=sources[1];source.unlink()
                art.stage(root,True);self.assertEqual(art.committed.locate(root,art)[0],g0)
                self.assertEqual(art.assemble(root)['ui-artwork']['archives'][target],first)
                im=Image.open(sources[0]).convert('RGBA');im.putpixel((11,10),(178,40,40,255));im.save(sources[0])
                p=art.assemble(root)['ui-artwork'];second=p['archives'][target]
                self.assertEqual([i for i in range(len(art.members(stock)))if hd.member(first,i)!=hd.member(second,i)],[40])
                art.stage(root,True);g1,_=art.committed.locate(root,art);self.assertNotEqual(g1,g0)
                sources[0].unlink();art.committed.rollback(root,art)
                self.assertEqual(art.committed.locate(root,art)[0],g0)
                self.assertEqual(art.assemble(root)['ui-artwork']['archives'][target],first)
                recovered=art.export_committed(root,'ui-artwork','40.png',root/'Recovery')
                with Image.open(recovered) as im:self.assertEqual(im.size,(128,128))
                self.assertEqual(export(root,'ui-artwork','41.png'),1)
                with Image.open(root/'UI/Original/41.png') as im:self.assertEqual(im.size,(32,32))
                self.assertEqual(art.committed.locate(root,art)[0],g0)
                # Duplicate shared native slot must fail explicitly.
                part=root/'Franchise/Glyphs/TextureIndex.json';d=art.read_json(part);d['textures'][0]['member']=40;d['textures'][0]['nativeMemberSha256']=rows[0]['nativeMemberSha256'];j(part,d)
                with self.assertRaisesRegex(ValueError,'Duplicate native slot ownership'):art.assemble(root)
    def test_release_guard(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(prefix='HD-policy-fixture-',dir=art.ART/art.BUILD_DATA) as td:
            root=Path(td);d=root/art.BUILD_DATA;d.mkdir();proof=root/'test-proof.json';proof.write_bytes(b'fixture proof')
            front=b'fixture FRONT_END';runtime='1'*64
            pack={'archives':{'data0/UIS_LIB_FRONT_END.dat':front}}
            deps={'runtimeSha256':runtime,'runtimeOwner':{'borderless-window':'1.0.0'}}
            policy=d/'UI Runtime Compatibility.json'
            with self.assertRaisesRegex(ValueError,'compatibility policy'):hd.release_dependencies(root,pack,deps)
            p={'schema':1,'status':'approved-runtime-static-native-predecessor','current_visual_test':False,'frontEndSha256':art.digest(front),'runtimeSha256':runtime,'evidence':{'test-proof.json':art.digest(proof.read_bytes())}}
            policy.write_bytes(art.dump(p))
            with patch.object(art,'REPO',root):
                self.assertEqual(hd.release_dependencies(root,pack,deps),[{'id':'borderless-window','version':'=1.0.0'}])
                with self.assertRaisesRegex(ValueError,'matching verified'):hd.release_dependencies(root,pack,{**deps,'runtimeSha256':'2'*64})
                with self.assertRaisesRegex(ValueError,'matching verified'):hd.release_dependencies(root,{'archives':{'data0/UIS_LIB_FRONT_END.dat':b'changed'}},deps)
                with self.assertRaisesRegex(ValueError,'matching verified'):hd.release_dependencies(root,pack,{**deps,'runtimeOwner':{}})
                proof.write_bytes(b'mutated')
                with self.assertRaisesRegex(ValueError,'evidence changed'):hd.release_dependencies(root,pack,deps)
if __name__=='__main__':unittest.main()
