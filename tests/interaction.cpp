#include "../kernels/row_controls.hpp"
#include <iostream>
using namespace af;

static int cover(const Ints &p,int i,int j=-1) {
    Ints in(p.size(),1),out(p.size());
    int sum=0;
    for(int v=int(p.size())-1;v>=0;--v) {
        int best=std::min(in[v],out[v]);
        if(p[v]<0||v==i||v==j) sum+=best;
        else {in[p[v]]+=best;out[p[v]]+=in[v];}
    }
    return sum;
}
static MatrixRows direct(const Ints &p,const Ints &w) {
    int n=int(p.size());
    MatrixRows y(n);
    int b=cover(p,-1);
    for(int i=0;i<n;++i) if(p[i]>=0) y.first[i]=b-cover(p,i);
    for(int i=0;i<n;++i) if(p[i]>=0) for(int j=i+1;j<n;++j) if(p[j]>=0) {
        Scalar d=y.first[i]+y.first[j]-b+cover(p,i,j);
        y.mixed[i]+=d*w[j];y.mixed[j]+=d*w[i];
    }
    return y;
}
int main() {
    int checked=0;
    auto test=[&](const Ints &p,const Ints &w) {
        MatrixRows y=RowsProgram::run(p,w);
        require(y==direct(p,w),"minimum cover mismatch");
        require(y==CountsSweep::run(p,w),"analytic mismatch");
        require(y==Columns::run(p,w),"column mismatch");
        ++checked;
    };
    for(int n=1;n<=7;++n) {
        Ints p(n,-1);
        auto enumerate=[&](auto self,int v)->void {
            if(v==n) {
                Ints w(n);
                for(int j=0;j<n;++j) if(p[j]>=0) w[j]=1;
                test(p,w);
                for(int j=0;j<n;++j) if(p[j]>=0) w[j]=(j*13+checked)%31-15;
                test(p,w);
                return;
            }
            for(int j=-1;j<v;++j) {p[v]=j;self(self,v+1);}
        };
        enumerate(enumerate,0);
    }
    std::cout<<checked<<" row problems on all parent-first forests through seven vertices passed\n";
    for(int n:{2,5,12,19,41}) for(int kind=0;kind<3;++kind) {
        Ints p(n,-1),w(n);
        for(int v=1;v<n;++v) {
            p[v]=kind==0?v-1:(kind==1?0:(v-1)/2);
            w[v]=v%3==1?1000000:-1000000;
        }
        test(p,w);
    }
    auto reject=[](Ints p,Ints w) {
        try {RowsProgram::run(p,w);}
        catch(const std::invalid_argument &) {return;}
        throw std::logic_error("accepted malformed rows");
    };
    reject({},{});reject({0},{0});reject({-2},{0});reject({-1},{1});
    reject({-1,0},{0});reject({-1,0},{0,1000001});
    std::cout<<checked<<" total. Signed weights and bad inputs checked.\n";
}
