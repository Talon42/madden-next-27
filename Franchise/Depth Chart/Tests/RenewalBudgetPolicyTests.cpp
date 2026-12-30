
#include "../Source/RenewalBudgetPolicy.h"
#include <cassert>
#include <cstdio>
using namespace RenewalBudgetPolicy;
Context sample(unsigned room,unsigned pickCost,unsigned holes) {
 Context c{};c.valid=true;c.club=11;c.cap=50000;c.pay=c.cap-room;c.picks=7;c.pickCost=pickCost;c.floor=141;
 for(unsigned i=0;i<Groups;i++){c.mins[i]=2;c.counts[i]=2;}
 while(holes){for(unsigned i=0;i<Groups&&holes;++i){if(c.counts[i]){--c.counts[i];--holes;}}}return c;
}
int main(){
 // Illustrative exact native-unit boundary counterparts of LogicTest and SIM056.
 auto miami=sample(5152,1670,8);assert(Refuse(miami,3,miami.pay+4768,true,true,true));
 auto reversed=sample(4718,1670,8);assert(Refuse(reversed,3,reversed.pay+4334,true,true,true));
 auto buf=sample(0,1127,6);assert(!Refuse(buf,3,buf.pay-200,false,true,true)); // savings unaltered
 auto car=sample(2158,1266,8);car.floor=94;assert(Refuse(car,3,car.pay+1073,true,true,true));
 auto healthy=sample(22685,2281,11);healthy.floor=94;assert(!Refuse(healthy,3,healthy.pay+339,true,true,true));
 auto draftFree=sample(100,0,0);draftFree.picks=0;assert(!Refuse(draftFree,3,draftFree.pay+100,true,true,true));
 auto exactNeeded=sample(100,0,1);exactNeeded.picks=0;exactNeeded.floor=100;
 assert(!Refuse(exactNeeded,0,exactNeeded.pay+100,true,true,true)); // a required fill pays its minimum, no feasibility worsens
 assert(Refuse(exactNeeded,1,exactNeeded.pay+100,true,true,true)); // optional extra
 auto already=sample(100,200,9);already.floor=100;assert(!Refuse(already,0,already.pay+90,true,true,true)); // vacancy saving outweighs new expense
 auto c=sample(1700,1670,7);c.floor=141;assert(!Refuse(c,0,c.pay+1,true,true,true)); // between bounds allowed
 assert(!Refuse(car,3,car.pay+1073,false,true,true)); // active untouched
 assert(!Refuse(car,3,car.pay+1073,true,false,true)); // holdout/tag
 assert(!Refuse(car,3,car.pay+1073,true,true,false)); // native rejection
 car.valid=false;assert(!Refuse(car,3,car.pay+1073,true,true,true)); // snapshot failure
 std::puts("budget policy cases passed");
}

