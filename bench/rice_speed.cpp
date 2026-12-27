// Work per 64-symbol block. Time full ingestion separately from a
// receiver joining two fixed, independent 32-symbol fragments.
#include "../src/rice_rank.hpp"
#include "../src/rice_chunk.hpp"
#include "../src/rice_refresh.hpp"
#include "../src/rice_tile.hpp"
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <ctime>
#include <functional>
#include <iostream>
#include <memory>
#include <random>
#include <stdexcept>
#include <vector>
using namespace std;
using namespace rice;
using Block=array<uint16_t,64>;
constexpr unsigned N=64;
using Timer=chrono::steady_clock;

void verify(bool ok) {
    if (!ok) throw runtime_error("invalid benchmark");
}

// Reference, one vector of 16 unsigned 32-bit quotient counters.
struct Full {
    using State=array<uint32_t,16>;
    static State fold(const Block& r,unsigned begin,unsigned end) {
        State q{};
        for (unsigned i=begin;i<end;++i)
            for (unsigned j=0;j<16;++j) q[j]+=r[i]>>j;
        return q;
    }
    static State join(State p,const State& q) {
        for (unsigned i=0;i<16;++i) p[i]+=q[i];
        return p;
    }
    static Choice finish(const State& q) {
        Choice best{0,q[0]+N};
        for (unsigned j=1;j<16;++j) {
            unsigned bits=q[j]+(1+j)*N;
            if (bits<best.bits) best={j,bits};
        }
        return best;
    }
};

// Keep all 16 marginal sums with saturation at 65. Unclipped live
// entries telescope to the quotient sum at the selected parameter.
struct Marginal {
    using State=array<uint8_t,16>;
    static State fold(const Block& r,unsigned begin,unsigned end) {
        State a{};
        for (unsigned i=begin;i<end;++i) {
            for (unsigned j=0;j<16;++j)
                a[j]=min(65u,a[j]+(((unsigned(r[i])>>j)+1)>>1));
        }
        return a;
    }
    static State join(State p,const State& q) {
        for (unsigned i=0;i<16;++i) p[i]=min(65,p[i]+q[i]);
        return p;
    }
    static Choice finish(const State& q) {
        unsigned k=0;
        while (q[k]>64) ++k;
        unsigned bits=N*(k+1);
        for (unsigned j=k;j<16;++j) bits+=q[j];
        return {k,bits};
    }
};

template<class M>
struct Packed {
    using State=typename M::State;
    static State fold(const Block& r,unsigned begin,unsigned end) {
        State p=0;
        for (unsigned i=begin;i<end;++i) p=M::join(p,M::one(r[i],N),N);
        return p;
    }
    static State join(State x,State y) { return M::join(x,y,N); }
    static Choice finish(State p) { return M::finish(p,N); }
};

template<unsigned Bits,bool Mixed=false>
struct Tiled {
    using State=uint32_t;
    inline static unique_ptr<Tile<Bits,Mixed>> table;
    static State fold(const Block& r,unsigned begin,unsigned end) {
        State p=0;
        for (unsigned i=begin;i<end;++i) p=table->join(p,table->one(r[i]));
        return p;
    }
    static State join(State x,State y) { return table->join(x,y); }
    static Choice finish(State p) { return table->finish(p); }
};

struct Id {
    using State=uint32_t;
    inline static unique_ptr<Ranked<N>> tab;
    static State fold(const Block& r,unsigned begin,unsigned end) {
        State p=0;
        for (unsigned i=begin;i<end;++i) p=tab->join(i-begin,p,1,tab->one(r[i]));
        return p;
    }
    static State join(State x,State y) { return tab->join(32,x,32,y); }
    static Choice finish(State p) { return tab->finish(p); }
};

// Buffered baseline. The smallest possible optimum k is bounded by
// sum <= n*(3*2^k - 1). Two steps later it cannot pay to increment.
Choice bracket(const Block& row) {
    unsigned total=0;
    for (auto x:row) total+=x;
    unsigned k=0;
    while (total>N*((3u<<k)-1)) ++k;
    unsigned a=0,b=0,c=0;
    for (auto x:row) {
        unsigned v=x>>k;
        a+=v; b+=v>>1; c+=v>>2;
    }
    Choice answer{k,N*(k+1)+a};
    if (k<15 && N*(k+2)+b<answer.bits) answer={k+1,N*(k+2)+b};
    if (k<14 && N*(k+3)+c<answer.bits) answer={k+2,N*(k+3)+c};
    return answer;
}
Choice bisect_block(const Block& row) {
    unsigned j=0,k=15;
    while (j<k) {
        unsigned m=(j+k)/2;
        unsigned r=0;
        for (auto v:row) r+=(v+(1u<<m))>>(m+1);
        if (r>N) j=m+1;
        else k=m;
    }
    unsigned bits=N*(j+1);
    for (auto x:row) bits+=x>>j;
    return {j,bits};
}

uint64_t token(Choice c) { return (uint64_t(c.shift)<<32)+c.bits; }
volatile uint64_t observed=0;
struct Task {
    string label;
    function<uint64_t()> run;
};
template<class Op>
void add(vector<Task>& tasks,const vector<Block>& data,const vector<Choice>& truth,string tag) {
    using S=typename Op::State;
    auto halves=make_shared<vector<pair<S,S>>>();
    for (size_t i=0;i<data.size();++i) {
        S p=Op::fold(data[i],0,N/2),q=Op::fold(data[i],N/2,N);
        S u=Op::fold(data[i],0,N);
        verify(Op::join(q,p)==u && Op::join(p,q)==u && Op::finish(u)==truth[i]);
        halves->emplace_back(p,q);
    }
    tasks.push_back({"read-"+tag,[&data]() {
        uint64_t sum=0;
        for (const auto& row:data) sum+=token(Op::finish(Op::fold(row,0,N)));
        return sum;
    }});
    tasks.push_back({"join-"+tag,[halves]() {
        uint64_t sum=0;
        for (const auto& pair:*halves) sum+=token(Op::finish(Op::join(pair.first,pair.second)));
        return sum;
    }});
}

// Second implementation of the three-candidate control. Use the
// same starting shift and sum as the packed-margins version.
Choice shifted(const Block& row) {
    unsigned total=0;
    for (auto x:row) total+=x;
    unsigned k=Chunk::base(total);
    unsigned a=0,b=0,c=0;
    for (auto x:row) {
        unsigned v=x>>k;
        a+=v; b+=v>>1; c+=v>>2;
    }
    Choice best{k,N*(k+1)+a};
    if (N*(k+2)+b<best.bits) best={k+1,N*(k+2)+b};
    if (N*(k+3)+c<best.bits) best={k+2,N*(k+3)+c};
    return best;
}

template<unsigned Step>
uint64_t group(const Block& row) {
    static_assert(N%Step==0);
    auto state=Chunk::fold(row.data(),Step);
    for (unsigned i=Step;i<N;i+=Step)
        state=Word::join(state,Chunk::fold(row.data()+i,Step),N);
    return state;
}

template<unsigned Step>
void register_group(vector<Task>& tasks,const vector<Block>& rows) {
    for (const auto& row:rows) {
        verify(group<Step>(row)==Packed<Word>::fold(row,0,N));
    }
    tasks.push_back({"read-chunk"+to_string(Step),[&rows]{
        uint64_t sum=0;
        for (const auto& row:rows) sum+=token(Word::finish(group<Step>(row),N));
        return sum;
    }});
}

Choice refresh(const Refresh& coder,const Block& row) {
    auto v=coder.begin();
    for (unsigned i=0;i<35;++i) v=coder.early(v,row[i]);
    v=coder.boundary(v,row[35]);
    for (unsigned i=36;i<63;++i) v=coder.late(v,row[i]);
    return coder.finish(v,row[63]);
}

int main(int argc,char** argv) {
    const bool mixed=(argc==2 && string(argv[1])=="mixed");
    const bool tiles=mixed || (argc==2 && string(argv[1])=="tiles");
    const bool phase=tiles || (argc==2 && string(argv[1])=="phase");
    const bool extended=phase || (argc==2 && string(argv[1])=="chunks");
    verify(argc==1 || extended);
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    cout.precision(12);
    const auto cpu=clock();
    const auto begin=Timer::now();
    Id::tab=make_unique<Ranked<N>>();
    auto tableClock=chrono::duration<double>(Timer::now()-begin).count();
    unsigned width=0;
    for (unsigned t=0;t<N;++t) width=max(width,Id::tab->width(t));
    verify(width==3988872);
    cout<<"table "<<sizeof(Ranked<N>)<<" "<<double(clock()-cpu)/CLOCKS_PER_SEC<<" "<<tableClock<<endl;
    if (tiles) {
        Tiled<23>::table=make_unique<Tile<23>>();
        Tiled<24>::table=make_unique<Tile<24>>();
    }
    if (mixed) {
        Tiled<23,true>::table=make_unique<Tile<23,true>>();
        Tiled<24,true>::table=make_unique<Tile<24,true>>();
    }
    mt19937 rng(75912);
    string suite;
    unsigned size;
    while (cin>>suite>>size) {
        verify(size>0 && size<10000);
        vector<Block> data(size);
        vector<Choice> truth;
        uint64_t expected=0;
        for (auto& row:data) {
            for (auto& x:row) cin>>x;
            Choice known{};
            cin>>known.shift>>known.bits;
            verify(cin && bracket(row)==known && bisect_block(row)==known);
            truth.push_back(known);
            expected+=token(known);
        }
        vector<Task> tasks;
        add<Full>(tasks,data,truth,"all");
        add<Marginal>(tasks,data,truth,"clip");
        add<Packed<Word>>(tasks,data,truth,"word");
        add<Packed<Half>>(tasks,data,truth,"half");
        add<Id>(tasks,data,truth,"id");
        tasks.push_back({"read-three",[&]{
            uint64_t sum=0;
            for (const auto& row:data) sum+=token(bracket(row));
            return sum;
        }});
        tasks.push_back({"read-bisect",[&]{
            uint64_t sum=0;
            for (const auto& row:data) sum+=token(bisect_block(row));
            return sum;
        }});
        if (extended) {
            for (unsigned i=0;i<data.size();++i) verify(shifted(data[i])==truth[i]);
            tasks.push_back({"read-shift",[&]{
                uint64_t sum=0;
                for (const auto& row:data) sum+=token(shifted(row));
                return sum;
            }});
            register_group<4>(tasks,data);
            register_group<8>(tasks,data);
            register_group<16>(tasks,data);
            register_group<32>(tasks,data);
            register_group<64>(tasks,data);
        }
        if (phase) {
            Refresh coder(36);
            for (unsigned i=0;i<data.size();++i) verify(refresh(coder,data[i])==truth[i]);
            tasks.push_back({"read-refresh",[&data,coder]{
                uint64_t sum=0;
                for (const auto& row:data) sum+=token(refresh(coder,row));
                return sum;
            }});
        }
        if (tiles) {
            add<Tiled<23>>(tasks,data,truth,"tile23");
            add<Tiled<24>>(tasks,data,truth,"tile24");
        }
        if (mixed) {
            add<Tiled<23,true>>(tasks,data,truth,"mixed23");
            add<Tiled<24,true>>(tasks,data,truth,"mixed24");
        }
        for (auto& t:tasks) verify(t.run()==expected);
        for (int trial=0;trial<9;++trial) {
            shuffle(tasks.begin(),tasks.end(),rng);
            for (auto& task:tasks) {
                clock_t t=clock();
                auto w=Timer::now();
                clock_t dt;
                unsigned count=0;
                do {
                    atomic_signal_fence(memory_order_seq_cst);
                    uint64_t score=task.run();
                    observed=score;
                    verify(score==expected);
                    ++count;
                    dt=clock()-t;
                } while (dt<CLOCKS_PER_SEC/80);
                double wall=chrono::duration<double>(Timer::now()-w).count();
                cout<<suite<<" "<<trial<<" "<<task.label<<" "<<count<<" "<<size<<" "
                    <<expected<<" "<<double(dt)/CLOCKS_PER_SEC<<" "<<wall<<"\n";
            }
            cout.flush();
        }
    }
    verify(cin.eof());
}
