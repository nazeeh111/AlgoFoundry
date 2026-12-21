// Every primitive one- or two-feature integer score in the same order
// language. Inputs are derivative experiments packed by round_sparse.py.
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <vector>

using I=std::int64_t;
struct Rule {int i,j,a,b;};
struct Edge {int child; std::vector<int> x;};
struct Cost {int violations; I excess;};

int main() {
    std::ios::sync_with_stdio(false);
    int d=0, stages=0;
    if(!(std::cin>>d>>stages) || d!=30 || stages!=3) return 1;
    std::vector<Rule> rules;
    for(int i=0;i<d;i++) for(int a:{-1,1}) rules.push_back({i,i,a,0});
    for(int i=0;i<d;i++) for(int j=i+1;j<d;j++)
        for(int a=-3;a<=3;a++) for(int b=-3;b<=3;b++)
            if(a && b && std::gcd(a,b)==1) rules.push_back({i,j,a,b});
    std::vector<Cost> score(rules.size(),{0,0});
    I decisions=0,comparisons=0;
    for(int s=0;s<stages;s++) {
        int n;
        if(!(std::cin>>n) || n<1 || n>1024) return 2;
        for(int g=0;g<n;g++) {
            int root,count,t;
            if(!(std::cin>>root>>count>>t) || count<0 || count>100000 ||
                t<1 || t>100000 || root< -t || root>=count) return 3;
            std::vector<Cost> leaf(t);
            for(auto& u:leaf) {
                if(!(std::cin>>u.violations>>u.excess) || u.violations<0 ||
                    u.violations>1 || u.excess<0 || u.excess>32000000) return 4;
            }
            std::vector<std::vector<Edge>> tree(count);
            for(int j=0;j<count;j++) {
                int m;
                if(!(std::cin>>m) || m<2 || m>16) return 5;
                for(int i=0;i<m;i++) {
                    int to;
                    if(!(std::cin>>to) || to>=j || to< -t) return 6;
                    std::vector<int> x(d);
                    for(auto& a:x) if(!(std::cin>>a) || a< -200000000 || a>200000000) return 7;
                    tree[j].push_back({to,std::move(x)});
                }
            }
            for(std::size_t f=0;f<rules.size();f++) {
                const auto rule=rules[f];
                int ptr=root;
                while(ptr>=0) {
                    const auto& node=tree[ptr];
                    I high=-(I(1)<<60);
                    for(const auto& edge:node) {
                        const I z=I(rule.a)*edge.x[rule.i]+I(rule.b)*edge.x[rule.j];
                        if(z>high) {high=z;ptr=edge.child;}
                    }
                    decisions++;
                    comparisons+=I(node.size());
                }
                const auto end=leaf[-ptr-1];
                score[f].violations+=end.violations;
                score[f].excess+=end.excess;
            }
        }
        std::cout<<decisions<<' '<<comparisons<<'\n';
        for(const auto& c:score) std::cout<<c.violations<<' '<<c.excess<<'\n';
    }
}
