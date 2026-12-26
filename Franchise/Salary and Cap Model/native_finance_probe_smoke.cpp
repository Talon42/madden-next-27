/* Optional x86 hardware-observer synthetic fixture. Not Madden code. */
#include <windows.h>
#include <cstdio>
#include <cstring>
volatile LONG a=0,b=0,c=0,d=0;
__declspec(noinline) void sampleA(){InterlockedIncrement(&a);}
__declspec(noinline) void sampleB(){InterlockedIncrement(&b);}
__declspec(noinline) void sampleC(){InterlockedIncrement(&c);}
__declspec(noinline) void sampleD(){InterlockedIncrement(&d);}
DWORD WINAPI worker(void*){for(int i=0;i<15;++i){sampleA();sampleB();sampleC();sampleD();Sleep(100);}return 0;}
int main(int argc,char** argv){
  if(argc==2 && std::strcmp(argv[1],"single")==0) {
    std::printf("%p\n",(void*)&sampleA);std::fflush(stdout);
    Sleep(500);
    for(int i=0;i<25;++i){sampleA();Sleep(180);}
    std::printf("%ld\n",a);std::fflush(stdout);
    return a==25?0:1;
  }
  std::printf("%p %p %p %p\n",(void*)&sampleA,(void*)&sampleB,(void*)&sampleC,(void*)&sampleD);std::fflush(stdout);
  Sleep(600);
  HANDLE h[2];h[0]=CreateThread(nullptr,0,worker,nullptr,0,nullptr);h[1]=CreateThread(nullptr,0,worker,nullptr,0,nullptr);
  if(!h[0]||!h[1])return 2;
  WaitForMultipleObjects(2,h,TRUE,INFINITE);
  CloseHandle(h[0]);CloseHandle(h[1]);
  std::printf("%ld %ld %ld %ld\n",a,b,c,d);std::fflush(stdout);
  return a==30&&b==30&&c==30&&d==30?0:1;
}
