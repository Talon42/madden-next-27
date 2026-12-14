#define WIN32_LEAN_AND_MEAN
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <cwchar>
#include <vector>
#include <string>
#include "DisplayChoice.h"
#include "DisplaySettingsIds.h"

namespace {
using MaddenDisplay::Size;
constexpr wchar_t Section[]=L"Display", IniName[]=L"MaddenDisplay.ini";
struct Preset {const wchar_t* label;Size size;};
constexpr Preset Presets[]={
    {L"Match monitor (automatic)",{}},{L"1280 x 720 (720p)",{1280,720}},
    {L"1600 x 900 (900p)",{1600,900}},{L"1920 x 1080 (1080p)",{1920,1080}},
    {L"2560 x 1440 (1440p)",{2560,1440}},{L"3200 x 1800",{3200,1800}},
    {L"3840 x 2160 (4K UHD)",{3840,2160}},{L"Custom...",{}}
};
constexpr int Custom=static_cast<int>(_countof(Presets))-1;
struct Monitor {std::wstring key,label;HMONITOR h;};
struct State {
    std::wstring dir,ini;
    std::vector<Monitor> monitors;
    Size custom{1920,1080};
    bool busy=false;
    int previousPreset=0;
};
std::wstring Format(Size s) {
    return std::to_wstring(s.width)+L" x "+std::to_wstring(s.height);
}
BOOL CALLBACK ReadMonitor(HMONITOR h,HDC,LPRECT,LPARAM arg){
    auto& list=*reinterpret_cast<std::vector<Monitor>*>(arg);MONITORINFOEXW info={};
    if(!MaddenDisplay::Info(h,info))return TRUE;
    const Size pixels=MaddenDisplay::MonitorPixels(h);
    const auto label=std::wstring(info.szDevice)+(pixels.width?L"  ("+Format(pixels)+L")":L"");
    list.push_back({info.szDevice,label,h});
    return TRUE;
}
bool WriteConfig(const std::wstring& dir,const std::wstring& ini,const wchar_t* monitor,
                 bool automatic,Size size,bool enabled){
    if(!MaddenDisplay::Valid(size))return false;
    wchar_t temp[MAX_PATH]={};
    if(!GetTempFileNameW(dir.c_str(),L"m05",0,temp))return false;
    const DWORD prior=GetFileAttributesW(ini.c_str());
    // A temporary same-directory copy keeps unrelated INI keys and avoids a half-written file.
    bool ok=(prior==INVALID_FILE_ATTRIBUTES)?
        (GetLastError()==ERROR_FILE_NOT_FOUND || GetLastError()==ERROR_PATH_NOT_FOUND):
        CopyFileW(ini.c_str(),temp,FALSE)!=FALSE;
    auto write=[&](const wchar_t* key,const wchar_t* value){
        return WritePrivateProfileStringW(Section,key,value,temp)!=FALSE;
    };
    const auto w=std::to_wstring(size.width),h=std::to_wstring(size.height);
    if(ok)ok=write(L"Mode",enabled?L"3":L"0") && write(L"PrimaryMonitor",L"1") &&
       write(L"Monitor",monitor) && write(L"ResolutionMode",automatic?L"Desktop":L"Fixed") &&
       write(L"Width",w.c_str()) && write(L"Height",h.c_str()) &&
       write(L"FrontendWidth",w.c_str()) && write(L"FrontendHeight",h.c_str());
    WritePrivateProfileStringW(nullptr,nullptr,nullptr,temp);
    if(ok)ok=MoveFileExW(temp,ini.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=FALSE;
    if(!ok)DeleteFileW(temp);
    return ok;
}
int Choice(HWND h,int id){return static_cast<int>(SendDlgItemMessageW(h,id,CB_GETCURSEL,0,0));}
Size Edited(HWND h){
    BOOL w=FALSE,b=FALSE;
    const Size size={GetDlgItemInt(h,IDC_WIDTH,&w,FALSE),GetDlgItemInt(h,IDC_HEIGHT,&b,FALSE)};
    return w&&b?size:Size{};
}
Monitor& SelectedMonitor(HWND h,State& s){
    const int i=Choice(h,IDC_MONITOR);
    return s.monitors[(i>=0&&static_cast<size_t>(i)<s.monitors.size())?i:0];
}
Size SelectedSize(HWND h,State& s){
    const int n=Choice(h,IDC_RESOLUTION);
    if(n==Custom)return Edited(h);
    if(n>0&&n<Custom)return Presets[n].size;
    const Size physical=MaddenDisplay::MonitorPixels(SelectedMonitor(h,s).h);
    const Size capped=MaddenDisplay::Capped(physical);
    return MaddenDisplay::Valid(capped)?capped:Size{1920,1080};
}
void Refresh(HWND h,State& s,bool setEdits){
    s.busy=true;
    const bool custom=Choice(h,IDC_RESOLUTION)==Custom;
    if(setEdits){
        const Size size=custom?s.custom:SelectedSize(h,s);
        SetDlgItemInt(h,IDC_WIDTH,size.width,FALSE);SetDlgItemInt(h,IDC_HEIGHT,size.height,FALSE);
    }
    EnableWindow(GetDlgItem(h,IDC_WIDTH),custom);
    EnableWindow(GetDlgItem(h,IDC_HEIGHT),custom);
    const Size size=SelectedSize(h,s);
    const Size screen=MaddenDisplay::MonitorPixels(SelectedMonitor(h,s).h);
    std::wstring status;
    if(!MaddenDisplay::Valid(size))status=L"Choose a size from 800 x 600 through 4096 x 2160.";
    else {
        status=L"Renders at "+Format(size);
        if(screen.width)status+=L" on a "+Format(screen)+L" desktop";
        status+=L". Borderless fills the selected monitor.";
    }
    SetDlgItemTextW(h,IDC_SUMMARY,status.c_str());
    s.busy=false;
}
INT_PTR CALLBACK Dialog(HWND h,UINT msg,WPARAM w,LPARAM l){
    auto* state=reinterpret_cast<State*>(GetWindowLongPtrW(h,DWLP_USER));
    if(msg==WM_INITDIALOG){
        state=reinterpret_cast<State*>(l);
        SetWindowLongPtrW(h,DWLP_USER,reinterpret_cast<LONG_PTR>(state));
        auto& s=*state;
        s.monitors.push_back({L"Primary",L"Windows primary monitor (automatic)",
                              MaddenDisplay::PickMonitor(L"Primary",nullptr)});
        EnumDisplayMonitors(nullptr,nullptr,ReadMonitor,reinterpret_cast<LPARAM>(&s.monitors));
        for(const auto& m:s.monitors)SendDlgItemMessageW(h,IDC_MONITOR,CB_ADDSTRING,0,reinterpret_cast<LPARAM>(m.label.c_str()));
        for(const auto& p:Presets)SendDlgItemMessageW(h,IDC_RESOLUTION,CB_ADDSTRING,0,reinterpret_cast<LPARAM>(p.label));
        wchar_t monitor[CCHDEVICENAME]={},mode[24]={};
        GetPrivateProfileStringW(Section,L"Monitor",L"Primary",monitor,_countof(monitor),s.ini.c_str());
        GetPrivateProfileStringW(Section,L"ResolutionMode",L"",mode,_countof(mode),s.ini.c_str());
        const Size saved={GetPrivateProfileIntW(Section,L"Width",0,s.ini.c_str()),GetPrivateProfileIntW(Section,L"Height",0,s.ini.c_str())};
        int selection=0,which=0;
        for(size_t i=0;i<s.monitors.size();++i)if(_wcsicmp(monitor,s.monitors[i].key.c_str())==0){which=static_cast<int>(i);break;}
        if(_wcsicmp(mode,L"Desktop")!=0 && MaddenDisplay::Valid(saved)){
            selection=Custom;s.custom=saved;
            for(int i=1;i<Custom;++i)if(saved.width==Presets[i].size.width&&saved.height==Presets[i].size.height){selection=i;break;}
        }
        CheckDlgButton(h,IDC_ENABLED,GetPrivateProfileIntW(Section,L"Mode",3,s.ini.c_str())==0?BST_UNCHECKED:BST_CHECKED);
        SendDlgItemMessageW(h,IDC_MONITOR,CB_SETCURSEL,which,0);
        SendDlgItemMessageW(h,IDC_RESOLUTION,CB_SETCURSEL,selection,0);
        s.previousPreset=selection;
        Refresh(h,s,true);
        return TRUE;
    }
    if(msg!=WM_COMMAND||!state)return FALSE;
    auto& s=*state;
    if(s.busy)return FALSE;
    switch(LOWORD(w)){
       case IDC_RESOLUTION:
           if(HIWORD(w)==CBN_SELCHANGE){
               if(s.previousPreset==Custom && MaddenDisplay::Valid(Edited(h)))s.custom=Edited(h);
               s.previousPreset=Choice(h,IDC_RESOLUTION);
               Refresh(h,s,true);
           }
           return TRUE;
       case IDC_MONITOR:if(HIWORD(w)==CBN_SELCHANGE)Refresh(h,s,Choice(h,IDC_RESOLUTION)!=Custom);return TRUE;
       case IDC_WIDTH:case IDC_HEIGHT:if(HIWORD(w)==EN_CHANGE)Refresh(h,s,false);return TRUE;
       case IDCANCEL:EndDialog(h,0);return TRUE;
       case IDOK:{
           const Size size=SelectedSize(h,s);
           if(!MaddenDisplay::Valid(size)){
               MessageBoxW(h,L"Enter a supported size from 800 x 600 through 4096 x 2160.",L"Invalid resolution",MB_OK|MB_ICONWARNING);
               return TRUE;
           }
           if(!WriteConfig(s.dir,s.ini,SelectedMonitor(h,s).key.c_str(),Choice(h,IDC_RESOLUTION)==0,size,
                           IsDlgButtonChecked(h,IDC_ENABLED)==BST_CHECKED)){
               MessageBoxW(h,L"Could not save MaddenDisplay.ini. Check that the game folder is writable.",L"Settings not saved",MB_OK|MB_ICONERROR);
               return TRUE;
           }
           EndDialog(h,0);
           return TRUE;
       }
    }
    return FALSE;
}
int VerifyConfig(){
    wchar_t base[MAX_PATH]={},dir[MAX_PATH]={};
    const DWORD n=GetTempPathW(MAX_PATH,base);
    if(!n||n>=MAX_PATH||!GetTempFileNameW(base,L"m05",0,dir))return 10;
    if(!DeleteFileW(dir)||!CreateDirectoryW(dir,nullptr))return 11;
    const std::wstring ini=std::wstring(dir)+L"\\"+IniName;
    int rc=0;
    if(!WritePrivateProfileStringW(L"Unrelated",L"Keep",L"yes",ini.c_str()) ||
       !WriteConfig(dir,ini,L"Primary",false,{3840,2160},true) ||
       GetPrivateProfileIntW(Section,L"Width",0,ini.c_str())!=3840 ||
       GetPrivateProfileIntW(Section,L"FrontendHeight",0,ini.c_str())!=2160 ||
       WriteConfig(dir,ini,L"Primary",false,{7680,4320},true))rc=12;
    wchar_t keep[12]={};
    GetPrivateProfileStringW(L"Unrelated",L"Keep",L"",keep,_countof(keep),ini.c_str());
    const Size clipped=MaddenDisplay::Capped({7680,4320});
    if(!rc && (wcscmp(keep,L"yes") || clipped.width!=3840 || clipped.height!=2160 ||
       !WriteConfig(dir,ini,L"Primary",true,{2560,1440},false) ||
       GetPrivateProfileIntW(Section,L"Mode",3,ini.c_str())!=0))rc=13;
    DeleteFileW(ini.c_str());RemoveDirectoryW(dir);return rc;
}
}
int WINAPI wWinMain(HINSTANCE app,HINSTANCE,LPWSTR command,int){
    if(wcscmp(command,L"--self-test")==0)return VerifyConfig();
    MaddenDisplay::PhysicalDpi dpi;
    wchar_t path[MAX_PATH]={};
    const DWORD n=GetModuleFileNameW(nullptr,path,_countof(path));
    auto end=n&&n<_countof(path)?wcsrchr(path,L'\\'):nullptr;
    if(!end)return 1;
    end[1]=0;
    State s;s.dir=path;s.ini=s.dir+IniName;
    if(GetFileAttributesW((s.dir+L"mainapp.exe").c_str())==INVALID_FILE_ATTRIBUTES){
        MessageBoxW(nullptr,L"Put Madden 05 Display Settings.exe in the game folder, beside mainapp.exe, and run it again.",
                    L"Madden 05 game folder not found",MB_OK|MB_ICONWARNING);
        return 2;
    }
    return DialogBoxParamW(app,MAKEINTRESOURCEW(IDD_DISPLAY),nullptr,Dialog,reinterpret_cast<LPARAM>(&s))==-1?3:0;
}