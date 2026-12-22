// LANG-03. Cached action columns are indexed by exact input state.
// Always rebuild the reachable set, invariant results and BFS parents.
#include "state_model.hpp"
#include <chrono>
#include <deque>
#include <unordered_map>
#include <limits>
using Clock=chrono::steady_clock;
using Id=unsigned;
constexpr Id missing=numeric_limits<Id>::max();
struct Hash {
    size_t operator()(const State& s) const {
        size_t h=0;
        for(int v:s) h=(h ^ unsigned(v))*1099511628211ULL;
        return h;
    }
};
struct Column {
    Words key;
    vector<Id> targets;
};
struct Result {
    vector<Id> order;
    vector<unsigned char> safe;
    Words path;
    bool failed=false;
    size_t evaluated=0;
    Words invalid;
    bool reset=false;
    double ms=0;
};
struct Graph {
    map<string,int> layout;
    unordered_map<State,Id,Hash> index;
    deque<State> states;
    vector<Column> cols;

    Id intern(const State& s){
        auto [it,added]=index.emplace(s,states.size());
        if(added) states.push_back(s);
        return it->second;
    }
    void prepare(const Model& m,Result& r){
        // Bound retained history between revisions. Never drop states mid-search.
        if(layout!=m.vars || states.size()>150000){
            *this=Graph{};
            layout=m.vars;
            r.reset=true;
        }
        map<string,Column> old;
        for(auto& c:cols){
            auto name=c.key[1];
            old.emplace(name,move(c));
        }
        cols.clear();
        for(size_t j=0;j<m.steps.size();++j){
            const string& name=m.steps[j].name;
            auto it=old.find(name);
            if(it!=old.end() && it->second.key==m.keys[j])
                cols.push_back(move(it->second));
            else {
                r.invalid.push_back(name);
                cols.push_back({m.keys[j],{}});
            }
            old.erase(name);
        }
        for(const auto& [name,c]:old) r.invalid.push_back("-"+name);
    }
    Result run(const Model& m,bool early=false){
        Result r;
        prepare(m,r);
        Id root=intern(m.init);
        vector<Id> parent(states.size(),missing), via(states.size());
        parent[root]=root;
        r.order.push_back(root);
        for(size_t i=0;i<r.order.size();++i){
            Id u=r.order[i];
            const auto& s=states[u]; // deque references survive growth
            bool ok=holds(m.rule,s);
            r.safe.push_back(ok);
            if(!ok && !r.failed){
                r.failed=true;
                for(Id v=u;v!=root;v=parent[v]) r.path.push_back(m.steps[via[v]].name);
                reverse(r.path.begin(),r.path.end());
                if(early) break;
            }
            for(size_t j=0;j<cols.size();++j){
                auto& next=cols[j].targets;
                if(u>=next.size()) next.resize(u+1,missing);
                if(next[u]==missing){
                    ++r.evaluated;
                    const auto& a=m.steps[j];
                    Id v=u;
                    if(holds(a.guard,s)){
                        State dest=s;
                        for(auto [k,value]:a.updates) dest[k]=value.get(s);
                        if(dest!=s) v=intern(dest);
                    }
                    next[u]=v;
                }
                Id v=next[u];
                if(v>=parent.size()){
                    parent.resize(v+1,missing);
                    via.resize(v+1);
                }
                if(parent[v]==missing){
                    parent[v]=u;
                    via[v]=j;
                    r.order.push_back(v);
                    require(r.order.size()<=100000,"state limit, inconclusive");
                }
            }
        }
        return r;
    }
};
void compare(const Graph& a,const Result& x,const Graph& b,const Result& y){
    require(x.failed==y.failed && x.path==y.path && x.safe==y.safe &&
            x.order.size()==y.order.size() && a.cols.size()==b.cols.size(),"verdict or reachability mismatch");
    for(size_t i=0;i<x.order.size();++i){
        Id u=x.order[i],v=y.order[i];
        require(a.states[u]==b.states[v],"state mismatch");
        for(size_t j=0;j<a.cols.size();++j)
            require(a.states[a.cols[j].targets[u]]==b.states[b.cols[j].targets[v]],"edge mismatch");
    }
}
Result timed(Graph& g,const string& source,bool early=false){
    auto start=Clock::now();
    istringstream stream(source);
    Model m;
    m.parse(stream);
    Result r=g.run(m,early);
    r.ms=chrono::duration<double,milli>(Clock::now()-start).count();
    return r;
}
void words(const Words& xs){
    cout<<"[";
    for(size_t i=0;i<xs.size();++i) cout<<(i?",\"":"\"")<<xs[i]<<"\"";
    cout<<"]";
}
int main(int argc,char** argv) try {
    bool audit=argc>1 && string(argv[1])=="--audit";
    int first=audit?2:1;
    require(argc>first,"incremental [--audit] FILE.aya ...");
    Graph cache;
    bool failed=false;
    for(int i=first;i<argc;++i){
        ifstream input(argv[i]);
        require(bool(input),"cannot read file");
        string source((istreambuf_iterator<char>(input)),{});
        Graph fresh;
        Result x,y,stop;
        bool fullFirst=audit && (i-first)%2==0;
        if(fullFirst) y=timed(fresh,source);
        x=timed(cache,source);
        failed |= x.failed;
        if(audit){
            if(!fullFirst) y=timed(fresh,source);
            compare(cache,x,fresh,y);
            Graph early;
            stop=timed(early,source,true);
            require(stop.failed==x.failed && stop.path==x.path,"early exit mismatch");
        }
        cout<<"{\"states\":"<<x.order.size()<<",\"edges\":"<<x.order.size()*cache.cols.size()
            <<",\"evaluated\":"<<x.evaluated<<",\"reset\":"<<x.reset
            <<",\"invalidated\":";
        words(x.invalid);
        cout<<",\"failed\":"<<x.failed<<",\"trace\":";
        words(x.path);
        cout<<",\"incremental_ms\":"<<x.ms;
        if(audit) cout<<",\"full_ms\":"<<y.ms<<",\"early_ms\":"<<stop.ms;
        cout<<"}\n";
    }
    return (failed && !audit) ? 12 : 0;
} catch(const exception& e){cerr<<e.what()<<'\n';return 2;}
