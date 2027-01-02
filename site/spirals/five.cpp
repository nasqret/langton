// Checks the spiral with five laps by blueprint202609 (2,826,281 black squares) for ALL rounds. Written by Claude Code for Bartosz Naskręcki. BSD Zero Clause licence.
// From https://github.com/blueprint202609/langton-ant-19/tree/aba2bfa8fd252b07ecce9399f9b03db4042363b3/multi-spirals/r5-five-laps take R5-initial-black-cells.txt.xz (unpack it with xz -d) and check/formula.txt. Then:
//   c++ -O2 -std=c++17 five.cpp -o five && ./five R5-initial-black-cells.txt formula.txt
// It takes about two seconds. Two more numbers at the end move the two cuts, for instance -15500 -15200.
// The shorter start with 2,500,761 squares by Uriel (https://github.com/CalibratedGhosts/ant-windows, folder five-laps, short-cells.txt.xz and short-formula.txt) needs the cuts -8164 -13350.
// The start with 472,186 squares by Aether-254 (https://github.com/Aether-254/langtonsant, folder research/five-spiral-min, five_472186.txt.xz and five_472186.formula.txt) needs the cuts -2314 -2419.
//
// formula.txt describes one round of five laps in 390 rows: a word of turns, then a + c*n copies of the wall, where n = 0, 1, 2, ... is the number of the round. Twenty of the walls grow (c = 1).
// In round n every place is the place in round 0 moved by n*(vx,vy). The speed (vx,vy) is (+-2,+-2) and stays the same on a piece; a growing wall leads from one speed to the next.
// The plane is cut into four quarters by x <= CX and y <= CY. In each quarter U and W count the squares outwards from the cuts, and one round moves everything by (+2,+2).
// So the reads of round n in a quarter are a fixed list, moved by 2n. Growing walls may be continued without end beyond the cut, because the added copies never lie in the quarter (checked).
// A square (U,W) is read by the entries of the list with the same U-W and with U-Ue = 2n >= 0, first by n, then by time. It is necessary and enough that
//   the turns along each such line alternate (right on white, left on black), and the first turn that a square sees fits its colour at the start.
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>
#include <fstream>
#include <algorithm>
#include <unordered_set>
using namespace std; typedef long long ll;
const string V="RRRLRLLLLRRRRLRLLLLRLRRRRLLLLRLR"; const int DX[4]={0,1,0,-1},DY[4]={1,0,-1,0};
struct Row{string w; ll a,c;}; struct Ev{int d,U; int row,j,pos; bool black;};
int CX,CY; 
#define DIE(...) do{printf("REJECTED: " __VA_ARGS__);puts("");return 1;}while(0)
int main(int c,char**v){
  if(c<3) DIE("two files are needed: the squares and the rows"); CX=c>4?atoi(v[3]):-14790;CY=c>4?atoi(v[4]):-14860; ifstream f(v[2]); int n=0; f>>n; if(n<1) DIE("no rows"); vector<Row> R(n); for(auto&r:R){f>>r.w>>r.a>>r.c; if(r.w=="-")r.w="";}
  vector<pair<int,int>> B; {ifstream g(v[1]); size_t m=0; g>>m; int x,y; while(g>>x>>y) B.push_back({x,y}); if(!m||m!=B.size()) DIE("the list of squares is not complete");}
  {int x=0,y=0,h=1; for(char ch:V){h=(h+(ch=='L'?3:1))&3;x+=DX[h];y+=DY[h];} if(h!=1||abs(x)+abs(y)!=4) DIE("wall word");}
  vector<Ev> E[4]; int ext=0;
  auto quarter=[&](int vx,int vy){return (vx>0?1:0)+(vy>0?2:0);};
  auto loc=[&](int q,int x,int y,int&U,int&W){U=q&1?x-CX-1:CX-x; W=q&2?y-CY-1:CY-y;};
  int x=0,y=0,h=1,vx=2,vy=2; ll steps=0,grow=0; struct Strip{int q,row,x,y,h,Dx,Dy,dir,j0;}; vector<Strip> S;
  for(int i=0;i<n;i++){ auto&r=R[i]; if(r.c<0||r.c>1||r.a<0) DIE("row %d",i); int q=quarter(vx,vy);
    auto fixed=[&](const string&w,int j0)->bool{ for(size_t k=0;k<w.size();k++){ int U,W; loc(q,x,y,U,W); if(U<0||W<0){printf("row %d place %d %d velocity %d %d\n",i,x,y,vx,vy);return false;} ext=max(ext,max(U,W)); E[q].push_back({U-W,U,i,j0,(int)k,w[k]=='L'}); h=(h+(w[k]=='L'?3:1))&3;x+=DX[h];y+=DY[h];steps++; } return true; };
    if(!fixed(r.w,-2000000000)) DIE("a fixed piece leaves its quarter");
    if(!r.c){ for(ll j=0;j<r.a;j++) if(!fixed(V,(int)j)) DIE("a fixed wall leaves its quarter"); continue; }
    int x0=x,y0=y,h0=h; {int X=x,Y=y,H=h; for(char ch:V){H=(H+(ch=='L'?3:1))&3;X+=DX[H];Y+=DY[H];} x0=X-x;y0=Y-y; if(H!=h) DIE("heading");} int Dx=x0,Dy=y0; int wx=vx+Dx,wy=vy+Dy; if(abs(wx)!=2||abs(wy)!=2) DIE("velocity after row %d: %d %d",i,wx,wy); int q2=quarter(wx,wy);
    S.push_back({q,i,x,y,h0,Dx,Dy,1,0}); S.push_back({q2,i,x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,h0,-Dx,-Dy,-1,(int)r.a-1});
    // first missing copy on both sides must lie completely outside the quarter in the direction of the wall, and the whole wall inside across it; first and last copy inside
    auto tile=[&](int X,int Y,int Q,bool along,bool want)->bool{ int H=h0; for(char ch:V){ int U,W; loc(Q,X,Y,U,W); int a=Dx?U:W,b=Dx?W:U; if(b<0) return false; if(along&&((a>=0)!=want)) return false; if(want&&along) ext=max(ext,max(a,b)); H=(H+(ch=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } return true; };
    if(!tile(x,y,q,true,true)||!tile(x+(int)(r.a-1)*Dx,y+(int)(r.a-1)*Dy,q2,true,true)) DIE("first or last copy of wall %d",i);
    if(!tile(x+(int)r.a*Dx,y+(int)r.a*Dy,q,true,false)||!tile(x-Dx,y-Dy,q2,true,false)) DIE("missing copies of wall %d are visible",i);
    x+=(int)r.a*Dx;y+=(int)r.a*Dy;steps+=32*r.a;grow++; vx=wx;vy=wy; }
  if(x!=2||y!=2||h!=1||vx!=2||vy!=2) DIE("end of the round: %d %d heading %d velocity %d %d",x,y,h,vx,vy);
  const int D=ext+12; // rays |U-W| <= D; beyond ext only the strips count, with period 4
  for(auto&s:S) for(int m=0;;m++){ int X=s.x+m*s.Dx,Y=s.y+m*s.Dy,H=s.h; bool any=false; for(int k=0;k<32;k++){ int U,W; loc(s.q,X,Y,U,W); if(abs(U-W)<=D){any=true; E[s.q].push_back({U-W,U,s.row,s.j0+s.dir*m,k,V[k]=='L'});} H=(H+(V[k]=='L'?3:1))&3;X+=DX[H];Y+=DY[H]; } if(!any&&4*m>2*D+200) break; }
  vector<uint64_t> bs; bs.reserve(B.size()); for(auto&p:B) bs.push_back(((uint64_t)(uint32_t)p.first<<32)|(uint32_t)p.second); sort(bs.begin(),bs.end()); if(adjacent_find(bs.begin(),bs.end())!=bs.end()) DIE("a square stands twice in the list"); ll painted=0; ll rays=0,ev=0;
  for(int q=0;q<4;q++){ auto&L=E[q]; ev+=L.size(); sort(L.begin(),L.end(),[](const Ev&a,const Ev&b){ if(a.d!=b.d)return a.d<b.d; if((a.U&1)!=(b.U&1))return (a.U&1)<(b.U&1); if(a.U!=b.U)return a.U>b.U; if(a.row!=b.row)return a.row<b.row; if(a.j!=b.j)return a.j<b.j; return a.pos<b.pos;});
    for(size_t i=0;i<L.size();){ size_t j=i; while(j<L.size()&&L[j].d==L[i].d&&((L[j].U^L[i].U)&1)==0) j++; rays++;
      if(L[i].black) DIE("ray %d of quarter %d asks for black far outside",L[i].d,q);
      for(size_t k=i+1;k<j;k++) if(L[k].black==L[k-1].black) DIE("two equal turns follow each other: quarter %d ray %d height %d row %d",q,L[k].d,L[k].U,L[k].row);
      int d=L[i].d; if(abs(d)>ext){ if(L[i].U>abs(d)&&d>0) DIE("outer ray"); }
      for(size_t k=i+1;k<j;k++) if(L[k].U!=L[k-1].U&&L[k].black) for(int U=L[k].U;U<L[k-1].U;U+=2){ int W=U-d; if(U<0||W<0) continue; int X=q&1?U+CX+1:CX-U,Y=q&2?W+CY+1:CY-W; uint64_t key=((uint64_t)(uint32_t)X<<32)|(uint32_t)Y; if(!binary_search(bs.begin(),bs.end(),key)) DIE("square %d %d must be black and is white",X,Y); painted++; if(abs(d)>ext) DIE("black outside"); }
      i=j; }
  }
  // Lines farther out than the extent meet only growing walls, and these repeat every 4 squares: the twelve lines checked beyond it on each side stand for all of them.
  if(painted!=(ll)bs.size()) DIE("%lld black squares are needed, the board has %zu",painted,bs.size());
  printf("PROVED for all rounds. Cuts %d %d, %lld growing walls, %lld lines, %lld reads. The walk needs exactly the %lld black squares of the list.\nRound 0 has %lld steps, every later round %lld more. After each round the ant stands two squares farther in both directions.\n",CX,CY,grow,rays,ev,painted,steps,32*grow);
}
