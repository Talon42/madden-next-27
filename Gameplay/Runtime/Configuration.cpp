#include "Configuration.h"
#include <cwchar>

bool Gameplay::Configuration::IsValue(const wchar_t* section,const wchar_t* key,const wchar_t* value) const {
    // Approved modern rules are compiled in. No file or live-reload switch
    // can disable them. Developer trace remains off.
    if(!section||!key||!value)return false;
    struct Setting {const wchar_t* section;const wchar_t* key;const wchar_t* value;};
    static constexpr Setting settings[]={
        {L"Kickoff",L"YardLine",L"35"},
        {L"Kickoff",L"TouchbackYardLine",L"35"},
        {L"Overtime",L"Enabled",L"1"},
        {L"Overtime",L"ModernAI",L"1"},
        {L"Overtime",L"Trace",L"0"},
        {L"Development",L"LiveReload",L"0"},
    };
    for(const auto& s:settings)if(!std::wcscmp(section,s.section)&&!std::wcscmp(key,s.key))
        return !std::wcscmp(value,s.value);
    return false;
}
bool Gameplay::Configuration::LiveReload() const {return false;}
