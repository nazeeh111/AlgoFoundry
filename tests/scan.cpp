// Independent scalar census for five-bin integer recurrences.
// Read unlabelled signed inputs. Output one byte per prediction.
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
using Signal=std::array<int64_t,5>;
using Weight=std::array<int,7>;


int first(Signal data,const Weight &w,int forward) {
    if(!forward) {
        for(int t=0;t<2;++t) {
            int64_t tmp=data[t];
            data[t]=data[4-t];
            data[4-t]=tmp;
        }
    }
    for(int order=0;order<5;++order) {
        int64_t a=0;
        for(int j=0;j<5-order;++j) {
            int64_t b=data[j];
            int64_t basis[7]={a,b,llabs(a),llabs(b),llabs(b+a),llabs(a-b),int64_t(a==b)};
            a=0;
            for(int t=0;t<7;++t) a+=w[t]*basis[t];
            data[j]=a;
        }
        if(a) return order;
    }
    return 5;
}


int main() {
    Weight codes[2187];
    int next=0;
    for(int support=0;support<=7;++support) {
        for(int i=0;i<2187;++i) {
            Weight w;
            int k=i,n=0;
            for(int j=6;j>=0;--j) {
                w[j]=k%3-1;
                k/=3;
                n+=w[j]!=0;
            }
            if(n==support) codes[next++]=w;
        }
    }
    if(next!=2187) return 1;
    int rows;
    if(scanf("%d",&rows)!=1 || rows!=1250) return 2;
    for(int r=0;r<rows;++r) {
        Signal v;
        for(auto &q:v) {
            int x;
            if(scanf("%d",&x)!=1 || x < -4 || x>4) return 3;
            q=x;
        }
        for(const auto &w:codes) {
            if(putchar(first(v,w,false))==EOF || putchar(first(v,w,true))==EOF) return 4;
        }
    }
}
