from pathlib import Path
import re,sys
P=Path(__file__).resolve().parents[1];s=(P/'Source/ReplacementProgression.cpp').read_text()
assert len(sys.argv)==2, 'usage: generate_ledger_tests.py <generated cpp under repository Build Output>'
output=Path(sys.argv[1]).resolve();repo=P.parents[1];assert output.is_relative_to(repo) and 'Build Output' in output.relative_to(repo).parts and output.suffix=='.cpp'
output.parent.mkdir(parents=True,exist_ok=True)
def function(name):
 m=re.search(r'(?m)^[^\n]*\b'+name+r'\([^;{}]*\)\s*\{',s);assert m,name
 a=m.start();p=m.end();d=1
 while d:
  if s[p]=='{':d+=1
  if s[p]=='}':d-=1
  p+=1
 return s[a:p]
header=s[s.index('struct Header {'):s.index('std::filesystem::path Slot(')]
code='''// Generated from exact candidate production functions. See generate_ledger_tests.py.
#include "ReplacementModel.h"
#include "ReplacementSavePair.h"
#include "CampDisplay.h"
#include <array>
#include <map>
#include <vector>
#include <string>
#include <sstream>
#include <cassert>
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <cctype>
#include <utility>
#include <initializer_list>
using namespace NewProgression;
struct Team {int def{},off{},ol{},qb{},db{},dl{};};
std::array<Team,32> teamRef{};
std::map<std::uint64_t,State> states;
int yearState=-1,lastAged=-1,globalStage=-1;
std::uint64_t seed=0;
Path saveDir,activeSlot;
CampDisplay::Tape displayTape{};
bool displayHooksReady=true;
'''+function('FileHash')+'\n'+header+'\n'+'\n'.join(function(n)for n in ('Slot','Check','KnownLedgerMagic','SaveState','LoadState','ValidPair','FixBackupLineage'))+r'''
std::string Read(const Path& p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),std::istreambuf_iterator<char>()};}
void Write(const Path& p,const std::string& b){std::ofstream f(p,std::ios::binary|std::ios::trunc);f.write(b.data(),b.size());f.flush();assert(f);}
void Native(const Path& p,const char* b){Write(p,b);assert(Exists(p));}
CampDisplay::Tape TapeFor(unsigned yr,std::uint64_t lineage,unsigned rating){
 CampDisplay::Tape t{};t.year=static_cast<int>(yr);t.seed=lineage;t.kind=CampDisplay::Opening::Camp;
 for(int i=0;i<1200;++i){CampDisplay::Ratings r{};r.fill(static_cast<unsigned char>(rating));t.rows.emplace(CampDisplay::Identity{i,i+100,static_cast<int>(yr)-25,static_cast<int>(yr)-2},r);}
 assert(t.Complete());return t;
}
void Init(std::uint64_t lineage,int year,unsigned rating){
 seed=lineage;yearState=year;lastAged=year;globalStage=2;states.clear();teamRef={};
 for(unsigned i=1;i<=15;++i){State x{};x.key=i;x.year=year;x.pos=1;x.age=25;x.exp=2;x.ovr=80;x.stage=2;x.base.fill(75);x.last.fill(1);x.work=.8;x.score=.25;x.rate=.4;x.performance=2;states.emplace(x.key,x);}
 teamRef[3]={70,81,79,84,80,71};displayTape=TapeFor(static_cast<unsigned>(year),lineage,rating);
}
CampDisplay::Tape ReadGood(const Path& p,const Path& l,std::uint64_t lineage,unsigned oldRating){
 Header h{};std::map<std::uint64_t,State> m;CampDisplay::Tape t{};assert(LoadState(p,l,h,m,&t)&&h.seed==lineage);
 assert(t.Complete()&&t.seed==lineage&&t.rows.begin()->second[0]==oldRating);return t;
}
std::string V2Mechanical(const std::string& b){
 Header h{};std::memcpy(&h,b.data(),sizeof h);const size_t n=sizeof h+sizeof(State)*h.n;assert(b.size()>=n+8);
 auto v=b.substr(0,n+8);std::memcpy(&v[0],"NPRT002",8);auto sum=Check(v.data(),n);std::memcpy(&v[n],&sum,8);return v;
}
void FixDisplaySum(std::string& b,size_t offset){const auto sum=CampDisplay::Check(b.data()+offset,b.size()-offset-8);std::memcpy(&b[b.size()-8],&sum,8);}
void Reject(const Path& p,const Path& l,const std::string& b){Write(l,b);Header h{};std::map<std::uint64_t,State> m;CampDisplay::Tape t{};assert(!LoadState(p,l,h,m,&t));}
int wmain(int argc,wchar_t** argv){
 assert(argc>=2);Path root=argv[1];assert(!std::filesystem::exists(root));std::filesystem::create_directories(root);saveDir=root/L"Saved";assert(!std::filesystem::exists(saveDir)&&EnsureStorage(saveDir)&&SafeDirectory(saveDir)&&SafeDirectory(StorageDir(saveDir)));
 const auto one=Slot("TestSim.fra"),two=Slot("Rename.fra"),third=Slot("Save As.fra"),zero=Slot("NoCamp.fra"),old=Slot("Legacy.fra");
 assert(one.filename()==L"TestSim.fra"&&Ledger(one).filename()==L"TestSim.progression"&&Backup(Ledger(one)).filename()==L"TestSim.progression.bak"&&NativeBackup(one).filename()==L"TestSim.fra.bak");
 assert(Slot("TestSim")==one&&Slot("TestSim.fra.fra").empty()&&Slot("TestSim.FRA.FRA").empty()&&Slot("../outside").empty());
 std::wstring sl,tail;
 for(auto s:OwnedSuffixes()){const auto p=OwnedPath(one,s);assert(OwnedName(p.filename().wstring(),sl,tail)&&Lower(sl)==L"testsim.fra"&&tail==s);}
 for(auto n:{L"TestSim.fra.progression",L"TestSim.fra.progression.bak",L"TestSim.fra.progression.display",L"TestSim.progression.display",L".progression",L"foo.txt"})assert(!OwnedName(n,sl,tail));
 Native(one,"first native generation");Init(551,1,71);assert(SaveState(one)&&ValidPair(one,Ledger(one)));auto original=Read(Ledger(one));assert(original.substr(0,8)==std::string("NPRT003",8));
 auto v2=V2Mechanical(original);assert(v2.size()==808+15*216+8);assert(original.size()==v2.size()+40+1200*36+8);ReadGood(one,Ledger(one),551,71);
 const auto corrupt=root/L"Corrupt.progression";unsigned rejects=0;
 for(size_t pos:{size_t(0),size_t(8),size_t(24),size_t(808),v2.size()-1,v2.size(),v2.size()+8,v2.size()+16,v2.size()+24,v2.size()+32,v2.size()+40,original.size()-1}){auto b=original;b[pos]^=1;Reject(one,corrupt,b);++rejects;}
 for(auto b:{original.substr(0,original.size()-1),original.substr(0,v2.size()),original+"X",v2+"X"}){Reject(one,corrupt,b);++rejects;}
 // Even rechecksummed forged display identities, duplicated rows, digest,
 // lineage, count and rating outside the domain cannot be loaded.
 for(unsigned i=0;i<7;++i){auto b=original;size_t at=v2.size();
  if(i==0)b[at+8]^=1; // native hash
  if(i==1)b[at+16]^=1; // mechanical seed
  if(i==2)b[at+28]=3; // kind
  if(i==3)b[at+36]=1; // reserved
  if(i==4)std::memcpy(&b[at+40+36],&b[at+40],36); // duplicate identity
  if(i==5)b[at+40+16]=100; // rating
  if(i==6)b[at+40+3]=static_cast<char>(0xff); // invalid PGID
  FixDisplaySum(b,at);Reject(one,corrupt,b);++rejects;
 }
 // Old mechanical wire format is accepted strictly and has no fabricated baseline.
 Write(corrupt,v2);Header h{};std::map<std::uint64_t,State> m;auto absent=displayTape;assert(LoadState(one,corrupt,h,m,&absent)&&!absent.Complete()&&m.size()==15);
 // Verify whole file overwrite and fallback, including old display tape.
 assert(PrepareOverwrite(one,ValidPair));Native(one,"second native generation");displayTape=TapeFor(1,551,82);assert(SaveState(one));ReadGood(one,Ledger(one),551,82);
 auto second=Read(Ledger(one));assert(Read(Backup(Ledger(one)))==original);Write(Ledger(one),second.substr(0,second.size()-1));assert(!ValidPair(one,Ledger(one))&&RestorePair(one,ValidPair)&&Read(Ledger(one))==original);ReadGood(one,Ledger(one),551,71);
 // Exact explicit rename moves current and backup, no .fra.progression generated.
 assert(MoveFileExW(one.c_str(),two.c_str(),MOVEFILE_WRITE_THROUGH));assert(RenameStorage(saveDir,one.filename().wstring(),two.filename().wstring(),ValidPair));assert(!Exists(Ledger(one))&&Read(Ledger(two))==original&&Read(Backup(Ledger(two)))==original);ReadGood(two,Ledger(two),551,71);
 // Save As over another lineage selects original active source recovery history.
 Native(third,"different old franchise");Init(999,1,44);assert(SaveState(third)&&PrepareOverwrite(third,ValidPair));activeSlot=two;seed=551;displayTape=TapeFor(1,551,73);Native(third,"save as new generation");assert(SaveState(third)&&FixBackupLineage(third));ReadGood(third,Ledger(third),551,73);ReadGood(NativeBackup(third),Backup(Ledger(third)),551,71);
 // Unavailable or wrong-lineage display remains exact empty section, mechanics available.
 Native(zero,"no baseline franchise");displayTape=TapeFor(1,999,55);assert(SaveState(zero)&&ValidPair(zero,Ledger(zero)));auto z=Read(Ledger(zero));assert(z.size()==V2Mechanical(z).size()+48&&z.substr(z.size()-48,8)=="NPDISP02");h={};m.clear();assert(LoadState(zero,Ledger(zero),h,m,&absent)&&!absent.Complete());
 // Legacy .fra.progression predecessor and its native backup must not be cleaned.
 const auto predecessor=Suffix(StorageSlot(old),L".progression");Write(predecessor,"legacy archive untouched");Write(NativeBackup(old),"legacy backup untouched");
 assert(DeleteFileW(two.c_str()));auto cleaned=ReconcileStorage(saveDir,true,ValidPair);assert(cleaned.ok&&cleaned.removed>=1&&!Exists(Ledger(two))&&!Exists(Backup(Ledger(two)))&&!Exists(NativeBackup(two))&&Exists(predecessor)&&Exists(NativeBackup(old)));
 // Unambiguous external native rename can bind the verified short ledger.
 const auto moved=Slot("ExternalRename");assert(MoveFileExW(zero.c_str(),moved.c_str(),MOVEFILE_WRITE_THROUGH));auto rec=ReconcileStorage(saveDir,false,ValidPair);assert(rec.ok&&rec.renamed>=1&&ValidPair(moved,Ledger(moved))&&!Exists(Ledger(zero)));
 // Actual historical paired checkpoints: read v2, copy native bytes, rewrite v3,
 // mechanically identical header/record/checksum on every archived state.
 unsigned files=0,records=0;for(int i=2;i+1<argc;i+=2){Path native=argv[i],ledger=argv[i+1];Header q{};std::map<std::uint64_t,State> a;CampDisplay::Tape tape{};assert(LoadState(native,ledger,q,a,&tape)&&!tape.Complete());
  seed=q.seed;yearState=q.year;lastAged=q.aged;globalStage=q.stage;states=a;std::copy(std::begin(q.teams),std::end(q.teams),teamRef.begin());displayTape=TapeFor(static_cast<unsigned>(q.year<0?0:q.year),q.seed,77);
  const auto fixture=saveDir/(L"Archive"+std::to_wstring(files)+L".fra");assert(AtomicCopy(native,fixture)&&SaveState(fixture)&&ValidPair(fixture,Ledger(fixture)));auto newWire=Read(Ledger(fixture));assert(V2Mechanical(newWire)==Read(ledger));ReadGood(fixture,Ledger(fixture),seed,77);records+=q.n;++files;
 }
 std::vector<Path> generated;assert(Enumerate(StorageDir(saveDir),generated));for(const auto& p:generated){auto n=Lower(p.filename().wstring());assert(n.find(L".display")==std::wstring::npos);if(n!=Lower(predecessor.filename().wstring()))assert(n.find(L".fra.progression")==std::wstring::npos);}
 std::printf("PASS actual production SaveState/LoadState, %u malformed/rechecksummed rejects, overwrite/rollback/explicit and external rename/Save As lineage/delete/legacy isolation, %u archived v2 pairs %u mechanical State records byte-exact to v3; no display sidecars.\n",rejects,files,records);
}
'''
output.write_text(code)
print('Production-function extraction generated')
