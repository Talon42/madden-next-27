#include "../Source/ExtensionDim.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>
using namespace ManualExtensionDim;
Text T(const char* s){Text t{};t.len=static_cast<unsigned>(std::strlen(s));std::memcpy(t.bytes,s,t.len+1);return t;}
int main(){
 unsigned scopes=0,maps=0,locks=0,negatives=0;
 constexpr Ptr base=0x10000000,ctx=0x20000000;
 for(unsigned old=0;old<=8;++old)for(unsigned total=0;total<=8;++total)for(unsigned live=0;live<2;++live){
  Scope s{base,73,4,2026,200,0,old,total,live!=0};
  bool good=live&&old>=1&&old<=7&&total<=7&&((old==7&&total==7)||(old<7&&total>old));assert(Valid(s)==good);++scopes;
  Table m{};m.Begin(s);assert(!m.Complete(s));if(!good)continue;++maps;
  for(unsigned r=0;r<Rows;++r)for(unsigned col=0;col<total;++col){
   unsigned n=r*Years+col;Ptr obj=base+0x8000+n*0x30,dest=base+0x20000+n*0x10;auto t=T("$12.34M");
   // Every formatted cell can have identical text and shared temporary source: role from proven native ordinal only.
   m.Arm(s,r,col,0x30000000,r==HeaderRow?0x40000000:0,t);
   assert(m.Bind(s,ctx,true,base+(r==HeaderRow?HeaderIP:CellIP),obj,dest,0x30000000,0x40000000,t));
   if(r!=Rows-1||col!=total-1)assert(!m.Complete(s));
  }
  assert(m.Complete(s));
  for(unsigned r=0;r<Rows;++r)for(unsigned col=0;col<Years;++col){
   unsigned n=r*Years+col;Ptr obj=base+0x8000+n*0x30,dest=base+0x20000+n*0x10;auto t=T("$12.34M");
   assert(m.Locked(s,ctx,true,obj,dest,t)==(col<old));++locks;
   for(unsigned k=0;k<11;++k){Scope q=s;Ptr cx=ctx,ob=obj,ds=dest;bool active=true;auto tx=t;
    switch(k){case 0:q.visible=false;break;case 1:++q.id;break;case 2:++q.team;break;case 3:++q.year;break;case 4:++q.phase;break;case 5:++q.week;break;case 6:++q.scene;break;case 7:++cx;break;case 8:active=false;break;case 9:++ds;break;case 10:tx=T("$99.9M");break;}
    assert(!m.Locked(q,cx,active,ob,ds,tx));++negatives;
   }
  }
  for(unsigned k=0;k<13;++k){Table x{};x.Begin(s);auto t=T("2026");x.Arm(s,HeaderRow,0,0x3000,0x4000,t);Ptr cx=ctx,ip=base+HeaderIP,obj=base+0x8000,dest=0x5000,src=0x3000,desc=0x4000;bool active=true;auto tx=t;
   switch(k){case 0:cx=0;break;case 1:active=false;break;case 2:++ip;break;case 3:obj=base+SceneBytes-0x27;break;case 4:obj=base-1;break;case 5:dest=0;break;case 6:++src;break;case 7:++desc;break;case 8:tx=T("2027");break;case 9:x.Arm(s,HeaderRow,1,src,desc,t);break;case 10:x.Reset();break;case 11:x.token={};break;case 12:x.Fail();break;}
   assert(!x.Bind(s,cx,active,ip,obj,dest,src,desc,tx));assert(!x.Complete(s));++negatives;
  }
  Table duplicate{};duplicate.Begin(s);auto t=T("a");duplicate.Arm(s,0,0,1,0,t);assert(duplicate.Bind(s,ctx,true,base+CellIP,base+0x8000,2,1,0,t));duplicate.Arm(s,1,0,1,0,t);assert(!duplicate.Bind(s,ctx,true,base+CellIP,base+0x8000,3,1,0,t));++negatives;
  m.Reset();assert(!m.Complete(s));
 }
 unsigned colors=0;
 for(unsigned exp=0;exp<=127;++exp)for(unsigned mant=0;mant<0x800000;mant+=8191){unsigned bits=(exp<<23)|mant;if(bits>0x3f800000)continue;float f;std::memcpy(&f,&bits,4);float half=f*0.5f;unsigned expected;std::memcpy(&expected,&half,4);assert(Half(bits)==expected);unsigned c[]={bits,bits,bits,0x3f800000};assert(Attenuate(c)&&c[0]==expected&&c[1]==expected&&c[2]==expected&&c[3]==0x3f800000);++colors;}
 for(unsigned bad:{0x80000000u,0xbf800000u,0x3f800001u,0x7f800000u,0x7fc00000u})for(unsigned i=0;i<4;++i){unsigned c[]={0x3f800000,0x3f800000,0x3f800000,0x3f800000};c[i]=bad;auto old=c[i];assert(!Attenuate(c)&&c[i]==old&&c[(i+1)%4]==0x3f800000);++negatives;}
 std::printf("PASS scopes=%u maps=%u locked/new/hidden=%u negative=%u color=%u\n",scopes,maps,locks,negatives,colors);
}

