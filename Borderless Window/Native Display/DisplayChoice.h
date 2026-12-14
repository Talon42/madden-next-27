#pragma once
#include <windows.h>
#include <cwchar>

namespace MaddenDisplay {
inline constexpr UINT MaxWidth=4096, MaxHeight=2160;
struct Size { UINT width=0,height=0; };
inline bool Valid(Size s,UINT minW=800,UINT minH=600) {
    return s.width>=minW && s.height>=minH && s.width<=MaxWidth && s.height<=MaxHeight;
}
inline Size Capped(Size s) {
    if(s.width>MaxWidth && s.height && static_cast<unsigned long long>(s.height)*MaxWidth<=
            static_cast<unsigned long long>(s.width)*MaxHeight){
        s.height=static_cast<UINT>(MulDiv(s.height,MaxWidth,s.width));s.width=MaxWidth;
    }else if(s.height>MaxHeight && s.width){
        s.width=static_cast<UINT>(MulDiv(s.width,MaxHeight,s.height));s.height=MaxHeight;
    }
    return Valid(s) ? s : Size{};
}
inline bool Info(HMONITOR h,MONITORINFOEXW& i) {
    i={};i.cbSize=sizeof(i);return h&&GetMonitorInfoW(h,reinterpret_cast<MONITORINFO*>(&i));
}
inline Size MonitorPixels(HMONITOR h) {
    MONITORINFOEXW i={};DEVMODEW d={}; d.dmSize=sizeof(d);
    if(!Info(h,i) || !EnumDisplaySettingsW(i.szDevice,ENUM_CURRENT_SETTINGS,&d))return {};
    return {d.dmPelsWidth,d.dmPelsHeight};
}
struct Match { const wchar_t* name;HMONITOR found=nullptr; };
inline BOOL CALLBACK FindMonitor(HMONITOR h,HDC,LPRECT,LPARAM arg){
    auto& m=*reinterpret_cast<Match*>(arg);MONITORINFOEXW i={};
    if(Info(h,i)&&_wcsicmp(m.name,i.szDevice)==0){m.found=h;return FALSE;}
    return TRUE;
}
inline HMONITOR PickMonitor(const wchar_t* selection,HWND game,bool primary=true){
    if(selection && *selection && _wcsicmp(selection,L"Primary")!=0){
        Match m{selection};EnumDisplayMonitors(nullptr,nullptr,FindMonitor,reinterpret_cast<LPARAM>(&m));
        if(m.found)return m.found;
        primary=true; // An explicitly saved but unplugged display falls back to primary.
    }
    if(primary || (selection&&*selection) || !game)
        return MonitorFromPoint(POINT{0,0},MONITOR_DEFAULTTOPRIMARY);
    return MonitorFromWindow(game,MONITOR_DEFAULTTONEAREST);
}
class PhysicalDpi {
    DPI_AWARENESS_CONTEXT old_;
public:
    PhysicalDpi():old_(SetThreadDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)){}
    ~PhysicalDpi(){if(old_)SetThreadDpiAwarenessContext(old_);}
    PhysicalDpi(const PhysicalDpi&)=delete;
    PhysicalDpi& operator=(const PhysicalDpi&)=delete;
};
}