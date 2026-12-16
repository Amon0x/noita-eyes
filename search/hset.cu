// Is the first symbol the encryption of an ordered index under an RNG shuffle?
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <chrono>
#include <cuda_runtime.h>
#define ok(x) do{auto e=(x);if(e!=cudaSuccess){printf("CUDA error: %s (%d)\n",cudaGetErrorString(e),__LINE__);exit(1);}}while(0)
typedef unsigned int u32;
using u8=unsigned char;
constexpr int block=128;
struct entry { u32 seed,pass,base,step,mode,score; };
constexpr int listsize=1024;
struct result {u32 n; entry list[listsize];};
__constant__ u32 H[]={50,80,36,76,63,34,27,77,33};
struct cards {
 u8 s[21][block][4];
 __device__ __forceinline__ u8& operator[](int i){return s[i>>2][threadIdx.x][i&3];}
 __device__ __forceinline__ void swap(int i,int j){int x=(*this)[i];(*this)[i]=(*this)[j];(*this)[j]=x;}
};
template<int kind> __device__ __forceinline__ u32 advance(u32& st, u32 n){
 if constexpr(kind==0||kind==1||kind==2){
    st=214013*st+2531011; u32 x=(st>>16)&32767;
    if constexpr(kind==1)return x*n>>15;
    if constexpr(kind==2){while(x>32767-32768%n){st=214013*st+2531011;x=(st>>16)&32767;}}
    return x%n;
 } else if constexpr(kind==3||kind==4||kind==5){
    unsigned long long m=(unsigned long long)st*(kind==5?48271:16807);
    u32 lo=(u32)m&0x7fffffffu,hi=(u32)(m>>31);
    st=lo+hi;
    if(st>=2147483647)st-=2147483647;
    if constexpr(kind==4)return st%n;
    return __umulhi(st*2,n);
 } else if constexpr(kind==6){
    st=1103515245*st+12345;
    return ((st>>16)&32767)%n;
 } else if constexpr(kind==7){
    st=1664525*st+1013904223; return st%n;
 }
 return 0;
}
__device__ __forceinline__ int delta(int v, int b){
  int w=v-b;
  return w<-41?w+83:(w>41?w-83:w);
}
__device__ __forceinline__ void check(cards& d,u32 seed,int pass,result *res){
 int b=d[50],lo=0,hi=0;
 #pragma unroll
 for(int i=1;i<9;i++){
   int w=delta(d[H[i]],b);
   lo=min(lo,w);hi=max(hi,w);
 }
 if(hi-lo<10){int a=atomicAdd(&res->n,1);if(a<listsize)res->list[a]={seed,(u32)pass,(u32)b,(u32)(lo+83),0,(u32)(hi-lo+1)};}
 int x=0;
 #pragma unroll
 for(int i=0;i<83;i++)x=d[i]==50?i:x;
 lo=hi=0;
 #pragma unroll
 for(int i=-9;i<=9;i++){
   int v=d[(x+83+i)%83];
   int good=(v==50)|(v==80)|(v==36)|(v==76)|(v==63)|(v==34)|(v==27)|(v==77)|(v==33);
   lo+=(i<0)*good;hi+=(i>0)*good;
 }
 if(hi+lo<8)return;
 lo=hi=0;
 for(int i=-9;i<=9;i++){
   int v=d[(x+83+i)%83];
   if(v==50||v==80||v==36||v==76||v==63||v==34||v==27||v==77||v==33){lo=min(lo,i);hi=max(hi,i);}
 }
 if(hi-lo<10){int a=atomicAdd(&res->n,1);if(a<listsize)res->list[a]={seed,(u32)pass,(u32)x,(u32)(lo+83),1,(u32)(hi-lo+1)};}
}
template<int kind,int form> __global__ void sweep(u32 offset,result* res){
 __shared__ cards d;
 u32 seed=offset+blockIdx.x*block+threadIdx.x;
 u32 state=seed;
 #pragma unroll
 for(int i=0;i<83;i++)d[i]=i;
 #pragma unroll 1
 for(int pass=0;pass<2;pass++){
  #pragma unroll
  for(int j=0;j<(form>=2?83:82);j++){
    int i=(form==1?82-j:(form==0?j+1:(form==2?j:82-j)));
    int r=advance<kind>(state,form>=2?83:i+1);
    d.swap(i,r);
  }
  check(d,seed,pass,res);
 }
}
template<int k,int f> void run(result* dev,u32 start,long long total){
 auto t0=std::chrono::steady_clock::now();
 ok(cudaMemset(dev,0,sizeof(result)));
 for(long long z=0;z<total;z+=1<<22){
   sweep<k,f><<<(1<<22)/block,block>>>(start+(u32)z,dev);ok(cudaDeviceSynchronize());
 }
 result r;ok(cudaMemcpy(&r,dev,sizeof(r),cudaMemcpyDeviceToHost));
 double sec=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
 printf("gen=%d form=%d start=%u count=%lld elapsed=%.3fs (%.0f M/s) candidates=%d\n",k,f,start,total,sec,total/1e6/sec,r.n);
 for(int j=0;j<r.n&&j<listsize;j++){
   auto e=r.list[j];printf("  %d/9 seed=%u round=%u base=%u step=%u inverse=%u\n",e.score,e.seed,e.pass+1,e.base,e.step,e.mode);
 }
 fflush(stdout);
}
int main(int argc,char **argv){
 result* d;ok(cudaMalloc(&d,sizeof(result)));
 int a=atoi(argv[1]),b=atoi(argv[2]),mode=atoi(argv[3]);
 long long count=1LL<<atoi(argv[4]);u32 start=argc>5?strtoul(argv[5],0,0):0;
 #define row(k) if(a<=k&&k<=b){if(mode&1)run<k,0>(d,start,count);if(mode&2)run<k,1>(d,start,count);if(mode&4)run<k,2>(d,start,count);if(mode&8)run<k,3>(d,start,count);}
 row(0);row(1);row(2);row(3);row(4);row(5);row(6);row(7);
 ok(cudaFree(d));
}
