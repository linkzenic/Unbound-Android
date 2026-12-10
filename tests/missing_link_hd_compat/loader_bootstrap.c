#include <stdio.h>
#include <dlfcn.h>
int main(int argc,char** argv){if(argc!=4)return 2;const char* libs[]={"libc++_shared.so","libSDL2.so","libsoh.so"};char name[2048];for(int i=0;i<3;i++){snprintf(name,sizeof name,"%s!/lib/arm64-v8a/%s",argv[1],libs[i]);if(!dlopen(name,RTLD_NOW|RTLD_GLOBAL)){fprintf(stderr,"load %s: %s\n",libs[i],dlerror());return 3;}}void* lib=dlopen(argv[2],RTLD_NOW);if(!lib){fprintf(stderr,"verify loader: %s\n",dlerror());return 4;}int(*verify)(const char*)=dlsym(lib,"VerifyCompatibility");return verify?verify(argv[3]):5;}
