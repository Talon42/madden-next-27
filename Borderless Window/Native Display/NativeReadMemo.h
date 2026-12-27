#pragma once
// All native pointer/scene/resource identities are still read and verified per selector.
// Only positive VirtualQuery results inside the same synchronous classifier are reused.
// Never active across stock draw, native callback, frame, scene, or resource transition.
namespace NativeReadMemo {
struct Region{uintptr_t base=0;SIZE_T length=0;};
struct Cache{Region regions[16]{};unsigned count=0;};
thread_local Cache* active=nullptr;
struct Scope{
 Cache local{};Cache* prior=nullptr;
 explicit Scope(bool on=true):prior(active){active=on?&local:nullptr;}
 ~Scope(){active=prior;}
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
};
inline bool Within(uintptr_t a,unsigned n,Region r){return a>=r.base&&a-r.base<=r.length&&n<=r.length-(a-r.base);}
inline bool Read(const void* p,unsigned n){
 if(!p||!n)return false;
 const uintptr_t a=reinterpret_cast<uintptr_t>(p);
 if(active)for(unsigned i=0;i<active->count;++i){if(Within(a,n,active->regions[i])){return true;}}
 MEMORY_BASIC_INFORMATION m{};
 if(!VirtualQuery(p,&m,sizeof m)||m.State!=MEM_COMMIT||(m.Protect&(PAGE_GUARD|PAGE_NOACCESS)))return false;
 const auto protection=m.Protect&0xff;
 if(protection!=PAGE_READONLY&&protection!=PAGE_READWRITE&&protection!=PAGE_WRITECOPY&&protection!=PAGE_EXECUTE_READ&&protection!=PAGE_EXECUTE_READWRITE&&protection!=PAGE_EXECUTE_WRITECOPY)return false;
 const Region r{reinterpret_cast<uintptr_t>(m.BaseAddress),m.RegionSize};
 if(!Within(a,n,r))return false;
 if(active&&active->count<_countof(active->regions))active->regions[active->count++]=r;
 return true;
}
}
