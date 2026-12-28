// Line interface. Each whitespace-delimited input consists solely of a
// region name, radius, slot budget, dimension and that many positive weights.
#include "../src/mixed_tiles.hpp"
#include <ctime>
#include <iostream>
#include <string>
#include <vector>

int main(int argc,char** argv) {
    std::ios::sync_with_stdio(false);
    try {
        radix::Options policy;
        bool clock=false;
        for(int i=1;i<argc;++i) {
            const std::string flag(argv[i]);
            if(flag=="--dyadic")policy.dyadic=true;
            else if(flag=="--ascending")policy.ascending=true;
            else if(flag=="--separate")policy.independent=true;
            else if(flag=="--untrimmed")policy.trim=false;
            else if(flag=="--time")clock=true;
            else throw std::invalid_argument("unknown argument");
        }
        std::string name;
        unsigned solves=0;
        std::clock_t total=0;
        while(std::cin>>name){
            int n,d;
            std::int64_t cap;
            std::cin>>n>>cap>>d;
            radix::insist(std::cin && cap>0 && d>0 && d<=radix::max_axes,"invalid task header");
            std::vector<int> w(d);
            for(int& cost:w)std::cin>>cost;
            radix::insist(bool(std::cin),"missing weights");
            const auto start=std::clock();
            auto result=radix::Search(radix::family(name),n,w,radix::Size(cap),policy).solve();
            total+=std::clock()-start;
            ++solves;
            std::cout<<result.volume<<" "<<result.entries<<" "<<result.slots;
            for(int i=0;i<d;++i)std::cout<<" "<<result.shape[i];
            std::cout<<" "<<result.prefixes<<" "<<result.sections<<" "<<result.candidates
                     <<" "<<result.lower_cuts<<" "<<result.plateaus<<" "<<result.leaves<<"\n";
        }
        radix::insist(solves && std::cin.eof(),"empty or incomplete input");
        if(clock)std::cerr<<solves<<" "<<total<<" "<<CLOCKS_PER_SEC<<std::endl;
    } catch(const std::exception& e) {
        std::cerr<<e.what()<<"\n";
        return 2;
    }
}
