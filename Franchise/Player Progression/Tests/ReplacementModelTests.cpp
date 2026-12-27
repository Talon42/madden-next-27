#include "../Source/ReplacementModel.h"
#include "../Source/ReplacementSavePair.h"
#include <fstream>
#include <cassert>
#include <iostream>
using namespace NewProgression;
static void ObservedPracticeTests(){
 // Exactly the native read limits; no guessed zero on invalid extraction.
 assert(sizeof(State)==216);
 assert(ObservedPracticeUse(0,0.)==0.);
 assert(ObservedPracticeUse(250,0.)==1.);
 assert(ObservedPracticeUse(0,12.)==1.);
 assert(ObservedPracticeUse(63,0.)>.25);
 assert(ObservedPracticeUse(0,3.)==.25);
 assert(ObservedPracticeUse(511,18.)==1.);
 assert(ObservedPracticeUse(-1,0.)<0.&&ObservedPracticeUse(512,0.)<0.);
 assert(ObservedPracticeUse(0,-1.)<0.&&ObservedPracticeUse(0,NAN)<0.);
 Player first{};first.id=1325;first.poid=1055;first.team=6;first.pos=16;first.age=24;first.exp=1;first.ovr=68;
 first.traits={60,85,88,87,51,59,38,21,15,35,30,33,48,23,25,85,70,85,70};
 auto run=[&](Player p,double rate,double use){
    State s=Start(p,0,503);s.rate=rate;
    for(int stage=0;stage<=3;++stage)assert(BookGrade(p,s,stage,0.,0.,503,false,true,true,83,use));
    return std::make_pair(p,s);
 };
 auto legacy=run(first,48.,-1.);auto noPlay=run(first,48.,0.);auto played=run(first,48.,.25);
 assert(noPlay.first.traits[Aw]<legacy.first.traits[Aw]);
 assert(played.first.traits==legacy.first.traits&&played.second.last==legacy.second.last);
 assert(noPlay.second.rate==legacy.second.rate&&noPlay.second.performance==legacy.second.performance);
 auto negative=run(first,-1.,0.);auto negativeLegacy=run(first,-1.,-1.);
 assert(negative.first.traits==negativeLegacy.first.traits);
 first.ovr=85;assert(run(first,48.,0.).first.traits==run(first,48.,-1.).first.traits);
 first.ovr=68;first.pos=19;assert(run(first,48.,0.).first.traits==run(first,48.,-1.).first.traits);
 State s=Start(first,0,503);assert(!BookGrade(first,s,0,0.,0.,503,false,true,true,83,-.5));
 assert(!BookGrade(first,s,0,0.,0.,503,false,true,true,83,1.01));assert(s.stage==-1);
}
int main(){
 ObservedPracticeTests();
 Player p{};p.id=13;p.poid=161;p.team=2;p.pos=0;p.age=22;p.exp=0;p.ovr=70;p.traits.fill(70);
 auto k=Key(p,0);p.team=14;assert(Key(p,0)==k);p.age++;p.exp++;assert(Key(p,1)==k);p.exp=0;assert(Key(p,1)!=k);p.age=22;p.exp=0;
 auto s=Start(p,0,503);auto old=s;Evidence zero{};
 assert(Book(p,s,0,zero,503));auto v=p.traits;assert(!Book(p,s,0,zero,503));assert(v==p.traits);
 for(int i=1;i<4;++i)assert(Book(p,s,i,zero,503));
 assert(std::abs(s.work-.8)<1e-9);assert(s.performance==0);
 auto clone=p;auto st=s;assert(Book(clone,st,4,zero,503));assert(clone.traits==p.traits);
 for(int i=0;i<21;++i)if(i!=2){p.pos=i;p.age=33;p.exp=10;p.traits.fill(90);auto prev=p.traits;Age(p,10,503);
  for(int n:{4,5,6,8,10,11,12,13,14,16})assert(p.traits[n]==prev[n]);
  for(int n:{0,1,2,3,7,9,15,17,18})assert(p.traits[n]<=prev[n]);}

 // Expanded ordinary development uses 100% of the same budget and changes
 // only the requested position/trait combinations.
 for(int pos=0;pos<21;++pos){
  auto a=Allocation(pos);double total=0.;for(auto slot:a){assert(slot.trait>=0&&slot.trait<19);total+=slot.share;}
  assert(std::abs(total-1.)<1e-12);
  if(pos!=1&&pos!=3&&pos!=16&&pos!=17&&pos!=18){
   auto b=Allocation(pos,false);for(int j=0;j<4;++j)assert(a[j].trait==b[j].trait&&a[j].share==b[j].share);
  }
 }
 for(int pos:{1,3,16,17,18}){
  Player a{};a.pos=pos;a.age=22;a.exp=0;a.ovr=70;a.traits.fill(60);a.id=pos;
  auto skillState=Start(a,0,503);skillState.rate=60.;assert(BookGrade(a,skillState,0,0,0,503));
  auto alloc=Allocation(pos);for(int trait=0;trait<19;++trait){
   bool allowed=false;for(auto slot:alloc)if(slot.trait==trait&&slot.share>0)allowed=true;
   if(!allowed)assert(a.traits[trait]==skillState.base[trait]);
  }
  assert(a.traits[5]>skillState.base[5]); // every newly expanded position can learn catching
 }
 // The native annual entry is reached at preseason exit but must not age.
 // Actual annual aging is still guarded against missed/duplicate regular windows.
 static_assert(AnnualPlan(true,true,9,0,false,0,-1,0)==AnnualAction::Native);
 static_assert(AnnualPlan(true,true,9,1,false,0,-1,0)==AnnualAction::Native);
 static_assert(AnnualPlan(true,true,0,0,false,0,-1,0)==AnnualAction::Native);
 static_assert(AnnualPlan(false,false,0,1,false,-1,-1,-1)==AnnualAction::Native);
 static_assert(AnnualPlan(true,false,0,1,false,0,-1,3)==AnnualAction::Block);
 static_assert(AnnualPlan(true,true,0,1,false,0,-1,0)==AnnualAction::Block);
 static_assert(AnnualPlan(true,true,0,1,false,0,-1,3)==AnnualAction::Replace);
 static_assert(AnnualPlan(true,true,0,1,false,0,0,3)==AnnualAction::Duplicate);
 static_assert(AnnualPlan(true,true,0,1,true,0,-1,3)==AnnualAction::Block);
 // Verify positional aging values, neutral wear onset and physical-only scope.
 static_assert(MobilityOnset(1,true)==26&&MobilityOnset(1,false)==25);
 static_assert(MobilitySlope(1,true)==.42&&MobilitySlope(1,false)==.32);
 static_assert(MobilityOnset(0,true)==30&&MobilityOnset(6,true)==31);
 static_assert(MobilityOnset(16,true)==27&&MobilityOnset(19,true)==32);
 static_assert(ThrowPowerOnset(0,true)==34&&ThrowPowerOnset(3,true)==32);
 static_assert(KickPowerOnset(19,true)==35&&KickPowerOnset(1,true)==34);
 for(int pos=0;pos<21;++pos)if(pos!=2){
   Player a{};a.pos=pos;a.age=MobilityOnset(pos,true);a.exp=5;a.id=pos+1;a.poid=pos+150;a.team=3;a.traits.fill(90);
   Age(a,5,503);for(int j:{1,2,3,15})assert(a.traits[j]==90);
 }
 // Trial46: no new state, no old-age loss of awareness or unrelated durability.
 assert(std::abs(Trial46Wear(.70)-.525)<1e-12);
 assert(std::abs(Trial46Wear(1.)-1.04)<1e-12);
 for(int pos=0;pos<21;++pos)if(pos!=2)for(int age:{22,28,30,31,34,37}){
  Player a{};a.pos=pos;a.id=pos+1;a.poid=pos+150;a.team=3;a.age=age;a.exp=std::max(0,age-22);a.traits.fill(90);
  auto b=a;auto prior=a;Age(a,15,503,true,46);Age(b,15,503,true,45);
  for(int i:{4,5,6,7,8,9,10,11,12,16,17,18})assert(a.traits[i]==b.traits[i]);
  if(!Trial46AgingPosition(pos))assert(a.traits==b.traits);
  if(pos<5||pos>9||age<=30)assert(a.traits[13]==prior.traits[13]&&a.traits[14]==prior.traits[14]);
  for(int i:{0,1,2,3,13,14,15})assert(a.traits[i]<=prior.traits[i]);
 }
 State young{};young.pos=4;young.rate=1;young.ovr=76;young.exp=1;assert(std::abs(Trial46LearningScale(young)-1.24)<1e-12);
 young.exp=3;assert(std::abs(Trial46LearningScale(young)-1.12)<1e-12);young.exp=5;assert(Trial46LearningScale(young)==1.);
 young.ovr=98;assert(Trial46LearningScale(young)==6.);young.ovr=99;assert(Trial46LearningScale(young)==1.);
 young.pos=19;young.ovr=98;assert(Trial46LearningScale(young)==1.);
 young.pos=4;young.rate=-1;assert(Trial46LearningScale(young)==1.);
 // Returned after missing regular W5: no retroactive work and no failure.
 p.pos=3;p.age=23;p.exp=1;p.ovr=75;p.traits.fill(75);
 auto gap=Start(p,1,503);assert(Book(p,gap,0,zero,503));
 const auto prior=gap.work;assert(Book(p,gap,2,zero,503));
 assert(std::abs(gap.work-prior-.15)<1e-9);assert(!Book(p,gap,2,zero,503));
 assert(Book(p,gap,4,zero,503));assert(!Book(p,gap,4,zero,503));
 // Bonus at a rating ceiling was never applied and must not be removed.
 p.traits.fill(99);auto cap=Start(p,1,503);cap.rate=0;
 assert(BookGrade(p,cap,0,0,0,503));
 assert(BookGrade(p,cap,1,4,2,503));assert(p.traits[5]==99&&cap.last[5]==0);
 assert(BookGrade(p,cap,2,4,-2,503));assert(p.traits[5]==99&&cap.last[5]==0);
 p.traits.fill(80);auto gain=Start(p,1,503);gain.rate=0;
 assert(BookGrade(p,gain,0,0,0,503));
 assert(BookGrade(p,gain,1,4,2,503));assert(p.traits[5]==81&&gain.last[5]==1);
 assert(BookGrade(p,gain,2,4,-2,503));assert(p.traits[5]==80&&gain.last[5]==0);
 // Ordered random streams must not alias when the year/purpose swap.
 assert(U(503,k,20,25)!=U(503,k,25,20));
 assert(U(503,k,20,20)!=U(503,k,25,25));
 for(int year=0;year<30;++year)for(int tag=10;tag<69;++tag)
    assert(U(503,k,year,tag)>0&&U(503,k,year,tag)<1);
 // Dedicated storage, verified save pair recovery, rename and deletion.
 auto test=std::filesystem::current_path()/L"replacement-pair-fixture";
 auto saved=test/L"Saved";std::filesystem::create_directories(saved);
 auto slot=saved/L"One.fra";assert(EnsureStorage(saved));
 auto led=Ledger(slot);assert(led.parent_path()==test/L"Progression"&&led.filename()==L"One.progression");
 auto write=[](const Path& path,const char* val){std::ofstream f(path,std::ios::binary|std::ios::trunc);f<<val;return static_cast<bool>(f);};
 auto read=[](const Path& path){std::ifstream f(path,std::ios::binary);return std::string(std::istreambuf_iterator<char>(f),{});};
 auto valid=[&](const Path& a,const Path& b){return Exists(a)&&Exists(b)&&!read(a).empty()&&read(a)==read(b);};
 assert(write(slot,"one")&&write(led,"one")&&valid(slot,led));
 assert(PrepareOverwrite(slot,valid));assert(valid(NativeBackup(slot),Backup(led)));
 assert(write(slot,"two"));assert(!valid(slot,led));assert(RestorePair(slot,valid));assert(read(slot)=="one"&&valid(slot,led));
 assert(PrepareOverwrite(slot,valid));assert(write(slot,"two")&&write(led,"two")&&valid(slot,led));
 assert(PrepareOverwrite(slot,valid));assert(write(led,"broken"));assert(RestorePair(slot,valid));assert(read(slot)=="two"&&valid(slot,led));
 // A native filesystem rename does not edit save bytes. All old metadata,
 // including the previous generation, now follows the verified new name.
 auto renamed=saved/L"Renamed.fra";std::filesystem::rename(slot,renamed);
 auto r=ReconcileStorage(saved,true,valid);
 assert(r.ok&&r.renamed==1&&!Exists(led)&&valid(renamed,Ledger(renamed)));
 assert(valid(NativeBackup(renamed),Backup(Ledger(renamed))));
 auto unrelated=StorageDir(saved)/L"notes.txt";assert(write(unrelated,"unrelated"));
 assert(std::filesystem::remove(renamed));
 r=ReconcileStorage(saved,true,valid);
 assert(r.ok&&r.removed==1&&!Exists(Ledger(renamed))&&!Exists(NativeBackup(renamed))&&Exists(unrelated));
 // Colocated short-name current-generation ledger is migrated, not regenerated.
 // Predecessor long-name files are not adopted or deleted.
 auto legacy=saved/L"Older.fra";auto oldLedger=Suffix(saved/legacy.stem(),L".progression");
 auto predecessor=Suffix(legacy,L".progression");assert(write(predecessor,"predecessor untouched"));
 auto personalBackup=Backup(legacy);assert(write(legacy,"legacy")&&write(oldLedger,"legacy")&&write(personalBackup,"unpaired native backup"));
 r=ReconcileStorage(saved,true,valid);
 assert(r.ok&&r.migrated==1&&!Exists(oldLedger)&&valid(legacy,Ledger(legacy))&&Exists(personalBackup));assert(std::filesystem::remove(personalBackup));
 assert(read(predecessor)=="predecessor untouched"&&std::filesystem::remove(predecessor));
 // A unique content match is required; duplicate saves cannot be silently
 // assigned an orphan ledger in enumeration order.
 auto d1=saved/L"Duplicate1.fra",d2=saved/L"Duplicate2.fra";
 assert(write(d1,"legacy")&&write(d2,"legacy"));
 assert(std::filesystem::remove(legacy));r=ReconcileStorage(saved,true,valid);
 assert(r.ambiguous==1&&Exists(Ledger(legacy))&&!Exists(Ledger(d1))&&!Exists(Ledger(d2)));
 assert(std::filesystem::remove(d2));r=ReconcileStorage(saved,true,valid);
 assert(r.renamed==1&&valid(d1,Ledger(d1)));

 // Rename over another franchise. The source ledger must replace the
 // previous destination history, and backup lineage must follow the source.
 auto source=saved/L"Source.fra",destination=saved/L"Destination.fra";
 assert(write(source,"source")&&write(Ledger(source),"source"));
 assert(write(destination,"destination")&&write(Ledger(destination),"destination"));
 assert(PrepareOverwrite(destination,valid));
 assert(MoveFileExW(source.c_str(),destination.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH));
 r=ReconcileStorage(saved,true,valid);assert(r.renamed==1&&r.ok);
 assert(read(Ledger(destination))=="source"&&!Exists(Ledger(source)));
 assert(!Exists(NativeBackup(destination))&&!Exists(Backup(Ledger(destination))));
 // Even if two identical native saves have different development seeds,
 // the explicit old/new notification resolves the true source.
 auto oldSource=saved/L"OldSource.fra",newTarget=saved/L"NewTarget.fra";
 auto lineage=[&](const Path& a,const Path& b){return Exists(a)&&Exists(b)&&read(b).rfind(read(a)+"|",0)==0;};
 assert(write(oldSource,"bytes")&&write(Ledger(oldSource),"bytes|seed1"));
 assert(write(newTarget,"bytes")&&write(Ledger(newTarget),"bytes|seed2"));
 assert(MoveFileExW(oldSource.c_str(),newTarget.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH));
 r=ReconcileStorage(saved,false,lineage);assert(r.ambiguous==1&&Exists(Ledger(oldSource)));
 assert(RenameStorage(saved,L"OldSource.fra",L"NewTarget.fra",lineage));
 assert(read(Ledger(newTarget))=="bytes|seed1"&&!Exists(Ledger(oldSource)));
 for(const auto& file:{destination,Ledger(destination),newTarget,Ledger(newTarget)})assert(std::filesystem::remove(file));

 for(const auto& file:{d1,Ledger(d1),unrelated})assert(std::filesystem::remove(file));
 assert(std::filesystem::remove(StorageDir(saved))&&std::filesystem::remove(saved)&&std::filesystem::remove(test));

 assert(Learning(503,k,4,4)==Learning(503,k,4,4));std::cout<<"replacement model invariants passed\n";
}
