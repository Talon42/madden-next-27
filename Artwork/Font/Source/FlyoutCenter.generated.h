#pragma once
namespace FlyoutCenter {
constexpr unsigned Strike=12;
constexpr int Shift=-3;
struct Entry { unsigned widget,descriptor,text; };
struct Route { unsigned group,member,size,objects,descriptors,descriptorOffset; Entry entries[10]; };
constexpr Route Routes[]={
  {0,8,34959,64,80,22040,{{18776,22664,23752},{19120,22700,23836},{19464,22736,23920},{19808,22772,24004},{20152,22808,24088},{20496,22844,24172},{20840,22880,24256},{21184,22916,24340},{21528,22952,24424},{21872,22988,24508}}},
  {3,13,51380,92,120,30820,{{27436,31852,33744},{27780,31888,33828},{28124,31924,33912},{28468,31960,33996},{28812,31996,34080},{29156,32032,34164},{29500,32068,34248},{29844,32104,34332},{30188,32140,34416},{30532,32176,34500}}},
  {9,24,36066,64,90,22060,{{18796,22804,24096},{19140,22840,24180},{19484,22876,24264},{19828,22912,24348},{20172,22948,24432},{20516,22984,24516},{20860,23020,24600},{21204,23056,24684},{21548,23092,24768},{21892,23128,24852}}},
};
constexpr bool Match(unsigned g,unsigned m,unsigned pos,unsigned d,unsigned t,unsigned cap,unsigned strike,unsigned style){
    if(strike!=Strike||style!=1||cap!=25)return false;
    for(const auto& r:Routes)if(r.group==g&&r.member==m)for(const auto& e:r.entries)
        if(e.widget==pos&&e.descriptor==d&&e.text==t)return true;
    return false;
}
constexpr unsigned Count=SuppliedFontData::Faces[Strike].glyphCount*12;
struct Bank { unsigned char glyphs[Count]{}; };
constexpr Bank CenteredBank(){
    Bank bank{};
    for(unsigned i=0;i<Count;++i){
        const unsigned u=SuppliedFontData::Glyphs[SuppliedFontData::Faces[Strike].glyphOffset+i];
        if(i%12==10){const int y=u<128?int(u):int(u)-256;bank.glyphs[i]=static_cast<unsigned char>(y+Shift);}
        else bank.glyphs[i]=static_cast<unsigned char>(u);
    }return bank;
}
constexpr Bank Glyphs=CenteredBank();
}
