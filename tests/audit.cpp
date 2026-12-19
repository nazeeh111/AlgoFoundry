#include "factor.hpp"
using namespace af;
int main(){
    Problem line{"line",1,1,{},{},{}};
    for(int i=0;i<8;i++) line.edges.push_back({0,0,{i,0,0}});
    Work meter;
    Node root{line,inspect(line,meter.meter)};
    Node out=child(root,0,meter,FORWARD,true);
    if(out.f.moves.size()!=2) throw logic_error("direction switch");
    line.edges.resize(4);
    if(inspect(line,meter.meter).witnesses!=4) throw logic_error("line multiplicity");
    Problem rectangle{"matrix",2,2,{},{},{}};
    for(int r=0;r<2;r++) for(int c=0;c<2;c++) rectangle.edges.push_back({r,c,{0,0,0}});
    if(inspect(rectangle,meter.meter).witnesses!=2) throw logic_error("rectangle multiplicity");
    mt19937 r(8124);
    int trials=0;
    for(int i=0;i<600;i++){
        int n=1+r()%5,m=1+r()%5,h=1+r()%4;
        Problem p{"test",m,n,{},{},{}};
        for(int j=0;j<n;j++) for(int k=0;k<m;k++)
        for(int x=0;x<h;x++) for(int y=0;y<3;y++) if((!x&&!y)||r()%2)
            p.edges.push_back({j,k,{x,y,0}});
        for(auto side:{BOTH, FORWARD, BACKWARD}){
            Work w;
            Node q{p,inspect(p,w.meter,side)};
            while(!q.f.moves.empty()) {
                int idx=r()%q.f.moves.size();
                q=child(q,idx,w,side,true);
                ++trials;
            }
            auto program=compile(q.s);
        }
    }
    cout<<trials<<" audited transitions\n";
}
