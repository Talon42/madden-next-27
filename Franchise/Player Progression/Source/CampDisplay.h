#pragma once
#include <array>
#include <cstdint>
#include <cstring>
#include <map>
#include <tuple>
#include <istream>
#include <ostream>

namespace CampDisplay {
constexpr unsigned Fields=20,Limit=4096,Minimum=1200;
constexpr std::uint32_t Four(char a,char b,char c,char d){
    return static_cast<unsigned char>(a)|(static_cast<std::uint32_t>(static_cast<unsigned char>(b))<<8)|
      (static_cast<std::uint32_t>(static_cast<unsigned char>(c))<<16)|(static_cast<std::uint32_t>(static_cast<unsigned char>(d))<<24);
}
constexpr std::array<std::uint32_t,Fields> Codes={
    Four('P','O','V','R'),Four('P','S','P','D'),Four('P','S','T','R'),Four('P','A','W','R'),
    Four('P','A','G','I'),Four('P','A','C','C'),Four('P','C','T','H'),Four('P','C','A','R'),
    Four('P','J','M','P'),Four('P','B','T','K'),Four('P','T','A','K'),Four('P','T','H','P'),
    Four('P','T','H','A'),Four('P','P','B','K'),Four('P','R','B','K'),Four('P','K','P','R'),
    Four('P','K','A','C'),Four('P','S','T','A'),Four('P','I','N','J'),Four('P','T','G','H')
};
constexpr int Index(std::uint32_t code){for(unsigned i=0;i<Fields;++i)if(Codes[i]==code)return static_cast<int>(i);return -1;}
struct Identity {
    int id{},poid{},birth{},entry{};
    bool operator<(const Identity& b) const {return std::tie(id,poid,birth,entry)<std::tie(b.id,b.poid,b.birth,b.entry);}
    bool operator==(const Identity& b) const {return id==b.id&&poid==b.poid&&birth==b.birth&&entry==b.entry;}
};
using Ratings=std::array<unsigned char,Fields>;
struct Row {Identity key;Ratings ratings;};
static_assert(sizeof(Row)==36,"display record layout");
struct Header {
    char magic[8];std::uint64_t saveHash,seed;int year;unsigned kind,n,reserved;
};
static_assert(sizeof(Header)==40,"display header layout");
enum class Opening : unsigned { None,Camp,PreseasonNoCamp };
struct Tape {
    int year=-1;std::uint64_t seed=0;Opening kind=Opening::None;
    std::map<Identity,Ratings> rows;
    bool Complete() const{return year>=0&&year<30&&kind!=Opening::None&&rows.size()>=Minimum&&rows.size()<=Limit;}
    int Value(const Identity& key,int index) const{
        if(!Complete()||index<0||index>=static_cast<int>(Fields))return -1;
        const auto i=rows.find(key);return i==rows.end()?-1:i->second[static_cast<unsigned>(index)];
    }
};
inline bool ValidIdentity(const Identity& k,int year){
    return year>=0&&year<30&&k.id>=0&&k.id<32768&&k.poid>=0&&k.poid<65536&&
      year-k.birth>=18&&year-k.birth<=60&&year-k.entry>=0&&year-k.entry<=31;
}
inline bool ValidRow(const Row& r,int year){
    if(!ValidIdentity(r.key,year))return false;
    for(auto v:r.ratings)if(v>99)return false;
    return true;
}
inline Opening OpeningPhase(int year,int phase,int kind,int week,unsigned option){
    if(year<0||year>=30||week!=0)return Opening::None;
    if(option==1&&phase==10&&kind==200)return Opening::Camp;
    if(option==0&&phase==9&&kind==0)return Opening::PreseasonNoCamp;
    return Opening::None;
}
inline bool ActiveView(int phase,int kind,int week){
    if(phase==10&&kind==200&&week==0)return true;
    if(phase==9&&kind==0&&week>=0&&week<=2)return true;
    if(phase!=0)return false;
    if(kind==25&&week>=0&&week<=17)return true;
    return (kind==50&&week==18)||(kind==75&&week==19)||(kind==100&&week==20)||(kind==125&&week==21)||(kind==150&&week==22);
}
inline std::uint64_t Check(const void* p,std::size_t n,std::uint64_t h=1469598103934665603ull){
    const auto* b=static_cast<const unsigned char*>(p);for(std::size_t i=0;i<n;++i){h^=b[i];h*=1099511628211ull;}return h;
}
// NPRT003 embeds this mandatory section immediately after the original
// mechanical checksum. Even unavailable history has an explicit empty section.
// Native save digest and mechanical seed must match exactly on both sides.
inline bool Packable(const Tape& t,std::uint64_t lineage){
    if(!t.Complete()||!lineage||t.seed!=lineage||(t.kind!=Opening::Camp&&t.kind!=Opening::PreseasonNoCamp))return false;
    for(const auto& p:t.rows)if(!ValidRow(Row{p.first,p.second},t.year))return false;
    return true;
}
inline bool EncodeSection(std::ostream& f,const Tape* tape,std::uint64_t saveHash,std::uint64_t lineage){
    if(!saveHash||!lineage)return false;
    const bool include=tape&&Packable(*tape,lineage);
    Header h{};std::memcpy(h.magic,"NPDISP02",8);h.saveHash=saveHash;h.seed=lineage;h.year=-1;
    if(include){h.year=tape->year;h.kind=static_cast<unsigned>(tape->kind);h.n=static_cast<unsigned>(tape->rows.size());}
    f.write(reinterpret_cast<const char*>(&h),sizeof h);auto sum=Check(&h,sizeof h);
    if(include)for(const auto& p:tape->rows){
        Row r{p.first,p.second};f.write(reinterpret_cast<const char*>(&r),sizeof r);sum=Check(&r,sizeof r,sum);
    }
    f.write(reinterpret_cast<const char*>(&sum),sizeof sum);return !!f;
}
inline bool DecodeSection(std::istream& f,std::uint64_t saveHash,std::uint64_t lineage,Tape& t){
    Header in{};Tape p{};
    f.read(reinterpret_cast<char*>(&in),sizeof in);
    if(!f||std::memcmp(in.magic,"NPDISP02",8)||!lineage||!saveHash||in.seed!=lineage||in.saveHash!=saveHash||in.reserved)return false;
    const bool empty=in.year==-1&&in.kind==0&&in.n==0;
    if(!empty&&(in.year<0||in.year>=30||(in.kind!=1&&in.kind!=2)||in.n<Minimum||in.n>Limit))return false;
    auto sum=Check(&in,sizeof in);
    if(!empty){
        p.year=in.year;p.seed=in.seed;p.kind=static_cast<Opening>(in.kind);
        for(unsigned i=0;i<in.n;++i){
            Row r{};f.read(reinterpret_cast<char*>(&r),sizeof r);
            if(!f||!ValidRow(r,in.year)||!p.rows.emplace(r.key,r.ratings).second)return false;
            sum=Check(&r,sizeof r,sum);
        }
        if(!p.Complete())return false;
    }
    std::uint64_t got=0;f.read(reinterpret_cast<char*>(&got),sizeof got);
    char extra{};if(!f||got!=sum||f.get(extra)||!f.eof())return false;
    t=std::move(p);return true;
}
}

