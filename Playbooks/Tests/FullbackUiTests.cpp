#include "../Source/FullbackUi.h"
#include "../Source/FullbackFantasyScene.h"
#include <array>
#include <fstream>
#include <vector>
#include <cassert>
#include <iostream>
int main(int argc,char** argv) {
    using namespace FullbackUi;
    for(unsigned i=0;i<OldDepthCount-1;++i) {
        assert(NativePosition(i)!=Fullback);
        assert(DisplayedPosition(NativePosition(i))==i);
    }
    assert(NativePosition(1)==1 && NativePosition(2)==3 && NativePosition(3)==4);
    assert(NativePosition(24)==25 && DisplayedPosition(2)==1);
    // Grouped menus with an ALL prefix remove ordinal three, not two.
    assert(NativePosition(0,3)==0 && NativePosition(2,3)==2);
    assert(NativePosition(3,3)==4 && NativePosition(4,3)==5);
    assert(NativePosition(16,3)==17 && NativePosition(20,3)==21);
    assert(NativePosition(14)==15 && NativePosition(15)==16); // trade specials
    std::array<unsigned,21> list{};
    for(unsigned i=0;i<21;++i) list[i]=i;
    assert(CompactEditor(list.data(),21)==20);
    for(unsigned i=0;i<20;++i) assert(list[i]==NativePosition(i));
    unsigned sparse[]{1,2,4,5,6};
    assert(CompactEditor(sparse,5)==4);
    assert(sparse[0]==1 && sparse[1]==4 && sparse[3]==6);
    unsigned single[]{2};
    assert(CompactEditor(single,1)==1 && single[0]==2);
    unsigned invalid[]{1,2,2};
    assert(CompactEditor(invalid,3)==3 && invalid[1]==2);
    assert(argc==3);
    std::ifstream in(argv[1],std::ios::binary);
    assert(in);
    std::vector<unsigned char> stock(FantasySize);
    in.read(reinterpret_cast<char*>(stock.data()),stock.size());
    assert(in.gcount()==FantasySize && in.peek()==std::char_traits<char>::eof());
    auto patched=stock;
    patched.resize(FantasyPatchedSize);
    assert(HideFantasySummary(patched.data(),patched.size()));
    for(std::size_t i=0;i<stock.size();++i)
        if((i<=FantasyCall || i>FantasyCall+4) && (i<FantasyCaption || i>FantasyCaption+1))
            assert(patched[i]==stock[i]);
    assert(patched[FantasyCaption]==' ' && patched[FantasyCaption+1]==' ');
    std::uint32_t branch=0;
    std::memcpy(&branch,&patched[FantasyCall+1],4);
    assert(branch==FantasySize && patched[branch]==stock[FantasyCode]);
    unsigned zeroed=0;
    for(std::size_t i=FantasyCode;i<FantasyCodeEnd;++i) {
        const auto now=patched[FantasySize+i-FantasyCode];
        if(now==stock[i]) continue;
        assert(stock[i]==255 && now==0);
        ++zeroed;
    }
    assert(zeroed==10);
    patched=stock;
    patched.resize(FantasyPatchedSize);
    patched[FantasyCall]=0;
    const auto bad=patched;
    assert(!HideFantasySummary(patched.data(),patched.size()) && patched==bad);
    std::ifstream breakdown(argv[2],std::ios::binary);
    assert(breakdown);
    std::vector<unsigned char> original(BreakdownSize);
    breakdown.read(reinterpret_cast<char*>(original.data()),original.size());
    assert(breakdown.gcount()==BreakdownSize && breakdown.peek()==std::char_traits<char>::eof());
    auto newScene=original;
    assert(HideBreakdownRow(newScene.data(),newScene.size()));
    auto expected=original;
    for(unsigned i=BreakdownFirstCell;i<=BreakdownLastCell;++i) {
        const auto* entry=original.data()+BreakdownStrings+12*i;
        const auto offset=BreakdownWord(entry+8);
        std::memset(expected.data()+offset,' ',BreakdownWord(entry+4));
    }
    for(unsigned slot=3;slot<=8;++slot) {
        const auto source=BreakdownRowArgument(slot-1);
        const auto dest=BreakdownRowArgument(slot);
        assert(BreakdownWord(newScene.data()+dest)==BreakdownWord(original.data()+source));
        std::memcpy(expected.data()+dest,original.data()+source,4);
    }
    const auto expectedRel=BreakdownSkip-(BreakdownFbJump+6);
    std::memcpy(expected.data()+BreakdownFbJump+1,&expectedRel,4);
    // The retired last-left row's white border consists of four independent
    // quads with four vertices each. Only their alpha bytes are cleared.
    constexpr std::array<std::uint32_t,4> outline{{0xc2c8,0xc314,0xc360,0xc3ac}};
    unsigned invisibleVertices=0;
    for(auto at:outline) {
        for(unsigned v=0;v<4;++v) {
            const auto alpha=at+23+4*v;
            assert(original[alpha]==255 && newScene[alpha]==0);
            expected[alpha]=0;
            ++invisibleVertices;
        }
        assert(!std::memcmp(newScene.data()+at+52,original.data()+at+52,24));
    }
    assert(invisibleVertices==16);
    assert(!std::memcmp(newScene.data()+0xc27c,original.data()+0xc27c,76)); // black fill
    assert(!std::memcmp(newScene.data()+0xc444,original.data()+0xc444,76)); // next row
    assert(!std::memcmp(newScene.data()+0xd024,original.data()+0xd024,76)); // TOTAL outline
    assert(newScene==expected);
    // Real TOTAL stays in the last right-hand row; it is not a template label.
    assert(BreakdownWord(newScene.data()+BreakdownRowArgument(17))==0x1d74);
    std::memcpy(&branch,&newScene[BreakdownFbJump+1],4);
    assert(BreakdownFbJump+6+branch==BreakdownSkip);
    assert(newScene[BreakdownSkip]==0x42 && newScene[BreakdownSkip+6]==0x44);
    auto failed=original;
    failed[BreakdownFbJump+1]=0;
    const auto untouched=failed;
    assert(!HideBreakdownRow(failed.data(),failed.size()) && failed==untouched);
    auto badOutline=original;
    badOutline[outline[0]+23]=0;
    const auto unchangedOutline=badOutline;
    assert(!HideBreakdownRow(badOutline.data(),badOutline.size()) && badOutline==unchangedOutline);
    std::cout<<"Roster Breakdown: clean templates, compact left column, hidden unused outline, and unchanged TOTAL.\n";
    std::cout<<"Depth and editor position maps passed. WR, TE and special teams IDs preserved.\n";
}
