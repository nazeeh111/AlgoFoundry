// Exhaust all representable IDs, and compare live responses with
// direct evaluation including streams near both saturation thresholds.
#include "../src/rice_refresh.hpp"
#include <iostream>
#include <random>
#include <string>
using namespace rice;
using namespace std;

void check(bool ok) {
    if (!ok) throw runtime_error("refresh disagreement");
}

int main(int argc,char** argv) {
    const bool all=argc==2 && string(argv[1])=="full";
    check(all || argc==1);
    mt19937_64 engine(93115742);
    bool rejected=false;
    try { Refresh outside(33); } catch (const invalid_argument&) {rejected=true;}
    check(rejected);
    cout<<"bytes "<<sizeof(Refresh)<<endl;
    for (unsigned jump=34;jump<=39;++jump) {
        Refresh coder(jump);
        cout<<jump<<" "<<coder.size(false)<<" "<<coder.size(true)<<endl;
        for (bool phase:{false,true}) {
            unsigned size=coder.size(phase);
            check(size<=(1U<<22));
            for (unsigned i=0;i<(all?size:2000u);++i) {
                unsigned id=all ? i : unsigned(engine()%size);
                check(coder.invert(id,phase)==id);
            }
        }
        unsigned num=all ? 20000:500;
        for (unsigned rep=0;rep<num;++rep) {
            array<unsigned,16> costs{};
            auto state=coder.begin();
            unsigned width=engine()%17;
            Choice result{};
            for (unsigned i=1;i<=64;++i) {
                auto x=uint16_t(engine()%(1u<<width));
                if (rep%3==0 && engine()%4) x=0;
                if (rep%9==2 && i>jump) x=65535;
                if (rep%9==3) x=i<jump ? 0:65535;
                if (rep%9==4) x=i%2 ? 65535:1;
                if (rep%9==5) x=engine()%2 ? 32768:32767;
                if (rep%9==6) x=i<jump && i%7==0 ? 49152:0;
                if (rep%9==7) x=i<jump && i%5==0 ? 65535:0;
                if (rep%9==8) x=i==jump ? 65535:0;
                for (unsigned k=0;k<16;++k) costs[k]+=k+1+(x>>k);
                auto last=state;
                if (i<jump) state=coder.early(last,x);
                else if (i==jump) state=coder.boundary(last,x);
                else if (i<64) state=coder.late(last,x);
                else result=coder.finish(last,x);
                if (i!=jump && !x) check(last==state);
            }
            unsigned best=unsigned(min_element(costs.begin(),costs.end())-costs.begin());
            check(result.shift==best && result.bits==costs[best]);
        }
        cout<<"streams "<<num<<endl;
    }
    cout<<"OK"<<endl;
}
