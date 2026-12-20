"""Pin stock top-row buttons, their event bindings and label setters."""
from pathlib import Path
import runpy,struct,sys
v=runpy.run_path(str(Path(__file__).with_name('verify-menu-routes.py')))
def check(data):
    v['verify'](data)
    s=v['member'](v['member'](data,16),7)
    def events(i):
        base,_,_,n,p=struct.unpack_from('<5I',s,48+20*i)
        return base,dict(struct.iter_unpack('<II',s[p:p+8*n]))
    _,_,_,n,p=struct.unpack_from('<5I',s,48+20*1348)
    bindings=list(struct.iter_unpack('<II',s[p:p+n*8]))
    buttons=[i for tag,i in bindings if tag==0xffffc000 and i>=1361]
    assert buttons==list(range(1361,1412,5))
    for ordinal,i in enumerate(buttons,1):
        a,ev=events(i)
        assert ev[0xffffc000]==i+1
        handler=dict(bindings)[0x170000+i]
        expected=b'\x41'+v['literal'](ordinal)+bytes.fromhex('10 fc ff ff ff 1a 43 37 a6 0a 00 42 42 42 44')
        assert s[handler:handler+21]==expected
        case=0xaad62+(ordinal-1)*13
        assert s[case:case+6]==b'\x41'+v['literal'](ordinal)
        setter=case+13+struct.unpack_from('<i',s,case+8)[0]
        assert s[setter+7]==87 and s[setter+14:setter+19]==bytes.fromhex('43 a5 95 0a 00')
        print(i,v['get_label'](s,227+ordinal),hex(handler),hex(v['u32'](s,setter+8)),struct.unpack_from('<ff',s,a+8))
if __name__=='__main__':check(Path(sys.argv[1]).read_bytes())
