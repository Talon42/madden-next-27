#pragma once
#include <climits>
#include <cstdint>
#include <cstring>

struct AwardRow {
    unsigned poid;
    const char* first;
    const char* last;
    unsigned char counts[4];
};
inline int AwardSlot(unsigned first, unsigned second=UINT_MAX) {
    if (second==UINT_MAX) return first==0 ? 0 : first==14 ? 1 : -1;
    return first==1 && second==2 ? 2 : first==3 && second==4 ? 3 : -1;
}
template <size_t N>
const AwardRow* FindAwardRow(const AwardRow (&rows)[N],unsigned poid,const char* first,const char* last) {
    size_t lo=0, hi=N;
    while(lo<hi) {
        const size_t mid=lo+(hi-lo)/2;
        if(rows[mid].poid<poid) lo=mid+1;
        else hi=mid;
    }
    if(lo==N || rows[lo].poid!=poid || std::strcmp(rows[lo].first,first) || std::strcmp(rows[lo].last,last))
        return nullptr;
    return &rows[lo];
}
inline int AddOpeningAwards(int count,unsigned extra) {
    return count>=0 && extra<=22 && count<=INT_MAX-static_cast<int>(extra) ? count+static_cast<int>(extra) : count;
}
