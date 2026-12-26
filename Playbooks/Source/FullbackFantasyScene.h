#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace FullbackUi {
constexpr std::uint32_t BreakdownSize=123844;
constexpr std::uint32_t BreakdownFbJump=0x1dd56;
constexpr std::uint32_t BreakdownSkip=0x1e20f;
constexpr unsigned char BreakdownHash[]{
    0xfd,0x5a,0x6a,0x92,0x15,0x6f,0x0d,0x39,0xa8,0xa9,0xdf,0x5b,0xb2,0xb9,0x9a,0x35,
    0xa4,0x8d,0xd5,0x2a,0xba,0xa9,0xc3,0x84,0x48,0xab,0xfa,0xec,0x18,0xcb,0xd2,0x82,
};

constexpr std::uint32_t BreakdownStrings=71896;
constexpr unsigned BreakdownFirstCell=147;
constexpr unsigned BreakdownLastCell=218;
// The ninth left display slot has an independent four-quad outline.
// Translation (197,488) in the native 800x600 scene places it at the
// empty bottom-left row. These quads are not shared with the right TOTAL.
constexpr std::uint32_t BreakdownUnusedOutlineTransform=0x6584;
constexpr std::uint32_t BreakdownUnusedOutlineRefs=0x29e8;
constexpr std::array<std::uint32_t,4> BreakdownUnusedOutline{
    0xc2c8,0xc314,0xc360,0xc3ac
};
constexpr std::array<std::array<std::int16_t,12>,4> BreakdownUnusedOutlineVertices{{
    {{-144,-48,0,3088,-48,0,3088,-32,0,-144,-32,0}},
    {{-144,224,0,3088,224,0,3088,240,0,-144,240,0}},
    {{-160,-48,0,-144,-48,0,-144,240,0,-160,240,0}},
    {{3072,-48,0,3088,-48,0,3088,240,0,3072,240,0}}
}};
constexpr std::uint32_t BreakdownOutlineColorOffset=20;
constexpr std::uint32_t BreakdownOutlineVertexOffset=52;
// Row references used by all four cells in each left-hand display row.
constexpr std::array<std::uint32_t,7> BreakdownLeftSlots{
    0x19bc,0x1a44,0x1acc,0x1b54,0x1bdc,0x1c64,0x1cec
};
constexpr std::uint32_t BreakdownRowArgument(unsigned slot) {
    return 0x1de24+0x38*slot+33;
}
inline std::uint32_t BreakdownWord(const unsigned char* p) {
    std::uint32_t value=0;
    std::memcpy(&value,p,sizeof(value));
    return value;
}
inline bool HideBreakdownRow(unsigned char* output,std::size_t length) {
    if(!output || length!=BreakdownSize) return false;
    constexpr unsigned char fbCase[]{0x41,0x10,2,0,0,0,0x36,0x10,0x39,0x01,0,0,0x3e};
    if(std::memcmp(output+BreakdownFbJump-7,fbCase,sizeof(fbCase)) ||
       std::memcmp(output+BreakdownSkip,"BBBBBBD",7) ||
       BreakdownWord(output+12)!=BreakdownStrings) return false;
    for(unsigned slot=2;slot<=8;++slot) {
        const auto ref=BreakdownRowArgument(slot);
        if(output[ref-1]!=0x57 || BreakdownWord(output+ref)!=BreakdownLeftSlots[slot-2] ||
           output[ref+4]!=0xf2 || output[ref+5]!=0xff) return false;
    }
    for(unsigned i=BreakdownFirstCell;i<=BreakdownLastCell;++i) {
        const auto* entry=output+BreakdownStrings+12*i;
        const bool label=(i-BreakdownFirstCell)%4==0;
        const auto* placeholder=label?"TOTAL1":"00";
        const std::uint32_t n=label?6:2;
        const std::uint32_t offset=BreakdownWord(entry+8);
        if(BreakdownWord(entry)!=1 || BreakdownWord(entry+4)!=n ||
           offset>length-n || std::memcmp(output+offset,placeholder,n)) return false;
    }
    // Verify the final left row's own transform, reference table and four
    // opaque white strips before changing any scene bytes. The black fill
    // quad at 0xc27c and all other row quads retain their original colors.
    if(BreakdownWord(output+0x350)!=BreakdownUnusedOutlineTransform ||
       BreakdownWord(output+BreakdownUnusedOutlineRefs-8)!=BreakdownUnusedOutlineTransform ||
       BreakdownWord(output+BreakdownUnusedOutlineTransform+8)!=0x43450000 ||
       BreakdownWord(output+BreakdownUnusedOutlineTransform+12)!=0x43f40000 ||
       BreakdownWord(output+BreakdownUnusedOutlineRefs-4)!=0xc27c) return false;
    for(unsigned i=0;i<BreakdownUnusedOutline.size();++i) {
        const auto at=BreakdownUnusedOutline[i];
        if(BreakdownWord(output+BreakdownUnusedOutlineRefs+i*4)!=at ||
           std::memcmp(output+at+BreakdownOutlineVertexOffset,
                       BreakdownUnusedOutlineVertices[i].data(),
                       sizeof(BreakdownUnusedOutlineVertices[i]))) return false;
        for(unsigned v=0;v<4;++v)
            if(BreakdownWord(output+at+BreakdownOutlineColorOffset+4*v)!=0xffffffffu) return false;
    }
    for(auto at:BreakdownUnusedOutline)
        for(unsigned v=0;v<4;++v)
            output[at+BreakdownOutlineColorOffset+4*v+3]=0;
    // A skipped renderer leaves the static placeholder visible unless the
    // scene's cell templates start blank. All real rows receive native text.
    for(unsigned i=BreakdownFirstCell;i<=BreakdownLastCell;++i) {
        const auto* entry=output+BreakdownStrings+12*i;
        std::memset(output+BreakdownWord(entry+8),' ',BreakdownWord(entry+4));
    }
    constexpr std::uint32_t rel=BreakdownSkip-(BreakdownFbJump+6);
    std::memcpy(output+BreakdownFbJump+1,&rel,sizeof(rel));
    // Move WR through DE up a visual row. Keep their lookups, all right-hand
    // rows and the TOTAL case untouched. The unused bottom cell stays blank.
    for(unsigned slot=3;slot<=8;++slot)
        std::memcpy(output+BreakdownRowArgument(slot),&BreakdownLeftSlots[slot-3],4);
    return true;
}
constexpr std::uint32_t FantasySize=833448;
constexpr std::uint32_t FantasyCode=0x0af002;
constexpr std::uint32_t FantasyCodeEnd=0x0af2b2;
constexpr std::uint32_t FantasyCall=0x0c9e8d;
constexpr std::uint32_t FantasyCaption=0x09d600;
constexpr std::uint32_t FantasyPatchedSize=FantasySize+FantasyCodeEnd-FantasyCode;
constexpr unsigned char FantasyHash[]{
    0x1a,0x0f,0x67,0xb1,0xa9,0xa0,0x3e,0xa2,0xee,0x74,0x1b,0x7e,0x2a,0xdf,0xcb,0xd1,
    0xd5,0x13,0x97,0xee,0x11,0x1d,0x41,0xdf,0x6b,0x05,0xd2,0x0c,0x58,0xa7,0xc8,0x8a,
};

inline bool HideFantasySummary(unsigned char* output,std::size_t length) {
    if(!output || length!=FantasyPatchedSize) return false;
    constexpr unsigned char call[]{0x43,0x02,0xf0,0x0a,0x00};
    constexpr unsigned char caption[]{'F','B',0};
    constexpr std::array<std::uint32_t,10> rgba{{0xaf096,0xaf0c7,0xaf0f8,0xaf129,0xaf15a,0xaf1a6,0xaf1d7,0xaf208,0xaf239,0xaf26a}};
    constexpr std::array<unsigned char,5> child{{0x7c,0x8c,0x80,0x84,0x88}};
    if(std::memcmp(output+FantasyCall,call,5) || std::memcmp(output+FantasyCaption,caption,3) ||
       output[FantasyCode]!=0x41 || output[FantasyCodeEnd-1]!=0x44)
        return false;
    for(std::size_t i=0;i<rgba.size();++i) {
        const auto* cur=output+rgba[i];
        if(cur[0]!=0x41 || cur[16]!=0x10 || cur[17]!=0xff || cur[21]!=0x57 ||
           cur[22]!=child[i%5] || cur[26]!=0xf8 || cur[27]!=0xff)
            return false;
    }
    // Clone only this in-scene routine; its relative branches stay internal.
    // Both branches keep normal updates but render the five FB text shapes
    // at zero alpha. HB/WR/TE and all other summary callers are untouched.
    std::memcpy(output+FantasySize,output+FantasyCode,FantasyCodeEnd-FantasyCode);
    for(auto at:rgba) output[FantasySize+at-FantasyCode+17]=0;
    std::memcpy(output+FantasyCall+1,&FantasySize,sizeof(FantasySize));
    output[FantasyCaption]=output[FantasyCaption+1]=' ';
    return true;
}
}

