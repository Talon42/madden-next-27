#include "../Source/KickoffPersonnel.h"
#include <fstream>
#include <iostream>

int main(int argc,char** argv) {
    using namespace KickoffPersonnel;
    if(argc!=2) return 2;
    std::ifstream in(argv[1]);
    int n=0,m=0,tested=0,errors=0;
    while(in>>n>>m) {
        std::vector<Player> roster;
        std::vector<Depth> depth;
        for(int i=0;i<n;++i) {
            Player p{};
            in>>p.id>>p.position>>p.kickReturn>>p.runBlock>>p.available;
            roster.push_back(p);
        }
        for(int i=0;i<m;++i) {
            Depth row{};
            in>>row.position>>row.rank>>row.id;
            depth.push_back(row);
        }
        Formation roles{};
        Unit expected{},actual{};
        for(auto& r:roles) in>>r.position>>r.rank;
        for(auto& p:expected) in>>p;
        if(!in || !Assign(roster,depth,roles,actual) || actual!=expected) {
            if(errors<5) std::cerr<<"Kickoff test mismatch: "<<tested+1<<", "<<n<<" players, "<<m<<" depth rows\n";
            ++errors;
        }
        ++tested;
    }
    // An unrecognized formation must leave the previous lineup untouched.
    Unit sentinel{};
    sentinel.fill(42);
    Unit unchanged=sentinel;
    if(Assign({}, {}, {}, unchanged) || unchanged!=sentinel) return 1;
    std::cout<<"Native kickoff policy: "<<tested-errors<<"/"<<tested<<" exact offline matches\n";
    return tested==192 && !errors ? 0 : 1;
}

