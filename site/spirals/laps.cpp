// laps TABLE [WALK [DRAW N OUT.pgm WIDTH]] : checks a growing spiral of Langton's ant with any number of laps, for ALL rounds. Written by Claude Code for Bartosz Naskręcki. BSD Zero Clause licence.
// TABLE is a file like those of Benjamin Gundersen: https://github.com/404RubberDuck/langton-ant-research/tree/d108ef749b25ebdfd2146bea285767db4f1909ae/spirals
//   laps, number of black squares, steps of the first round / cut x y, number of words / the words / one row per corner: x y heading, drift, end x y heading, m, 1, then numbers: k is word k, -k is k copies of the wall V.
//   After the corner the ant builds a wall of m + n copies of V in round n = 0, 1, 2, ... Of the positions and headings in the rows nothing is used. The ant starts on (0,0) and faces north.
// Part 1 uses only the turns. The plane is cut into four quarters at the given cut. In a quarter U and W count the squares outwards, and one round moves every piece by (+2,+2). So a square (U,W) is read by the entries e
//   of the quarter with the same U-W, in round (U-Ue)/2 >= 0, first by round, then by time. The ant follows the table for ever if along every such line the turns alternate and no line asks for black far outside.
//   Growing walls go on without end beyond the cut; their missing copies never lie in the quarter (checked). The squares whose first reader asks for black are the start. There is no choice: each of them is needed.
// Part 2: a plain ant on this board walks WALK rounds, and every turn is compared with the table. Then one square that the first round needs is made white: the walk must fail.
//   c++ -O3 -std=c++17 -pthread laps.cpp -o laps && ./laps 6.txt 100      six and seven laps take a few seconds
//   Part 1 for nine laps needs about 6 GB of memory. Part 2 keeps the whole box as bits, and for nine laps that is about 100 GB: leave WALK out on a small computer.
//   BREAK=10 changes one turn in the table, BREAK=-7 makes two opposite walls one copy shorter: both have to be rejected.
//   DRAW writes the picture after N rounds, and COMPARE=1 compares it with a plain ant on every square (small N only).
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <string>
#include <vector>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <thread>
#include <sys/mman.h>
using namespace std; typedef long long ll; typedef unsigned long long ull;
const string V="RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR"; const int DX[4]={0,1,0,-1},DY[4]={1,0,-1,0};
const int TOP=1<<23; // heights are kept as TOP-1-U, so that they also fit when U is negative (beyond the cut)
struct Row{int w; ll a; int c;}; struct Ev{ull k,t;}; struct Run{int q,d,U,V2;}; // Run: black squares U, U+2, ... below V2 on line d of quarter q
vector<string> W; vector<Row> R; int CX,CY,LAPS; ll said,steps; int ext,D; vector<Ev> E[4]; vector<size_t> at[4]; vector<Run> B[4]; string why[4]; vector<int> lapof;
#define NO(...) do{printf("REJECTED: " __VA_ARGS__);puts("");return false;}while(0)
int quarter(int vx,int vy){return (vx>0?1:0)+(vy>0?2:0);}
void loc(int q,int x,int y,int&U,int&Z){U=q&1?x-CX:CX-1-x; Z=q&2?y-CY:CY-1-y;}
struct Strip{int q,row,x,y,h,Dx,Dy,dir,j0;}; vector<Strip> S;
bool read(const char*f){ ifstream in(f); int n; if(!(in>>LAPS>>said>>steps>>CX>>CY>>n)) NO("table"); W.assign(n+1,V); for(int i=1;i<=n;i++) in>>W[i]; string s; while(getline(in>>ws,s)){ istringstream r(s); ll v; string t; int m,one; r>>v>>v>>t>>v>>v>>v>>v>>t>>m>>one; if(!r||one!=1) NO("row"); int k; while(r>>k){ if(!k||k>n) NO("code"); R.push_back(k>0?Row{k,1,0}:Row{0,-k,0}); } R.push_back({0,m,1}); } return !R.empty(); }
// one round of the table; f(quarter, x, y, row, copy, place, black) for every read of a fixed piece
template<class F> bool round0(F f,bool first){ int x=0,y=0,h=0,vx=-2,vy=2; ll t=0; int turns=0,walls=0; if(first){ext=0;S.clear();lapof.clear();}
  for(int i=0;i<(int)R.size();i++){ auto&r=R[i]; const string&w=W[r.w]; int q=quarter(vx,vy); if(first) lapof.push_back(min(walls/4,LAPS-1));
    if(!r.c){ for(ll j=0;j<r.a;j++) for(size_t k=0;k<w.size();k++){ int U,Z; loc(q,x,y,U,Z); if(U<0||Z<0) NO("row %d leaves its quarter at %d %d",i,x,y); if(first) ext=max(ext,max(U,Z)); f(q,U,Z,i,(int)j,(int)k,w[k]=='L'); h=(h+(w[k]=='L'?3:1))&3;x+=DX[h];y+=DY[h];t++; } continue; }
    if(r.a<1) NO("growing wall %d is empty",i); int X=x,Y=y,H=h; for(char c:V){H=(H+(c=='L'?3:1))&3;X+=DX[H];Y+=DY[H];} int Dx=X-x,Dy=Y-y; if(H!=h||abs(Dx)+abs(Dy)!=4) NO("wall word"); int wx=vx+Dx,wy=vy+Dy; if(abs(wx)!=2||abs(wy)!=2) NO("drift after row %d: %d %d",i,wx,wy); int q2=quarter(wx,wy);
    if(first){ S.push_back({q,i,x,y,h,Dx,Dy,1,0}); S.push_back({q2,i,x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,h,-Dx,-Dy,-1,(int)r.a-1});
      auto tile=[&](int X,int Y,int Q,bool want)->bool{ int H=h; for(char c:V){ int U,Z; loc(Q,X,Y,U,Z); int a=Dx?U:Z,b=Dx?Z:U; if(b<0||(a>=0)!=want) return false; if(want) ext=max(ext,max(a,b)); H=(H+(c=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } return true; };
      if(!tile(x,y,q,true)||!tile(x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,q2,true)) NO("first or last copy of wall %d",i); if(!tile(x+(int)r.a*Dx,y+(int)r.a*Dy,q,false)||!tile(x-Dx,y-Dy,q2,false)) NO("missing copies of wall %d are visible",i);
      if((vx*wy-vy*wx)>0) turns++; else turns--; walls++; }
    x+=(int)r.a*Dx;y+=(int)r.a*Dy;t+=32*r.a; vx=wx;vy=wy; }
  if(x!=-2||y!=2||h||vx!=-2||vy!=2) NO("end of the round: %d %d heading %d drift %d %d",x,y,h,vx,vy); if(first){ if(t!=steps) NO("%lld steps",t); if(turns!=4*LAPS||walls!=4*LAPS) NO("%d quarter turns to the left, %d walls",turns,walls); printf("One round: %lld steps, %d quarter turns to the left around the cut, %d growing walls. Every later round has %d steps more.\n",t,turns,walls,32*walls); } return true; }
void quarterwork(int Q){ auto&L=E[Q]; size_t n=0; for(int pass=0;pass<2;pass++){ if(pass) L.reserve(n); auto put=[&](int U,int Z,int row,int j,int k,bool black){ int d=U-Z; if(abs(d)>D) return; if(!pass){n++;return;} L.push_back({((ull)(2*(d+D)+(U&1))<<24)|(ull)(TOP-1-U),((ull)row<<48)|((ull)(j+(1<<30))<<16)|(ull)(k<<1)|(ull)black}); };
    round0([&](int q,int U,int Z,int row,int j,int k,bool black){ if(q==Q) put(U,Z,row,j,k,black); },false);
    for(auto&s:S) if(s.q==Q) for(int m=0;;m++){ int X=s.x+m*s.Dx,Y=s.y+m*s.Dy,H=s.h; bool any=false; for(int k=0;k<32;k++){ int U,Z; loc(Q,X,Y,U,Z); if(abs(U-Z)<=D){any=true;put(U,Z,s.row,s.j0+s.dir*m,k,V[k]=='L');} H=(H+(V[k]=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } if(!any&&4*m>2*D+200) break; } }
  sort(L.begin(),L.end(),[](const Ev&a,const Ev&b){return a.k!=b.k?a.k<b.k:a.t<b.t;}); auto u=[&](size_t i){return TOP-1-(int)(L[i].k&((1<<24)-1));}; auto line=[&](size_t i){return L[i].k>>24;}; auto blk=[&](size_t i){return (L[i].t&1)!=0;};
  at[Q].assign(2*(2*D+1)+1,0); size_t i=0; char b[200]; for(size_t z=0;z<at[Q].size();z++){ at[Q][z]=i; if(i<L.size()&&line(i)==z){ int d=(int)(z>>1)-D; if(blk(i)){ snprintf(b,200,"line %d of quarter %d asks for black far outside",d,Q); why[Q]=b; return; } size_t j=i+1; for(;j<L.size()&&line(j)==z;j++){ if(blk(j)==blk(j-1)){ snprintf(b,200,"two equal turns follow each other: quarter %d line %d height %d row %d",Q,d,u(j),(int)(L[j].t>>48)); why[Q]=b; return; }
          if(blk(j)&&u(j)!=u(j-1)){ int low=max(u(j),max(0,d)); low+=(low^u(j))&1; if(low<u(j-1)){ if(abs(d)>ext){ why[Q]="black outside"; return; } B[Q].push_back({Q,d,low,u(j-1)}); } } } i=j; } } }
void place(int q,int d,int U,int&X,int&Y){ int Z=U-d; X=q&1?U+CX:CX-1-U; Y=q&2?Z+CY:CY-1-Z; }
// what was the last visit of a square after N rounds? 0 nobody, white; 200 nobody, black; 1+lap white, 101+lap black
int value(int X,int Y,int N){ int q=(X>=CX?1:0)+(Y>=CY?2:0),U,Z; loc(q,X,Y,U,Z); int d=U-Z; if(d>ext+4) d=ext+1+(d-ext-1)%4; else if(d<-ext-4){ d=-(ext+1+(-d-ext-1)%4); U=Z+d; } /* far lines meet only walls, which repeat every 4 squares along the wall */ auto&L=E[q]; size_t z=2*(ll)(d+D)+(U&1),lo=at[q][z],hi=at[q][z+1]; // smallest height >= U-2(N-1), latest in time
  int least=U-2*(N-1); ull k=((ull)z<<24)|(ull)(TOP-1-least); size_t i=upper_bound(L.begin()+lo,L.begin()+hi,k,[](ull a,const Ev&e){return a<e.k;})-L.begin(); if(i>lo){ int Ue=TOP-1-(int)(L[i-1].k&((1<<24)-1)); if(Ue<=U) return ((L[i-1].t&1)?1:101)+lapof[L[i-1].t>>48]; }
  i=lower_bound(L.begin()+lo,L.begin()+hi,((ull)z<<24)|(ull)(TOP-1-U),[](const Ev&e,ull a){return e.k<a;})-L.begin(); return i<hi&&(L[i].t&1)?200:0; }
int main(int c,char**v){ if(c<2||!read(v[1])) return 1; if(getenv("BREAK")){ int k=atoi(getenv("BREAK")); if(k<0){ int z=0; for(auto&r:R) if(r.c){ z++; if(z==-k||z==2-k){r.a--;steps-=32;} } } else for(auto&r:R) if(!r.c&&r.w&&!k--){ string s=W[r.w]; s[s.size()/2]^='L'^'R'; W.push_back(s); r.w=W.size()-1; break; } puts("control: the table has been changed in one place"); }
  auto none=[](int,int,int,int,int,int,bool){}; if(!round0(none,true)) return 1; D=ext+12; vector<thread> T; for(int q=0;q<4;q++) T.emplace_back(quarterwork,q); for(auto&t:T) t.join(); ll n=0,ev=0; for(int q=0;q<4;q++){ if(!why[q].empty()){ printf("REJECTED: %s\n",why[q].c_str()); return 1; } ev+=E[q].size(); for(auto&r:B[q]) n+=(r.V2-r.U)/2; }
  int x0=0,x1=0,y0=0,y1=0; for(int q=0;q<4;q++) for(auto&r:B[q]) for(int U:{r.U,r.V2-2}){ int X,Y; place(q,r.d,U,X,Y); x0=min(x0,X);x1=max(x1,X);y0=min(y0,Y);y1=max(y1,Y); }
  printf("PROVED for all rounds: %d laps in each round. %lld reads on the lines. The walk needs exactly %lld black squares, all in the box %d..%d, %d..%d. The table says %lld: %s\n",LAPS,ev,n,x0,x1,y0,y1,said,n==said?"the same":"DIFFERENT"); fflush(stdout); if(n!=said) return 1;
  int K=c>2?atoi(v[2]):0; if(K){ int m=2*K+40; round0([&](int q,int U,int Z,int,int,int,bool){ int X,Y; place(q,U-Z,U,X,Y); x0=min(x0,X);x1=max(x1,X);y0=min(y0,Y);y1=max(y1,Y); },false); x0-=m;x1+=m;y0-=m;y1+=m; ll w=((ll)x1-x0+64)/64,size=w*(y1-y0+1)*8; ull*g=(ull*)mmap(0,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON|MAP_NORESERVE,-1,0); if(g==MAP_FAILED){puts("memory");return 1;}
    ll put=0; for(int q=0;q<4;q++) for(auto&r:B[q]) for(int U=r.U;U<r.V2;U+=2){ int X,Y; place(q,r.d,U,X,Y); ll k=(ll)(Y-y0)*w+((X-x0)>>6); ull b=1ULL<<((X-x0)&63); if(g[k]&b){puts("a square stands twice");return 1;} g[k]|=b; put++; }
    auto walk=[&](int rounds)->ll{ int x=-x0,y=-y0,h=0; ll t=0; for(int n=0;n<rounds;n++){ for(auto&r:R) for(ll j=0;j<r.a+r.c*n;j++) for(char e:W[r.w]){ ull&z=g[(ll)y*w+(x>>6)]; ull b=1ULL<<(x&63); bool q=(z&b)!=0; if(q!=(e=='L')) return -1-t; z^=b; h=(h+(q?3:1))&3; x+=DX[h]; y+=DY[h]; t++; } if(x+x0!=-2*(n+1)||y+y0!=2*(n+1)||h) return -1-t; } return t; };
    ll t=walk(K); if(t<0){ printf("REJECTED: the plain ant leaves the table after %lld steps\n",-1-t); return 1; } printf("The plain ant on these %lld squares follows the table for %d rounds, %lld steps, and stands on (%d,%d), facing north.\n",put,K,t,-2*K,2*K); fflush(stdout);
    munmap(g,size); g=(ull*)mmap(0,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON|MAP_NORESERVE,-1,0); for(int q=0;q<4;q++) for(auto&r:B[q]) for(int U=r.U;U<r.V2;U+=2){ int X,Y; place(q,r.d,U,X,Y); g[(ll)(Y-y0)*w+((X-x0)>>6)]|=1ULL<<((X-x0)&63); }
    auto&r=B[0][B[0].size()/2]; int X,Y; place(0,r.d,r.U,X,Y); g[(ll)(Y-y0)*w+((X-x0)>>6)]^=1ULL<<((X-x0)&63); t=walk(1); printf("control: %d %d is white instead of black: %s",X,Y,t<0?"the ant leaves the table":"ACCEPTED, this must not be"); if(t<0) printf(" after %lld steps",-1-t); puts(""); munmap(g,size); }
  if(c>6&&string(v[3])=="DRAW"){ int N=atoi(v[4]),w=atoi(v[6]),m=(x1-x0)/60; int X0=1<<30,X1=-X0,Y0=X0,Y1=-X0; round0([&](int q,int U,int Z,int,int,int,bool){ int X,Y; place(q,U-Z,U,X,Y); X+=(q&1?2:-2)*(N-1); Y+=(q&2?2:-2)*(N-1); X0=min(X0,X);X1=max(X1,X);Y0=min(Y0,Y);Y1=max(Y1,Y); },false); m=(X1-X0)/100; X0-=m;X1+=m;Y0-=m;Y1+=m; int H=(int)((ll)w*(Y1-Y0)/(X1-X0))/3*3; FILE*o=fopen(v[5],"wb"); fprintf(o,"P5\n%d %d\n255\n",w,H); uint32_t r=12345; auto rnd=[&]{ r=r*1664525u+1013904223u; return (r>>8&0xffff)/65536.; }; for(int j=0;j<H;j++) for(int i=0;i<w;i++){ double p=rnd(),q=rnd(); fputc(value(X0+(int)((i+p)*(X1-X0)/w),Y1-1-(int)((j+q)*(Y1-Y0)/H),N),o); } fclose(o); printf("picture after %d rounds, box %d..%d %d..%d, %d x %d\n",N,X0,X1,Y0,Y1,w,H);
    if(getenv("COMPARE")){ ll s0=(X1-X0+1),s1=(Y1-Y0+1); vector<uint8_t> g((size_t)(s0*s1)); for(int q=0;q<4;q++) for(auto&r:B[q]) for(int U=r.U;U<r.V2;U+=2){ int X,Y; place(q,r.d,U,X,Y); g[(Y-Y0)*s0+X-X0]=200; } int x=-X0,y=-Y0,h=0; for(int n=0;n<N;n++) for(size_t i=0;i<R.size();i++) for(ll j=0;j<R[i].a+R[i].c*n;j++) for(char e:W[R[i].w]){ uint8_t&z=g[y*s0+x]; bool q=z>100; if(q!=(e=='L')){puts("compare: other turn");return 1;} z=(q?1:101)+lapof[i]; h=(h+(q?3:1))&3; x+=DX[h];y+=DY[h]; } ll bad=0; for(ll Y=0;Y<s1;Y++) for(ll X=0;X<s0;X++) bad+=g[Y*s0+X]!=value(X+X0,Y+Y0,N); printf("picture against the plain ant on every square of the box: %lld of %lld different\n",bad,s0*s1); } } }
