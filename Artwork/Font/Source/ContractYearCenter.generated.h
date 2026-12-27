#pragma once
namespace ContractYearCenter {
constexpr unsigned Strike=11;
constexpr int Shift=1;
constexpr bool Route(unsigned g,unsigned m){return (g==3&&m==22)||(g==4&&m==20)||(g==7&&m==9)||(g==12&&m==3);}
inline bool Match(unsigned g,unsigned m,unsigned pos,unsigned d,unsigned t,unsigned cap,unsigned strike,unsigned style,const char* text){
    if(!Route(g,m)||strike!=Strike||style!=1||cap!=20||pos<355592||(pos-355592)%116||!text)return false;
    const unsigned index=(pos-355592)/116;
    if(index>=15||d!=464900+12*index||t!=475716+24*index)return false;
    unsigned year=0;for(unsigned j=0;j<4;++j){const unsigned char a=text[j];if(a<'0'||a>'9')return false;year=year*10+a-'0';}
    return !text[4]&&year>=1900&&year<=2100;
}
constexpr unsigned Count=SuppliedFontData::Faces[Strike].glyphCount*12;
struct Bank {unsigned char glyphs[Count]{};};
constexpr Bank CenteredBank(){
    Bank bank{};for(unsigned i=0;i<Count;++i){
      const unsigned v=SuppliedFontData::Glyphs[SuppliedFontData::Faces[Strike].glyphOffset+i];
      if(i%12==10){const int yy=v<128?int(v):int(v)-256;bank.glyphs[i]=static_cast<unsigned char>(yy+Shift);}
      else bank.glyphs[i]=static_cast<unsigned char>(v);
    }return bank;
}
constexpr Bank Glyphs=CenteredBank();
}
