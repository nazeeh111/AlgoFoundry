// A proposal descriptor built without constructing a single successor.
// It is a statistic of the incident entries of the current matching.
#pragma once
#include "profile.hpp"
namespace af {
Vector local(const Node& q,const Move& a,Work& w){
    const auto& f=q.f;
    double h=a.size(),g=h-1,n=q.s.edges.size(),m=f.moves.front().size();
    double dg=0,dg2=0,lgd=0,inv=0,st=0,st2=0,tied=0,unused=0;
    double diff=0,sdiff=0,low=0,high=0,ratio=0,one=0,both=0,base=0;
    double min_d=1e18,max_d=0,min_v=1e18,max_v=0;
    int single=0;
    double d1=0,d2=0,d3=0,d4=0,context2=0,run=0,longest=0;
    int prev=-1;
    for(auto [i,j]:a.matching) {
        for(int e:{i,j}) {
            double d=f.degree[e],v=f.strongest[e];
            dg+=d; dg2+=d*d; lgd+=lg(d); inv+=1./d;
            st+=v; st2+=v*v; tied+=v==g; unused+=v==1;
            min_d=min(min_d,d);max_d=max(max_d,d);
            min_v=min(min_v,v);max_v=max(max_v,v);
            d1+=d==1;d2+=d<=2;d3+=d<=4;d4+=d<=8;
        }
        double d=f.degree[i],e=f.degree[j];
        diff+=abs(d-e); sdiff+=abs(f.strongest[i]-f.strongest[j]);
        low+=min(d,e); high+=max(d,e);ratio+=min(d,e)/max(d,e);
        one+=min(d,e)<=2;both+=max(d,e)<=2;base+=min(f.strongest[i],f.strongest[j])==g;
        int context=a.reverse?q.s.edges[i].id:q.s.edges[i].row;
        if(prev!=context) {
            context2+=run*run;single+=run==1;longest=max(longest,run);
            run=0;prev=context;
        }
        run++;
    }
    context2+=run*run;single+=run==1;longest=max(longest,run);
    w.enrich+=a.matching.size();
    double l=2*h;
    Vector v={
        h/m,g/n,lg(h),h/a.raw,double(a.contexts)/h,double(a.pair.a==a.pair.b),
        lg(n),lg(n/h), lg(m-h),double(h==m),1/h,lg(a.raw-h),double(a.raw==h),
        h/f.active,double(f.active)/n,lg(f.moves.size()),lg(f.witnesses),lg(m),
        dg/(l*n),dg2/(l*n*n),lgd/l,inv/l,st/(l*m),st2/(l*m*m),tied/l,unused/l,
        lg(min_d),lg(max_d),lg(min_v),lg(max_v),min_v/m,max_v/m,
        d1/l,d2/l,d3/l,d4/l,diff/(h*n),sdiff/(h*m),low/(h*n),high/(h*n),
        ratio/h,one/h,both/h,base/h,context2/(h*h),single/h,longest/h,lg(longest)
    };
    for(double& x:v) x=round(x*4096)/4096.;
    return v;
}
} // namespace af
