// Read the integer stream from catalogue.py --emit.
// A pass requires an exact translation test on the entire future footprint.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <vector>

constexpr int R=512, D=2*R, O=R*D+R, P=104, cap=750000;
constexpr int step[4]={D,1,-D,-1};
int radius(int z) { return std::max(std::abs(z/D-R),std::abs(z%D-R)); }

struct Trial {
    std::vector<uint8_t> B, odd;
    std::vector<int> path;
    Trial(): B(D*D),odd(D*D),path(cap+1) {}

    bool translates(int t,int v,int r) {
        // At time t, B is the end board and B xor odd is the start board.
        for(int i=t-P;i<t;++i) odd[path[i]] ^= 1;
        bool ok=true;
        for(int i=t-P;ok && i<t;++i) {
            for(int z=path[i];radius(z)<=r;z+=v) {
                if((B[z]^odd[z])!=B[z+v]) { ok=false;break; }
            }
        }
        for(int i=t-P;i<t;++i) odd[path[i]] ^= 1;
        return ok;
    }

    int test(int r) {
        uint64_t recent=0,prior=0;
        int h=0,prev=0,z=O,result=-1,t=0;
        while(t<cap) {
            path[t++]=z;
            recent=(recent<<1)|B[z];
            h=(h+1+2*B[z])&3;
            B[z]^=1;
            z+=step[h];
            r=std::max(r,radius(z));
            if(r>R-4) break; // a resource limit is never a certificate
            if(t%P) continue;
            const int v=z-path[t-P];
            if(t>=2*P && recent==prior && h==prev &&
              (std::abs(v)==2*D-2 || std::abs(v)==2*D+2) &&
              translates(t,v,r)) {
                result=t-P;
                break;
            }
            prior=recent;
            prev=h;
        }
        while(t>0) B[path[--t]]^=1;
        return result;
    }
};

struct Row {
    int n,u,r=0,worst=0,bad=0;
    std::vector<int> sites,failed;
};

int main() {
    std::vector<Row> rows;
    int n,u;
    while(std::cin>>n) {
        if(!(std::cin>>u) || n<12 || n>741 || u<0) return 2;
        Row row{};
        row.n=n; row.u=u;
        for(int j=0,x,y;j<n;j++) {
            if(!(std::cin>>x>>y) || x < -R+4 || x>R-4 || y < -R+4 || y>R-4) return 2;
            int z=O+x+y*D;
            if(std::find(row.sites.begin(),row.sites.end(),z)!=row.sites.end()) return 2;
            row.r=std::max(row.r,radius(z));
            row.sites.push_back(z);
        }
        rows.push_back(row);
    }
    if(!std::cin.eof() || rows.empty()) return 2;
    #pragma omp parallel
    {
        Trial e;
        #pragma omp for schedule(dynamic)
        for(int i=0;i<int(rows.size());++i) {
            auto &a=rows[i];
            for(int z:a.sites) e.B[z]=1;
            for(int j=0;j<a.n;++j) {
                int z=a.sites[j];
                e.B[z]=0;
                int t=e.test(a.r);
                e.B[z]=1;
                if(t<0) a.failed.push_back(j);
                a.worst=std::max(a.worst,t);
            }
            for(int z:a.sites) e.B[z]=0;
        }
    }
    int total=0,bad=0;
    std::cout<<"size,cut,latest_104_start,unresolved\n";
    for(auto &a:rows) {
        total+=a.n;
        bad+=int(a.failed.size());
        std::cout<<a.n<<','<<a.u<<','<<a.worst<<','<<a.failed.size()<<'\n';
        for(int j:a.failed) std::cerr<<"unresolved "<<a.n<<' '<<a.u<<' '<<j<<'\n';
    }
    std::cerr<<rows.size()<<" starts, "<<total<<" deletions, "<<bad<<" unresolved\n";
    return bad?1:0;
}
