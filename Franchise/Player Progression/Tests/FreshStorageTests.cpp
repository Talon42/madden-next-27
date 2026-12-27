#include "../Source/ReplacementSavePair.h"
#include <cassert>
#include <cstdio>
using namespace NewProgression;
void File(const Path& p){std::ofstream out(p,std::ios::binary);out<<"untouched";out.flush();assert(out);}
void Unchanged(const Path& p){std::ifstream in(p,std::ios::binary);assert(std::string(std::istreambuf_iterator<char>(in),{})=="untouched");}
int wmain(int argc,wchar_t** argv){
    assert(argc==2);const Path root=argv[1];assert(SafeDirectory(root));
    auto saves=[&](const wchar_t* name){return root/name/L"Saves";};
    auto make=[&](const wchar_t* name){auto p=saves(name);assert(std::filesystem::create_directories(p));return p;};
    auto a=make(L"fresh");assert(!std::filesystem::exists(a/L"Saved")&&!std::filesystem::exists(a/L"Progression"));
    assert(EnsureStorage(a/L"Saved")&&SafeDirectory(a/L"Saved")&&SafeDirectory(a/L"Progression"));
    assert(EnsureStorage(a/L"Saved")); // idempotent, native may also request Saved
    auto b=make(L"already");assert(std::filesystem::create_directory(b/L"Saved"));assert(EnsureStorage(b/L"Saved")&&SafeDirectory(b/L"Progression"));
    auto c=make(L"existing-progression");assert(std::filesystem::create_directory(c/L"Progression"));
    auto legacy=c/L"Progression"/L"Legacy.fra.progression";File(legacy);
    assert(EnsureStorage(c/L"Saved")&&SafeDirectory(c/L"Saved"));Unchanged(legacy);
    auto missing=saves(L"missing");assert(!EnsureStorage(missing/L"Saved")&&!std::filesystem::exists(missing));
    auto parent=root/L"file-parent";assert(std::filesystem::create_directory(parent));File(parent/L"Saves");
    assert(!EnsureStorage(parent/L"Saves"/L"Saved"));Unchanged(parent/L"Saves");
    auto d=make(L"file-saved");File(d/L"Saved");assert(!EnsureStorage(d/L"Saved")&&!std::filesystem::exists(d/L"Progression"));Unchanged(d/L"Saved");
    auto e=make(L"file-progression");File(e/L"Progression");assert(!EnsureStorage(e/L"Saved")&&!std::filesystem::exists(e/L"Saved"));Unchanged(e/L"Progression");
    // The test runner creates actual Windows directory junctions entirely
    // inside the fixture root; no developer-mode symlink privilege needed.
    for(const auto& f:{saves(L"linked-parent"),saves(L"linked-saved")/L"Saved",saves(L"linked-progression")/L"Progression"}){
        const auto attrs=GetFileAttributesW(f.c_str());
        assert(attrs!=INVALID_FILE_ATTRIBUTES&&(attrs&FILE_ATTRIBUTE_REPARSE_POINT));
    }
    assert(!EnsureStorage(saves(L"linked-parent")/L"Saved"));
    assert(!EnsureStorage(saves(L"linked-saved")/L"Saved")&&!std::filesystem::exists(saves(L"linked-saved")/L"Progression"));
    assert(!EnsureStorage(saves(L"linked-progression")/L"Saved")&&!std::filesystem::exists(saves(L"linked-progression")/L"Saved"));
    for(const auto& name:{L"target-parent",L"target-saved",L"target-progression"}){
        const auto path=root/name;assert(SafeDirectory(path)&&std::filesystem::is_empty(path));
    }
    std::puts("PASS fresh Saved/Progression creation, idempotent existing storage, missing or hostile parent/child, three actual reparse points, preserved legacy bytes; no writes into linked targets.");
}
