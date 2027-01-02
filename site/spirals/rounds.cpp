// rounds SQUARES ROWS G CX CY HEADING : checks a growing spiral of Langton's ant for ALL rounds, in two stages. Written by Claude Code for Bartosz Naskręcki. BSD Zero Clause licence.
// SQUARES: the number of black squares, then one "x y" per line (x east, y north). ROWS: the number of rows, then one row "word a c" per line ("-" is an empty word).
// Round n = 0, 1, 2, ... consists, row after row, of the word and then a + c*n copies of the wall. HEADING at the start: 0 north, 1 east.
// Stage 1: a plain ant walks G rounds, and every single turn is compared with the rows.
// Stage 2: from the board that is then there, all later rounds at once. The plane is cut into four quarters by x <= CX and y <= CY. In a quarter U and W count the squares outwards from the cuts,
//   and one round moves every piece by (+2,+2). So a square (U,W) is read by the entries e of the quarter's list with the same U-W, in round (U-Ue)/2 >= 0, first by round, then by time.
//   The ant follows the rows for ever if along every such line the turns alternate, and every square has the colour that its first reader needs.
//   Growing walls go on without end beyond the cut; their missing copies never lie in the quarter (checked). Squares that nobody reads again may have any colour.
// The spiral with six laps by blueprint202609 (1,514,468 squares): take R6-initial-black-cells.txt.xz (unpack it with xz -d) and check/formula.txt from
//   https://github.com/blueprint202609/langton-ant-19/tree/a91a9ed32b09387646a2a13374246b6f3bb2bb62/multi-spirals/r6-six-laps , then
//   c++ -O3 -std=c++17 rounds.cpp -o rounds && ./rounds R6-initial-black-cells.txt formula.txt 60 -2413 -3839 0
//   Its corners lie over each other at first, so stage 1 is needed. They are apart after 40 rounds: G = 40 is enough, G = 36 is rejected. A few seconds and 600 MB of memory.
//   G = 4700 gives the same result: 18,092,499,600 steps, each one compared with the rows, in less than a minute.
// The spirals with five laps need no stage 1: G = 0, heading 1, and the cuts that stand in five.cpp.
// At the end three squares change their colour as a control: one that must be black and one that must be white have to be rejected, one that is never read again has to be accepted.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include <algorithm>
#include <map>
using namespace std; typedef long long ll;
const string V="RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR"; const int DX[4]={0,1,0,-1},DY[4]={1,0,-1,0};
struct Row{string w; ll a,c;}; struct Ev{int d,U,row,j; short pos; bool black;};
int CX,CY,H0; int SIDE,OFF; vector<uint64_t> G;
bool get(int x,int y){ ll k=(ll)(y+OFF)*SIDE+x+OFF; return G[k>>6]>>(k&63)&1; } void flip(int x,int y){ ll k=(ll)(y+OFF)*SIDE+x+OFF; G[k>>6]^=1ULL<<(k&63); }
#define DIE(...) do{printf("REJECTED: " __VA_ARGS__);puts("");return false;}while(0)
pair<int,int> needB{1<<30,0},needW{1<<30,0},idle{1<<30,0}; // a square that must be black, one that must be white, one that is never read again: for the controls
bool later(vector<Row> R,ll g,bool quiet){
  for(auto&r:R) r.a+=r.c*g; int n=R.size(); vector<Ev> E[4]; int ext=0;
  auto quarter=[&](int vx,int vy){return (vx>0?1:0)+(vy>0?2:0);}; auto loc=[&](int q,int x,int y,int&U,int&W){U=q&1?x-CX-1:CX-x; W=q&2?y-CY-1:CY-y;};
  int sx=2*g,sy=2*g,x=sx,y=sy,h=H0,vx=2,vy=2; ll steps=0,grow=0; struct Strip{int q,row,x,y,h,Dx,Dy,dir,j0;}; vector<Strip> S;
  for(int i=0;i<n;i++){ auto&r=R[i]; if(r.c<0||r.c>1||r.a<0) DIE("row %d",i); int q=quarter(vx,vy);
    auto fixed=[&](const string&w,int j0)->bool{ for(size_t k=0;k<w.size();k++){ int U,W; loc(q,x,y,U,W); if(U<0||W<0) return false; ext=max(ext,max(U,W)); E[q].push_back({U-W,U,i,j0,(short)k,w[k]=='L'}); h=(h+(w[k]=='L'?3:1))&3;x+=DX[h];y+=DY[h];steps++; } return true; };
    if(!fixed(r.w,-2000000000)) DIE("the word of row %d leaves its quarter at %d %d",i,x,y);
    if(!r.c){ for(ll j=0;j<r.a;j++) if(!fixed(V,(int)j)) DIE("the wall of row %d leaves its quarter at %d %d",i,x,y); continue; }
    if(r.a<1) DIE("growing wall %d is empty",i); int Dx,Dy; {int X=x,Y=y,H=h; for(char ch:V){H=(H+(ch=='L'?3:1))&3;X+=DX[H];Y+=DY[H];} Dx=X-x;Dy=Y-y; if(H!=h||abs(Dx)+abs(Dy)!=4) DIE("wall word");} int wx=vx+Dx,wy=vy+Dy; if(abs(wx)!=2||abs(wy)!=2) DIE("velocity after row %d: %d %d",i,wx,wy); int q2=quarter(wx,wy);
    S.push_back({q,i,x,y,h,Dx,Dy,1,0}); S.push_back({q2,i,x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,h,-Dx,-Dy,-1,(int)r.a-1});
    auto tile=[&](int X,int Y,int Q,bool want)->bool{ int H=h; for(char ch:V){ int U,W; loc(Q,X,Y,U,W); int a=Dx?U:W,b=Dx?W:U; if(b<0||(a>=0)!=want) return false; if(want) ext=max(ext,max(a,b)); H=(H+(ch=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } return true; };
    if(!tile(x,y,q,true)||!tile(x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,q2,true)) DIE("first or last copy of wall %d",i);
    if(!tile(x+(int)r.a*Dx,y+(int)r.a*Dy,q,false)||!tile(x-Dx,y-Dy,q2,false)) DIE("missing copies of wall %d are visible",i);
    x+=(int)r.a*Dx;y+=(int)r.a*Dy;steps+=32*r.a;grow++; vx=wx;vy=wy; }
  if(x!=sx+2||y!=sy+2||h!=H0||vx!=2||vy!=2) DIE("end of the round: %d %d heading %d velocity %d %d",x,y,h,vx,vy);
  const int D=ext+12; // lines beyond the extent meet only growing walls, which repeat every 4 squares: twelve lines on each side stand for all
  for(auto&s:S) for(int m=0;;m++){ int X=s.x+m*s.Dx,Y=s.y+m*s.Dy,H=s.h; bool any=false; for(int k=0;k<32;k++){ int U,W; loc(s.q,X,Y,U,W); if(abs(U-W)<=D){any=true; E[s.q].push_back({U-W,U,s.row,s.j0+s.dir*m,(short)k,V[k]=='L'});} H=(H+(V[k]=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } if(!any&&4*m>2*D+200) break; }
  ll rays=0,ev=0,black=0,good=0,dead=0; vector<size_t> at[4];
  for(int q=0;q<4;q++){ auto&L=E[q]; ev+=L.size(); sort(L.begin(),L.end(),[](const Ev&a,const Ev&b){ if(a.d!=b.d)return a.d<b.d; if((a.U&1)!=(b.U&1))return (a.U&1)<(b.U&1); if(a.U!=b.U)return a.U>b.U; if(a.row!=b.row)return a.row<b.row; if(a.j!=b.j)return a.j<b.j; return a.pos<b.pos;});
    at[q].assign(2*(2*D+1)+1,(size_t)-1);
    for(size_t i=0;i<L.size();){ size_t j=i; while(j<L.size()&&L[j].d==L[i].d&&((L[j].U^L[i].U)&1)==0) j++; rays++; at[q][2*(L[i].d+D)+(L[i].U&1)]=i; int d=L[i].d;
      if(L[i].black) DIE("line %d of quarter %d asks for black far outside",d,q);
      for(size_t k=i+1;k<j;k++) if(L[k].black==L[k-1].black) DIE("two equal turns follow each other: quarter %d line %d height %d row %d",q,d,L[k].U,L[k].row);
      for(size_t k=i+1;k<j;k++) if(L[k].U!=L[k-1].U&&L[k].black) for(int U=L[k].U;U<L[k-1].U;U+=2){ int W=U-d; if(U<0||W<0) continue; int Z=q&1?U+CX+1:CX-U,Y=q&2?W+CY+1:CY-W; if(abs(d)>ext) DIE("black outside"); if(!get(Z,Y)) DIE("square %d %d must be black and is white",Z,Y); black++; needB={Z,Y}; }
      i=j; } }
  for(ll k=0;k<(ll)G.size();k++) for(uint64_t b=G[k];b;b&=b-1){ ll c=k*64+__builtin_ctzll(b); int X=int(c%SIDE)-OFF,Y=int(c/SIDE)-OFF,U,W; int q=(X>CX?1:0)+(Y>CY?2:0); loc(q,X,Y,U,W); int d=U-W; if(abs(d)>ext) DIE("black square %d %d far outside",X,Y); auto&L=E[q]; size_t i=at[q][2*(d+D)+(U&1)]; if(i==(size_t)-1){dead++;idle={X,Y};continue;}
    size_t lo=i; while(lo<L.size()&&L[lo].d==d&&((L[lo].U^U)&1)==0&&L[lo].U>U) lo++; if(lo>=L.size()||L[lo].d!=d||((L[lo].U^U)&1)){dead++;idle={X,Y};continue;} if(!L[lo].black) DIE("square %d %d must be white and is black",X,Y); good++; }
  if(good!=black) DIE("%lld against %lld black squares",good,black);
  {auto&L=E[3]; for(size_t i=L.size()/2;i<L.size();i++) if(!L[i].black&&(i==0||L[i-1].d!=L[i].d||((L[i-1].U^L[i].U)&1))){ int U=L[i].U,W=U-L[i].d; if(U<0||W<0) continue; needW={U+CX+1,W+CY+1}; if(!get(needW.first,needW.second)) break; }}
  if(!quiet) printf("PROVED for every round from %lld on. Cuts %d %d, %lld growing walls, %lld lines, %lld reads. %lld black squares are read again, %lld never.\nThis round has %lld steps, every later one %lld more, and moves the ant by (2,2).\n",g,CX,CY,grow,rays,ev,good,dead,steps,32*grow); return true; }
int main(int c,char**v){ if(c<7){ puts("rounds SQUARES ROWS G CX CY HEADING"); return 1; } ll g=atoll(v[3]); CX=atoi(v[4]);CY=atoi(v[5]);H0=atoi(v[6]); SIDE=getenv("SIDE")?atoi(getenv("SIDE")):48000; SIDE=SIDE/64*64; OFF=SIDE/2; G.assign((size_t)((ll)SIDE*SIDE/64),0);
  ifstream f(v[2]); int n=0; f>>n; vector<Row> R(n); for(auto&r:R){f>>r.w>>r.a>>r.c; if(r.w=="-")r.w="";} if(n<1||!f){puts("rows");return 1;}
  {ifstream q(v[1]); ll m=0,k=0; q>>m; int x,y; while(q>>x>>y){ if(get(x,y)){puts("a square stands twice");return 1;} flip(x,y);k++; } if(m!=k||!m){puts("list not complete");return 1;} printf("%lld black squares\n",m);}
  if(getenv("DROP")){ int x,y; sscanf(getenv("DROP"),"%d,%d",&x,&y); flip(x,y); printf("control: %d %d flipped at the start\n",x,y); }
  int x=0,y=0,h=H0; ll t=0; for(ll r=0;r<g;r++){ for(int i=0;i<n;i++){ auto go=[&](const string&w){ for(char e:w){ ll k=(ll)(y+OFF)*SIDE+x+OFF; uint64_t&z=G[k>>6],b=1ULL<<(k&63); bool q=z&b; if(q!=(e=='L')) return false; z^=b; h=(h+(q?3:1))&3; x+=DX[h]; y+=DY[h]; t++; } return true; };
      bool ok=go(R[i].w); for(ll j=0;ok&&j<R[i].a+R[i].c*r;j++) ok=go(V); if(!ok){ printf("REJECTED: other turn in round %lld, step %lld, row %d, square %d %d\n",r,t,i,x,y); return 1; } }
    if(x!=2*(r+1)||y!=2*(r+1)||h!=H0){ printf("REJECTED: round %lld ends at %d %d heading %d\n",r,x,y,h); return 1; } if(abs(x)>OFF-9000){puts("board too small");return 1;} }
  printf("The plain ant follows the rows for %lld rounds, %lld steps, and stands on (%d,%d).\n",g,t,x,y); fflush(stdout);
  if(!later(R,g,false)) return 1; auto B=needB,W=needW,I=idle;
  for(int k=0;k<3;k++){ auto p=k==0?B:k==1?W:I; if(p.first==1<<30){ printf("control %d: no such square\n",k); continue; } printf("control: %d %d, which %s, gets the other colour: ",p.first,p.second,k==0?"must be black":k==1?"must be white":"is never read again"); fflush(stdout); flip(p.first,p.second); if(later(R,g,true)) puts("accepted"); flip(p.first,p.second); }
}
