#pragma once
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <filesystem>
#include <system_error>
#include <map>
#include <vector>
#include <string>
#include <cwctype>
#include <algorithm>
#include <fstream>
#include <cstring>

namespace NewProgression {
using Path=std::filesystem::path;
inline Path Suffix(Path p,const wchar_t* suffix){p+=suffix;return p;}
inline Path StorageDir(const Path& saved){return saved.parent_path()/L"Progression";}
inline Path StorageSlot(const Path& slot){return StorageDir(slot.parent_path())/slot.filename();}
inline Path Ledger(const Path& slot){return Suffix(StorageDir(slot.parent_path())/slot.stem(),L".progression");}
inline Path Backup(const Path& p){return Suffix(p,L".bak");}
inline Path NativeBackup(const Path& slot){return Backup(StorageSlot(slot));}
inline Path LegacyBackup(const Path& slot){return Suffix(StorageSlot(slot),L".legacy.bak");}
inline bool Exists(const Path& p){const DWORD a=GetFileAttributesW(p.c_str());return a!=INVALID_FILE_ATTRIBUTES&&!(a&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT));}
inline bool SafeDirectory(const Path& p){const DWORD a=GetFileAttributesW(p.c_str());return a!=INVALID_FILE_ATTRIBUTES&&(a&FILE_ATTRIBUTE_DIRECTORY)&&!(a&FILE_ATTRIBUTE_REPARSE_POINT);}
enum class StorageDirectoryState { Plain, Missing, Unsafe };
inline StorageDirectoryState InspectStorageDirectory(const Path& p){
    const DWORD a=GetFileAttributesW(p.c_str());
    if(a!=INVALID_FILE_ATTRIBUTES)
        return (a&FILE_ATTRIBUTE_DIRECTORY)&&!(a&FILE_ATTRIBUTE_REPARSE_POINT)?
            StorageDirectoryState::Plain:StorageDirectoryState::Unsafe;
    // A verified immediate parent already exists. Only a missing child is
    // creatable; access denied, missing ancestors and other errors fail closed.
    return GetLastError()==ERROR_FILE_NOT_FOUND?
        StorageDirectoryState::Missing:StorageDirectoryState::Unsafe;
}
inline bool CreateStorageChild(const Path& child){
    if(CreateDirectoryW(child.c_str(),nullptr)==0&&GetLastError()!=ERROR_ALREADY_EXISTS)return false;
    // Native startup may create Saved concurrently. Accept only a plain dir.
    return SafeDirectory(child);
}
inline bool EnsureStorage(const Path& saved){
    const auto parent=saved.parent_path(),dir=StorageDir(saved);
    if(!SafeDirectory(parent))return false;
    const auto ss=InspectStorageDirectory(saved),ps=InspectStorageDirectory(dir);
    if(ss==StorageDirectoryState::Unsafe||ps==StorageDirectoryState::Unsafe)return false;
    if(ss==StorageDirectoryState::Plain&&ps==StorageDirectoryState::Plain)return true;
    // Fresh launcher creates Saves before the engine creates Saved. Anchor
    // that verified plain parent only during missing-child creation, without
    // sharing deletion, so it cannot be exchanged for a reparse directory.
    HANDLE h=CreateFileW(parent.c_str(),FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE,
        nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,nullptr);
    if(h==INVALID_HANDLE_VALUE)return false;
    BY_HANDLE_FILE_INFORMATION info{};
    bool ok=GetFileInformationByHandle(h,&info)!=0&&
        (info.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)&&!(info.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT)&&
        SafeDirectory(parent);
    if(ok&&ss==StorageDirectoryState::Missing)ok=CreateStorageChild(saved);
    if(ok&&ps==StorageDirectoryState::Missing)ok=CreateStorageChild(dir);
    ok=ok&&SafeDirectory(parent)&&SafeDirectory(saved)&&SafeDirectory(dir);
    CloseHandle(h);
    return ok;
}
inline bool AtomicCopy(const Path& from,const Path& to) {
    const auto tmp=_wcsicmp(to.parent_path().filename().c_str(),L"Saved")==0?
        Suffix(StorageSlot(to),L".restoretmp"):Suffix(to,L".copytmp");
    if(!Exists(from)||!CopyFileW(from.c_str(),tmp.c_str(),FALSE))return false;
    HANDLE h=CreateFileW(tmp.c_str(),GENERIC_WRITE,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,nullptr);
    if(h==INVALID_HANDLE_VALUE)return false;
    const bool flushed=FlushFileBuffers(h)!=0;CloseHandle(h);
    return flushed&&MoveFileExW(tmp.c_str(),to.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
}
template<class Valid>
bool PrepareOverwrite(const Path& slot,Valid valid) {
    if(!EnsureStorage(slot.parent_path()))return false;
    const auto ledger=Ledger(slot),backup=NativeBackup(slot),backupLedger=Backup(ledger);
    if(valid(slot,ledger))
        return AtomicCopy(slot,backup)&&AtomicCopy(ledger,backupLedger)&&valid(backup,backupLedger);
    if(valid(backup,backupLedger))return true;
    if(Exists(ledger))return false;
    if(Exists(slot))return AtomicCopy(slot,LegacyBackup(slot));
    return true;
}
template<class Valid>
bool RestorePair(const Path& slot,Valid valid) {
    const auto ledger=Ledger(slot),backup=NativeBackup(slot),backupLedger=Backup(ledger);
    return valid(backup,backupLedger)&&AtomicCopy(backup,slot)&&
        AtomicCopy(backupLedger,ledger)&&valid(slot,ledger);
}
inline std::wstring Lower(std::wstring s){for(auto& c:s)c=static_cast<wchar_t>(std::towlower(c));return s;}
inline bool Ends(const std::wstring& a,const std::wstring& b){return a.size()>=b.size()&&a.compare(a.size()-b.size(),b.size(),b)==0;}
inline bool SameFile(const Path& a,const Path& b){
    if(!Exists(a)||!Exists(b))return false;
    std::error_code ec;auto size=std::filesystem::file_size(a,ec);if(ec||size!=std::filesystem::file_size(b,ec)||ec)return false;
    std::ifstream x(a,std::ios::binary),y(b,std::ios::binary);
    char p[8192],q[8192];while(x&&y){x.read(p,sizeof p);y.read(q,sizeof q);if(x.gcount()!=y.gcount()||std::memcmp(p,q,static_cast<size_t>(x.gcount())))return false;}return x.eof()&&y.eof();
}
// Only exact filenames emitted by this feature are eligible for lifecycle cleanup.
inline const std::vector<std::wstring>& OwnedSuffixes(){
    static const std::vector<std::wstring> s={L".restoretmp",L".progression.bak.copytmp",L".progression.failed",L".progression.copytmp",L".progression.bak",L".progression.tmp",L".legacy.bak.copytmp",L".legacy.bak",L".bak.copytmp",L".progression",L".bak"};
    return s;
}
inline bool LedgerSuffix(const std::wstring& tail){return tail.rfind(L".progression",0)==0;}
inline Path OwnedPath(const Path& slot,const std::wstring& tail){
    return Suffix(LedgerSuffix(tail)?StorageDir(slot.parent_path())/slot.stem():StorageSlot(slot),tail.c_str());
}
inline bool OwnedName(const std::wstring& name,std::wstring& slot,std::wstring& tail){
    const auto lower=Lower(name);
    for(const auto& s:OwnedSuffixes()){
        if(LedgerSuffix(s)&&Ends(lower,s)){
            const auto stem=name.substr(0,name.size()-s.size());
            // Do not adopt or clean predecessor .fra.progression names.
            if(stem.empty()||Ends(Lower(stem),L".fra"))return false;
            slot=stem+L".fra";tail=s;return true;
        }
        if(!LedgerSuffix(s)&&Ends(lower,L".fra"+s)){
            slot=name.substr(0,name.size()-s.size());tail=s;
            return slot.size()>4;
        }
    }
    return false;
}
inline bool Enumerate(const Path& dir,std::vector<Path>& paths){
    if(!SafeDirectory(dir))return false;
    std::error_code ec;std::filesystem::directory_iterator it(dir,ec),end;
    if(ec)return false;
    for(;it!=end;it.increment(ec)){if(ec)return false;const auto& p=it->path();if(Exists(p))paths.push_back(p);}
    return !ec;
}
struct ReconcileResult {int renamed{},removed{},migrated{},ambiguous{};bool ok=true;std::vector<std::wstring> unresolved;};
struct SaveGroup {std::wstring name;std::map<std::wstring,Path> files;};
// Rebind only a unique, hash-verified matching native save. Copy all verified
// durable members before deleting the source group. Duplicate/conflicting
// candidate matches are preserved, never guessed.
template<class Valid>
bool Rebind(const SaveGroup& g,const Path& newSlot,Valid valid,bool explicitRename=false){
    const auto primary=g.files.find(L".progression");if(primary==g.files.end()||!valid(newSlot,primary->second))return false;
    const auto target=Ledger(newSlot);
    const bool replacing=Exists(target)&&!SameFile(primary->second,target);
    // A unique content match may replace a stale destination. If the
    // destination is also valid with a different seed, only an observed
    // native old/new rename pair can disambiguate the two histories.
    if(replacing&&!explicitRename&&valid(newSlot,target))return false;
    const bool overwrite=explicitRename||replacing;
    const auto b=g.files.find(L".bak"),l=g.files.find(L".progression.bak");
    const bool sourceBackup=b!=g.files.end()&&l!=g.files.end()&&valid(b->second,l->second);
    const auto nb=NativeBackup(newSlot),nl=Backup(target);
    const auto legacy=g.files.find(L".legacy.bak");const auto destLegacy=LegacyBackup(newSlot);
    auto copyMember=[&](const Path& from,const Path& to){return SameFile(from,to)||AtomicCopy(from,to);};
    auto drop=[](const Path& p){return !Exists(p)||DeleteFileW(p.c_str())!=0;};
    // First carry the source's recovery history (or discard the overwritten
    // career's old recovery history). Publish new primary last. Source
    // remains intact until the whole destination has been verified.
    if(sourceBackup){
        if(!overwrite&&((Exists(nb)&&!SameFile(nb,b->second))||(Exists(nl)&&!SameFile(nl,l->second))))return false;
        if(!copyMember(b->second,nb)||!copyMember(l->second,nl)||!valid(nb,nl))return false;
    }else if(overwrite&&(!drop(nb)||!drop(nl)))return false;
    if(legacy!=g.files.end()){
        if(!overwrite&&Exists(destLegacy)&&!SameFile(destLegacy,legacy->second))return false;
        if(!copyMember(legacy->second,destLegacy))return false;
    }else if(overwrite&&!drop(destLegacy))return false;
    if(!copyMember(primary->second,target)||!valid(newSlot,target))return false;
    // In the former Saved location, retain potentially unrelated backups
    // unless they were a valid companion pair or a verified copied member.
    const bool oldLocation=_wcsicmp(primary->second.parent_path().filename().c_str(),L"Saved")==0;
    for(const auto& f:g.files){
        if(oldLocation&&f.first!=L".progression"&&f.first!=L".legacy.bak"&&
           !(sourceBackup&&(f.first==L".bak"||f.first==L".progression.bak")))continue;
        const auto dest=OwnedPath(newSlot,f.first);
        if(Lower(f.second.wstring())!=Lower(dest.wstring())&&Exists(f.second)&&!DeleteFileW(f.second.c_str()))return false;
    }
    return true;
}
template<class Valid>
bool RenameStorage(const Path& saved,const std::wstring& oldName,const std::wstring& newName,Valid valid){
    if(oldName.empty()||newName.empty()||Path(oldName).filename()!=Path(oldName)||Path(newName).filename()!=Path(newName)||
       !Ends(Lower(oldName),L".fra")||!Ends(Lower(newName),L".fra")||Lower(oldName)==Lower(newName))return false;
    const auto from=saved/oldName,to=saved/newName;
    if(Exists(from)||!Exists(to)||!EnsureStorage(saved))return false;
    std::vector<Path> paths;if(!Enumerate(StorageDir(saved),paths))return false;
    SaveGroup g{};g.name=oldName;
    for(auto& p:paths){std::wstring name,tail;if(OwnedName(p.filename().wstring(),name,tail)&&Lower(name)==Lower(oldName))g.files.emplace(tail,p);}
    return Rebind(g,to,valid,true);
}

template<class Valid>
ReconcileResult ReconcileStorage(const Path& saved,bool cleanup,Valid valid){
    ReconcileResult result{};
    if(!EnsureStorage(saved)){result.ok=false;return result;}
    std::vector<Path> natives,meta;
    if(!Enumerate(saved,natives)||!Enumerate(StorageDir(saved),meta)){result.ok=false;return result;}
    std::map<std::wstring,Path> current;
    std::map<std::wstring,SaveGroup> groups,oldGroups;
    auto group=[](auto& dest,const Path& p){std::wstring slot,tail;if(!OwnedName(p.filename().wstring(),slot,tail))return;
        auto& g=dest[Lower(slot)];g.name=slot;g.files.emplace(tail,p);};
    for(const auto& p:natives){
        auto name=Lower(p.filename().wstring());
        if(Ends(name,L".fra"))current.emplace(name,p);
        else group(oldGroups,p);
    }
    for(const auto& p:meta)group(groups,p);
    // Move only an exact matching current-format colocated pair. Never remove
    // unrelated metadata or predecessor long-name ledgers in Saved.
    for(auto& x:oldGroups){
        const auto dest=current.find(x.first);
        if(dest!=current.end()&&x.second.files.count(L".progression")&&valid(dest->second,x.second.files.at(L".progression"))){
            if(Rebind(x.second,dest->second,valid))++result.migrated;else ++result.ambiguous;
        }
    }
    // First find all orphan-to-save matches, then reject ambiguous assignments
    // in both directions rather than letting enumeration order select a seed.
    std::map<std::wstring,std::vector<Path>> matches;
    std::map<std::wstring,int> inbound;
    for(const auto& x:groups)if(!current.count(x.first)){
        auto g=x.second.files.find(L".progression");auto& list=matches[x.first];
        if(g!=x.second.files.end())for(const auto& dest:current)
            if(valid(dest.second,g->second)){list.push_back(dest.second);++inbound[dest.first];}
    }
    for(auto& x:groups)if(!current.count(x.first)){
        auto& list=matches[x.first];
        if(list.size()==1&&inbound[Lower(list[0].filename().wstring())]==1){
            if(Rebind(x.second,list[0],valid))++result.renamed;else {++result.ambiguous;result.unresolved.push_back(Lower(list[0].filename().wstring()));}
        }else if(!list.empty()){++result.ambiguous;for(const auto& p:list)result.unresolved.push_back(Lower(p.filename().wstring()));}
        else if(cleanup){
            // Preserve predecessor-only long-name ledger recovery history.
            const auto predecessor=Suffix(StorageSlot(saved/x.second.name),L".progression");
            if(!x.second.files.count(L".progression")&&(Exists(predecessor)||Exists(Backup(predecessor))))continue;
            // User requested cleanup when the native save no longer exists.
            // Never delete in Saved; enumerate and remove only owned files
            // within the dedicated Progression folder.
            bool removed=true;
            for(const auto& f:x.second.files)if(Exists(f.second)&&!DeleteFileW(f.second.c_str()))removed=false;
            if(removed)++result.removed;else result.ok=false;
        }
    }
    return result;
}
}
