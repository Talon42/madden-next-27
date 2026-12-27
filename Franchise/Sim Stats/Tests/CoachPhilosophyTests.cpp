#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <cstdio>
#include <cassert>
#include <initializer_list>
#include "../Source/DefensiveCandidate.inl"
using namespace CoachPhilosophyDisplay;
using namespace SimDefenseCandidate;
static int copies=0;
char* __cdecl TestCopy(char* d,const char* s,unsigned n){
    ++copies;unsigned i=0;for(;i+1<n&&s[i];++i)d[i]=s[i];d[i]=0;return d;
}
int main(){
    philosophyCopy=reinterpret_cast<std::uintptr_t>(TestCopy);
    philosophyTitle="Philosophy";philosophyBlank=" ";philosophyOffense="Offense:";philosophyDefense="Defense:";
    const char* off[3][3]={{"  Ball Control","  Run Heavy","  Aggressive Run"},{"  Controlled Mix","  Balanced Offense","  Aggressive Mix"},{"  Controlled Pass","  Pass Heavy","  Aggressive Pass"}};
    const char* def[3][3]={{"  Run Contain","  Run Stopping","  Run Pressure"},{"  Contain Defense","  Balanced Defense","  Pressure Defense"},{"  Coverage Defense","  Pass Focus","  Pass Pressure"}};
    int n=0;for(int t=-1;t<=101;++t)for(int a=-1;a<=101;++a){
        bool valid=t>=0&&t<=100&&a>=0&&a<=100;
        auto o=Offense(t,a);auto d=Defense(t,a);
        assert((o!=nullptr)==valid&&(d!=nullptr)==valid);
        if(valid){
            assert(!strcmp(o,off[t<=54?0:t>=60?2:1][a<=59?0:a>=70?2:1]));
            assert(!strcmp(d,def[t<=46?0:t>=55?2:1][a<=44?0:a>=56?2:1]));
            assert(Length(o)<=18&&Length(d)<=18);
        }++n;
    }
    const int otv[]={-1,0,54,55,59,60,100,101};
    const int oav[]={-1,0,59,60,69,70,100,101};
    const int dtv[]={-1,0,46,47,54,55,100,101};
    const int dav[]={-1,0,44,45,55,56,100,101};
    char buffer[8][64];
    std::uint32_t frame[27]{};
    for(unsigned i=0;i<8;++i)frame[18+i]=reinterpret_cast<std::uint32_t>(buffer[i]);
    unsigned ok=0,fail=0;
    for(int t:otv)for(int a:oav)for(int dt:dtv)for(int da:dav)for(unsigned cap:{0u,1u,18u,19u,64u,1025u})for(int rc:{0,23}){
        frame[12]=a;frame[13]=t;frame[14]=da;frame[15]=dt;frame[26]=cap;
        memset(buffer,0x5a,sizeof buffer);copies=0;
        bool expect=rc==0&&Offense(t,a)&&Defense(dt,da)&&cap<=1024&&cap>Length(Offense(t,a))&&cap>Length(Defense(dt,da));
        auto r=RenderPhilosophy(frame,rc);
        if(expect){
            assert(r==buffer[6]&&copies==12);
            assert(!strcmp(buffer[0],"Philosophy")&&!strcmp(buffer[1]," ")&&!strcmp(buffer[2],"Offense:")&&!strcmp(buffer[3],Offense(t,a))&&!strcmp(buffer[4]," ")&&!strcmp(buffer[5],"Defense:")&&!strcmp(buffer[6],Defense(dt,da))&&!strcmp(buffer[7]," "));++ok;
        }else{
            assert(!r&&!copies);for(auto& row:buffer)for(char c:row)assert(c==0x5a);++fail;
        }
    }
    // Null/overlap never partially changes outputs.
    frame[12]=65;frame[13]=57;frame[14]=50;frame[15]=50;frame[26]=64;
    frame[18+7]=frame[18];copies=0;assert(!RenderPhilosophy(frame,0)&&!copies);
    frame[18+7]=0;assert(!RenderPhilosophy(frame,0)&&!copies);
    std::printf("PASS %d exhaustive pairs each table; %u success frame and %u fallback frame tests; 2 invalid pointer cases\n",n,ok,fail);
}



