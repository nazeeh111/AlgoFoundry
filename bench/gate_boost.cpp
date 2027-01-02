// Greedy small regression trees on integer residuals. Constant shrinkage.
// Input: row count, feature count, response and 0..127 feature bytes per row.
// A leaf is packed as -(513 + update). Output is a JSON array of trees.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <numeric>
#include <vector>

struct Record {
    std::array<uint8_t,64> x;
    int error;
};
struct Group {
    int64_t n = 0, sum = 0;
    int update() const {
        int64_t v = sum >= 0 ? sum : -sum;
        int64_t a = (v+n)/(2*n);
        return int(std::min<int64_t>(512,a))*(sum<0?-1:1);
    }
    int64_t gain() const {
        const int a=update();
        return a*(2*sum-a*n);
    }
};
using Keys = std::vector<uint32_t>;
using Node = std::array<int,4>;
std::vector<Node> tree;
std::vector<Record> data;
int features;

int fit(const Keys &keys, int depth) {
    Group all;
    for (auto i : keys) { ++all.n; all.sum+=data[i].error; }
    int64_t best = all.gain();
    int feature = -1, cut = -1;
    if (depth && keys.size()>=64) {
        for (int j=0;j<features;++j) {
            std::array<Group,128> g{};
            for(auto i:keys) {
                auto &v=g[data[i].x[j]];
                ++v.n; v.sum+=data[i].error;
            }
            Group lo;
            for(int k=0;k<127;++k) {
                lo.n+=g[k].n; lo.sum+=g[k].sum;
                Group hi{all.n-lo.n, all.sum-lo.sum};
                if (lo.n<32||hi.n<32) continue;
                const int64_t gain=lo.gain()+hi.gain();
                if (gain>best) {best=gain; feature=j; cut=k;}
            }
        }
    }
    if (feature<0) {
        int v=all.update();
        for(auto i:keys) data[i].error-=v;
        return -513-v;
    }
    Keys a,b;
    for(auto i:keys) (data[i].x[feature]<=cut?a:b).push_back(i);
    int node=static_cast<int>(tree.size());
    tree.push_back({});
    int left=fit(a,depth-1), right=fit(b,depth-1);
    tree[node]={feature,cut,left,right};
    return node;
}

int main() {
    unsigned n;
    int rounds;
    if (std::scanf("%u %d %d", &n, &features, &rounds)!=3||std::getchar()!='\n'
        ||n<1||n>500000||features<1||features>64||rounds<1||rounds>64) return 1;
    data.resize(n);
    for(auto &r:data) {
        const int y=std::getchar();
        if(y<0||y>16) return 2;
        r.error=128*y;
        for(int j=0;j<features;++j) {
            int x=std::getchar();
            if(x<0||x>=128) return 3;
            r.x[j]=static_cast<uint8_t>(x);
        }
    }
    if(std::getchar()!=EOF||std::ferror(stdin)) return 4;
    Keys keys(n);
    std::iota(keys.begin(),keys.end(),0);
    std::printf("[");
    for(int t=0;t<rounds;++t) {
        tree.clear();
        int root=fit(keys,3);
        if (root<0) tree.push_back({0,0,root,root});
        std::printf("%s[",t?",":"");
        for(unsigned j=0;j<tree.size();++j) {
            const auto &m=tree[j];
            std::printf("%s[%d,%d,%d,%d]",j?",":"",m[0],m[1],m[2],m[3]);
        }
        std::printf("]");
    }
    std::printf("]\n");
    return 0;
}
