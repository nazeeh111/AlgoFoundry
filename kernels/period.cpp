// Fully integer decision kernel. Inputs and overflow bounds checked in Python.
#include <algorithm>
#include <cstdint>
#include <limits>
#include <vector>

using I=std::int64_t;
using Row=std::vector<I>;

static I energy(const Row& x) {
    I s=0,q=0;
    for (I a:x) { s+=a; q+=a*a; }
    return I(x.size()+1)*q-s*s;
}

extern "C" int period_search(int p,int d,int k,int count,int steps,int tenure,int variant,
    const I *v,const I *off,const I *thresholds,const I *mat,const I *initial,const I *ties,
    I *history,int scales,const I *policy,const I *draws) {
    if (p<7 || p>127 || d!=p/2-1 || k<1 || k>32 || steps<0 || steps>4096 ||
        count<1 || count>256 || tenure<0 || tenure>p-4 || variant<0 || variant>3 || scales<1 || scales>32) return -1;
    const int n=p*p;
    int builds=0;
    std::vector<Row> tables(k);
    for (int trial=0;trial<count;++trial) {
        Row state(initial+trial*p,initial+(trial+1)*p);
        Row disabled(p,-1),x(off,off+d),gradient(d);
        for (int a=0;a<p;++a) {
            if (state[a]<0 || state[a]>=p) return -2;
            for (int i=0;i<d;++i) x[i]+=v[(a*p+state[a])*d+i];
        }
        I record=std::numeric_limits<I>::max();
        int stuck=0;
        for (int t=0;t<=steps;++t) {
            I e=energy(x);
            I *log=history+4*(trial*(steps+1)+t);
            log[0]=e;
            if (e==0 || t==steps) break;
            if (e<record) { record=e; stuck=0; } else ++stuck;
            int bucket=int(std::lower_bound(thresholds,thresholds+scales-1,e)-thresholds);
            int condition=4*bucket+(stuck<2?stuck:stuck<=4?2:3);
            int bin=bucket;
            if (variant==3) {
                const I *row=policy+k*condition;
                bin=int(std::upper_bound(row,row+k,draws[trial*steps+t])-row);
            }
            if (bin<0 || bin>=k) return -4;
            const I *a_mat=mat+2*bin*d*d,*b_mat=a_mat+d*d;
            Row& mapped=tables[bin];
            if (mapped.empty()) {
                ++builds;
                mapped.assign(n*d,0);
                for (int j=0;j<n*d;j+=d) {
                    for (int b=0;b<d;++b) {
                        I u=v[j+b];
                        const I *r=b_mat+b*d;
                        for (int i=0;i<d;++i) mapped[j+i]+=u*r[i];
                    }
                }
            }
            for (int i=0;i<d;++i) {
                I s=0;
                for (int j=0;j<d;++j) s+=a_mat[i*d+j]*x[j];
                gradient[i]=2*s;
            }
            const I *tie=ties+3*(trial*steps+t);
            const bool diversify=variant==1 || (variant==3 && bin==0) || (variant==2 && stuck>=5 && (stuck-5)%6==0);
            I best=std::numeric_limits<I>::max(),priority=-1;
            int choice=-1,eligible=0;
            for (int a=1;a<p;++a) {
                const int old=int(state[a]),src=(a*p+old)*d;
                for (int b=0;b<p;++b) if (b!=old) {
                    const int id=a*p+b,dst=id*d;
                    I cost=0;
                    bool changed=false,success=true;
                    for (int i=0;i<d;++i) {
                        I diff=v[dst+i]-v[src+i];
                        changed|=(diff!=0);
                        success&=(x[i]+diff==0);
                        cost+=diff*(gradient[i]+mapped[dst+i]-mapped[src+i]);
                    }
                    if (!changed || (disabled[a]>=t && !success)) continue;
                    ++eligible;
                    if (diversify) cost=0;
                    if (success) cost=std::numeric_limits<I>::min();
                    I rank=(id*tie[0]+tie[1])%n;
                    if (cost<best || (cost==best && rank>priority)) {
                        best=cost; priority=rank; choice=id;
                    }
                }
            }
            if (choice<0) return -3;
            int a=choice/p,src=(a*p+int(state[a]))*d;
            for (int i=0;i<d;++i) x[i]+=v[choice*d+i]-v[src+i];
            state[a]=choice%p;
            disabled[a]=t+(variant==2?int(tie[2]):tenure);
            log[1]=choice; log[2]=eligible; log[3]=variant==3?condition*k+bin:bin;
        }
    }
    return builds;
}
