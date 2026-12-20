// Post-hoc discrete control. Every signed support is split after its
// third lowest index. Only pairs with opposite exact row sums are joined.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
using namespace std;
using Val=int64_t;
constexpr int width=77;
constexpr int indexRows=8;
using Key=array<Val,indexRows>;
using Half=array<int,3>;
struct Entry {
    Key key{};
    Half terms{};
};
void verify(bool p) {
    if(!p) throw logic_error("discrete control invariant");
}
struct Control {
    vector<array<Val,width>> rows;
    vector<array<Val,21>> den;
    vector<Entry> index;
    vector<array<int,6>> examples;
    Val hit=0,legal=0,queries=0,joined=0;
    void collect(Entry prefix={},int count=0,int next=0) {
        if(count>0) index.push_back(prefix);
        if(count==3) return;
        for(int i=next;i<width;++i) for(int s : {-1,1}) {
            Entry b=prefix;
            b.terms[count]=s*(i+1);
            for(int j=0;j<indexRows;++j) b.key[j]+=s*rows[j][i];
            collect(b,count+1,i+1);
        }
    }
    void evaluate(Half x,Half y={}) {
        array<int,6> terms{x[0],x[1],x[2],y[0],y[1],y[2]};
        bool ok=true;
        for(size_t k=0;k<rows.size();++k) {
            const auto &row=rows[k];
            Val sum=0,bottom=0;
            for(int t:terms) if(t) {
                int j=abs(t)-1;
                Val v=(t>0?1:-1)*row[j];
                sum+=v;
                if(j>=56) bottom+=(t>0?1:-1)*den[k][j-56];
            }
            if(sum) return;
            if(!bottom) ok=false;
        }
        ++hit;
        if(ok) {
            ++legal;
            if(examples.size()<16) examples.push_back(terms);
        }
    }
    void run() {
        collect();
        sort(index.begin(),index.end(),[](const Entry &x,const Entry &y){
            return x.key<y.key || (x.key==y.key && x.terms<y.terms);
        });
        for(const auto &first:index) {
            auto a=first.terms;
            if(a[0]<0) continue;
            if(first.key==Key{}) evaluate(a);
            if(!a[2]) continue;
            Key target{};
            for(int i=0;i<indexRows;++i) target[i]=-first.key[i];
            ++queries;
            auto it=lower_bound(index.begin(),index.end(),target,[](const Entry &v,const Key &k){
                return v.key<k;
            });
            for(;it!=index.end() && it->key==target;++it) {
                if(abs(it->terms[0])<=abs(a[2])) continue;
                ++joined;
                evaluate(a,it->terms);
            }
        }
        cout<<index.size()<<' '<<queries<<' '<<joined<<' '<<hit<<' '<<legal<<'\n';
        for(auto &v:examples) {
            for(int i:v) cout<<i<<' ';
            cout<<'\n';
        }
    }
};
}
int main() {
    int m;
    verify(bool(std::cin>>m) && m>=8 && m<=32);
    Control op;
    op.rows.resize(m);
    for(auto &row:op.rows) for(auto &x:row) {
        verify(bool(std::cin>>x) && -1000000000LL<=x && x<=1000000000LL);
    }
    op.den.resize(m);
    for(auto &row:op.den) for(auto &x:row) {
        verify(bool(std::cin>>x) && -1000000LL<=x && x<=1000000LL);
    }
    op.run();
}
