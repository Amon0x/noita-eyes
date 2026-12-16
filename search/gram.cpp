// Generic two PT-dependent updates followed by static base B
// h0=74..82, require that common prefixes are the same after one round.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <numeric>
#include <fstream>
#include <sstream>
#include <array>
#include <vector>
#include <string>
#include <chrono>
#include <immintrin.h>
using namespace std;
using u=unsigned int;using b=unsigned char;
using P=array<b,83>;
P id,d0,d1;
vector<P> keys;
inline int mod(int a){return (a+83*10000)%83;}
P inv(P a){P r;for(int i=0;i<83;i++)r[a[i]]=i;return r;}
P mul(P a,P b){P r;for(int i=0;i<83;i++)r[i]=a[b[i]];return r;}
P aff(int a,int b){P r;for(int i=0;i<83;i++)r[i]=mod(a*i+b);return r;}
u pm(u s,int n){for(int i=0;i<abs(n);i++)s=uint64_t(s)*(n<0?1407677000:16807)%2147483647;return s;}
P shuf(int offset=0,int n=83){P r=id;u s=pm(234899046,offset);
 for(int i=n-1;i>0;i--){s=pm(s,1);int j=((uint64_t)i*s+1073741823)/2147483647;swap(r[i],r[j]);}return r;
}
struct alignas(64) Op{
 union{
  struct {__m512i lo,hi;};
  b t[128];
 };
 Op(){}
 Op(P d){lo=hi=_mm512_setzero_si512();memcpy(t,&d,83);}
 __forceinline __m512i operator()(__m512i v) const {return _mm512_permutex2var_epi8(lo,v,hi);}
 __forceinline b operator()(int i)const{return t[i];}
};
struct Rule{
 Op r[83];
 string label;
};
vector<Rule> prim,sec;
struct alignas(64) Base {Op op;string label;};
vector<Base> bases;
int C[9][150];
int L[9]={99,103,118,102,137,124,119,120,114};
__m512i initial; b order[88];int mark[9][83],nmark[9];
double elapsed(){static auto t=chrono::steady_clock::now();return chrono::duration<double>(chrono::steady_clock::now()-t).count();}
void init(const char* file){
 iota(id.begin(),id.end(),0);
 d0=shuf();d1=inv(d0);
 ifstream f(file);for(int i=0;i<9;i++)for(int j=0;j<L[i];j++)f>>C[i][j];
 b map[83]={},t[64]={};int w=0;
 for(int i=0;i<83;i++){int v=C[1][i];if(!map[v])t[w]=v,map[v]=++w;order[i]=map[v]-1;}
 initial=_mm512_loadu_si512(t);
 int lens[]={0,25,25,3,6,6,10,21,21};
 for(int i=1;i<9;i++){
   bool seen[83]={};for(int j=1;j<lens[i];j++){
    int c=C[i][j];if(!seen[c])mark[i][nmark[i]++]=c;seen[c]=1;
   }
 }
}
inline int sym(__m512i v,b i){return b(_mm_cvtsi128_si32(_mm512_castsi512_si128(_mm512_permutexvar_epi8(_mm512_set1_epi8(i),v))));}
long long tested=0,passed=0;
void verify(const Rule&A,const Rule&B,const Base&F){
 int p[9][150];
 int hits=0,usage[83]={};
 for(int i=0;i<9;i++){
  P y=id;
  for(int t=0;t<L[i];t++){
   int x=p[i][t]=y[C[i][t]];usage[x]++;
   for(int j=0;j<83;j++)y[j]=F.op(B.r[x](A.r[x](y[j])));
  }
 }
 for(int t=35;t<=52;t++)hits+=p[1][t]==p[1][t+30];
 if(hits>=16){printf("\n%d/18 labels=%d  %s + %s + %s\n",hits,83-int(count(usage,usage+83,0)),A.label.c_str(),B.label.c_str(),F.label.c_str());
  for(int k=0;k<2;k++){for(int j=0;j<26;j++)printf("%d ",p[k][j]);puts("");}fflush(stdout);}
}
inline bool valid(const Rule &A,const Rule&B){
 for(int i=1;i<9;i++){
   int e=i==3?0:i==6?4:i-1;
   for(int j=0;j<nmark[i];j++){
    int c=mark[i][j];
    if(B.r[74+e](A.r[74+e](c))!=B.r[74+i](A.r[74+i](c)))return false;
   }
 }
 return true;
}
void eval(const Rule&A,const Rule&B){
 tested++;
 if(!valid(A,B))return;
 passed++;
 alignas(64) Op op[83];
 for(int i=0;i<83;i++){
   op[i].lo=B.r[i](A.r[i].lo);
   op[i].hi=B.r[i](A.r[i].hi);
 }
 constexpr int n=6;
 for(int j=0;j<bases.size();j+=n){
   __m512i v[n]; int score[n]={};b z[18][n];
   for(int h=0;h<n;h++)v[h]=initial;
   int t=0;
   for(;t<=82;t++){
    int c=order[t];
    #pragma clang loop unroll(full)
    for(int h=0;h<n;h++){
      int x=sym(v[h],c);
      v[h]=bases[j+h].op(op[x](v[h]));
      if(t>=35&&t<=52)z[t-35][h]=x;
      if(t>=65)score[h]+=z[t-65][h]==x;
    }
    if(t==69&&*max_element(score,score+n)<3)break;
   }
   if(t>82)for(int h=0;h<n;h++)if(score[h]>=16)verify(A,B,bases[j+h]);
 }
}
void base(int limit){
 for(int i=0;i<83;i++)bases.push_back({Op(aff(1,i)),"rot"+to_string(i)});
 for(int off:{0,82,-82,83,-83,164,-164,1,-1,81,-81}){
  P p=shuf(off);bases.push_back({Op(p),"pm"+to_string(off)});bases.push_back({Op(inv(p)),"pmInv"+to_string(off)});
 }
 for(int a=2;a<83;a++)for(int b=0;b<83;b++)bases.push_back({Op(aff(a,b)),"aff"+to_string(a)+","+to_string(b)});
 if(limit>0&&limit<bases.size())bases.resize(limit);
 while(bases.size()%6)bases.push_back(bases.front());
}
// old index v mapped to new index after moving x to q
int move(int m,int v,int x,int q){
 int l=min(q,x),h=max(q,x);
 switch(m){
 case 0:return v;
 case 1:return v==x?q:v==q?x:v;
 case 2:return v==x?q:(l<=v&&v<=h?v+(x>q?1:-1):v);
 case 3:return l<=v&&v<=h?q+x-v:v;
 case 4:return v==x?q:(mod(v-x)<=mod(q-x)?mod(v-1):v);
 case 5:return v==x?q:(mod(v-q)<=mod(x-q)?mod(v+1):v);
 case 6:return mod(v-x)<=mod(q-x)?mod(q+x-v):v;
 case 7:return mod(v-q)<=mod(x-q)?mod(q+x-v):v;
 case 8:return mod(v+q-x);
 case 9:return mod(q+x-v);
 case 10:return v==x?q:(v==q?x:(l<v&&v<h?q+x-v:v));
 case 11:return v<l?l-1-v:v>h?83+h-v:x+q-v;
 case 12:return v<l?l-1-v:v>h?83+h-v:v==x?q:v==q?x:v;
 case 13:return v==x?q:mod(q+(v<x?x-v:v));
 case 14:return v==x?q:mod(q+(v<x?v+1:83+x-v));
 case 15:return v==x?q:mod(q+(v<x?82-v:v-x));
 default:return v;
 }
}
string desc(int m,int a,int b){return to_string(m)+"("+to_string(a)+","+to_string(b)+")";}
Rule build(int m,P f,P g,string label){
 Rule r;r.label=label;
 for(int p=0;p<83;p++){
  P d;
  for(int i=0;i<83;i++)d[i]=move(m,i,f[p],g[p]);
  #ifndef NDEBUG
  P z=d;sort(z.begin(),z.end());if(z!=id){printf("bad %s %d",label.c_str(),p);exit(1);}
  #endif
  r.r[p]=Op(d);
 }
 return r;
}
void grammar(int kind){
 if(kind==0||kind==1){
  for(int m=1;m<=15;m++){
    for(int q=0;q<83;q++){
     if(kind==1&&q!=82&&q!=0&&q!=1&&q!=41)continue;
     prim.push_back(build(m,id,aff(0,q),desc(m,0,q)));
    }
  }
  for(int m=1;m<=7;m++){
    for(int v:{0,1,-1,2})for(int b=0;b<83;b++){sec.push_back(build(m,id,aff(v,b),desc(m,v,b)));}
    for(int b=0;b<83;b++)for(int c:{0,1,2,41,82}){
     sec.push_back(build(m,aff(1,b),aff(0,c),"c"+desc(m,b,c)));
    }
  }
 }
}
int main(int argc,char**argv){
 elapsed();init(argv[1]);grammar(atoi(argv[2]));base(atoi(argv[3]));
 int order=atoi(argv[4]);
 int n=0;
 for(auto&a:prim){
  for(auto&b:sec)if(order)eval(b,a);else eval(a,b);
  if(++n%20==0){printf("time %.2f rule %d/%d pairs %lld valid %lld tests %lld\n",elapsed(),n,int(prim.size()),tested,passed,passed*bases.size());fflush(stdout);}
 }
 printf("done %.2f rule %d/%d pairs %lld valid %lld tests %lld\n",elapsed(),n,int(prim.size()),tested,passed,passed*bases.size());
}
