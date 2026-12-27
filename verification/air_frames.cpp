// Independent writer for the exact airtime of a predictor. Reads one array
// per record, writes 32 length-prefixed binary frames per record. Checks
// both integer-weight summaries against direct per-parameter length.
#include "../src/rice.hpp"
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <vector>

using namespace std;

void check(bool flag) {
    if (!flag) throw runtime_error("frame audit");
}
struct Writer {
    vector<unsigned char> bytes;
    unsigned pos=0;
    void send(unsigned x,unsigned size) {
        for (;size>0;--size) {
            if (!pos) bytes.push_back(0);
            bytes.back()|=((x>>(size-1))&1u)<<(7-pos);
            pos=(pos+1)%8;
        }
    }
    void flush() const {
        const auto v=uint32_t(bytes.size());
        for (int s:{24,16,8,0}) cout.put(char(v>>s));
        cout.write(reinterpret_cast<const char*>(bytes.data()),v);
    }
};

int guess(int rule,int x,int y,int z) {
    if (rule==31) return x+y+z-min(x,min(y,z))-max(x,max(y,z));
    int p=(rule==30 ? 8 : rule/3-4);
    int q=(rule==30 ? -4 : rule%3-1);
    int scaled=-q*x+(q-p)*y+(p+4)*z+2;
    return scaled>=0 ? scaled/4 : -((-scaled+3)/4);
}

unsigned fold(int x) {
    unsigned residue=static_cast<uint16_t>(x);
    return residue<32768 ? 2*residue : 131071-2*residue;
}

void write_frame(const vector<int>& arr,unsigned rule) {
    Writer dst;
    bool scaled=all_of(arr.begin(),arr.end(),[](int z){return z==-40000 || z%10==0;});
    dst.send(unsigned(arr.size()),16);
    dst.send(rule,5);
    dst.send(scaled,1);
    vector<int> seq;
    for (int x:arr) {
        dst.send(x!=-40000,1);
        if (x!=-40000) seq.push_back(scaled ? x/10 : x);
    }
    for (unsigned i=0;i<3 && i<seq.size();++i)
        dst.send(static_cast<uint16_t>(seq[i]),16);
    for (unsigned start=3;start<seq.size();start+=64) {
        unsigned size=min<unsigned>(64,seq.size()-start);
        array<unsigned,16> cost{};
        vector<unsigned> u;
        rice::Half::State half=0;
        rice::Word::State word=0;
        for (unsigned i=start;i<start+size;++i) {
            unsigned v=fold(seq[i]-guess(rule,seq[i-3],seq[i-2],seq[i-1]));
            u.push_back(v);
            for (unsigned k=0;k<16;++k) cost[k]+=1+k+(v>>k);
            word=rice::Word::join(word,rice::Word::one(v,size),size);
            half=rice::Half::join(half,rice::Half::one(uint16_t(v),size),size);
        }
        unsigned w=unsigned(min_element(cost.begin(),cost.end())-cost.begin());
        rice::Choice target{w,cost[w]};
        check(rice::Word::finish(word,size)==target && rice::Half::finish(half,size)==target);
        dst.send(w,4);
        for (unsigned v:u) {
            for (unsigned k=0;k<(v>>w);++k) dst.send(0,1);
            dst.send(1,1);
            dst.send(v,w);
        }
    }
    dst.flush();
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    unsigned n;
    while (cin>>n) {
        check(n>=1 && n<=65535);
        vector<int> data(n);
        for (int& x:data) {
            cin>>x;
            check(cin && (x==-40000 || (-32768<=x && x<32768)));
        }
        for (unsigned p=0;p<32;++p) write_frame(data,p);
    }
    check(cin.eof() && bool(cout));
}
