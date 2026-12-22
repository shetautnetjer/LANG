#include "state_model.hpp"
struct Node {State state; size_t parent; string via;};
void dump(const State& s){ for(int x:s) cout<<' '<<x; }
int main(int argc,char** argv) try {
    bool graph=argc==3 && string(argv[2])=="--graph";
    require(argc==2 || graph,"states FILE.aya [--graph]");
    ifstream input(argv[1]);
    Model m;
    m.parse(input);
    vector<Node> queue{{m.init,0,""}};
    set<State> seen{m.init};
    for(size_t i=0;i<queue.size();++i){
        State s=queue[i].state;
        bool ok=holds(m.rule,s);
        if(graph){cout<<"state "<<ok; dump(s); cout<<'\n';}
        else if(!ok){
            Words path;
            for(size_t j=i;j;j=queue[j].parent) path.push_back(queue[j].via);
            cout<<"violated "<<m.invariant<<' '<<path.size();
            for(auto it=path.rbegin();it!=path.rend();++it) cout<<' '<<*it;
            cout<<'\n'; return 12;
        }
        for(const auto& a:m.steps){
            State next=s;
            if(holds(a.guard,s)) for(auto [k,v]:a.updates) next[k]=v.get(s);
            if(graph){cout<<a.name;dump(next);cout<<'\n';}
            if(seen.insert(next).second){
                require(seen.size()<=100000,"state limit, inconclusive");
                queue.push_back({next,i,a.name});
            }
        }
    }
    if(!graph) cout<<"No error "<<m.invariant<<' '<<seen.size()<<" states\n";
    return 0;
} catch(const exception& e){cerr<<e.what()<<'\n';return 2;}
