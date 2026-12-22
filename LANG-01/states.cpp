// LANG-02: finite-state mode for LANG-01. No solver or Python dependency.
#include <algorithm>
#include <charconv>
#include <fstream>
#include <iostream>
#include <map>
#include <regex>
#include <set>
#include <sstream>
#include <stdexcept>
#include <vector>
using namespace std;
using State = vector<int>;
using Words = vector<string>;
void require(bool ok, string why) { if (!ok) throw runtime_error(why); }
struct Value {
    int index, literal;
    int get(const State& s) const { return index<0 ? literal : s.at(index); }
};
struct Test { Value a,b; bool equal; };
using Guard = vector<vector<Test>>;
bool holds(const Guard& g, const State& s) {
    for (const auto& clause:g) {
        bool yes=true;
        for (auto t:clause) yes &= (t.a.get(s)==t.b.get(s))==t.equal;
        if (yes) return true;
    }
    return false;
}
struct Step {string name; Guard guard; vector<pair<int,Value>> updates;};
struct Model {
    State init;
    map<string,int> vars;
    set<string> names;
    vector<Step> steps;
    Guard rule;
    string invariant;
    const regex id{"[A-Za-z_][A-Za-z0-9_]*"};
    Value val(string x) {
        if (vars.count(x)) return {vars.at(x),0};
        int n=0;
        auto r=from_chars(x.data(),x.data()+x.size(),n);
        require(r.ec==errc{} && r.ptr==x.data()+x.size(),"invalid value "+x);
        return {-1,n};
    }
    Guard parse_guard(const Words& w,size_t end) {
        require(end>2 && end%2==1,"invalid guard");
        Guard g(1);
        if(end==3 && w[2]=="*") return g;
        for(size_t i=2;i<end;i+=2){
            if(i>2){
                if(w[i-1]=="|") g.emplace_back();
                else require(w[i-1]=="&","invalid connective");
            }
            auto p=w[i].find_first_of("=!");
            require(p!=string::npos && w[i].substr(p+1,1)=="=","expected == or !=");
            g.back().push_back({val(w[i].substr(0,p)),val(w[i].substr(p+2)),w[i][p]=='='});
        }
        return g;
    }
    void parse(istream& in) {
        string line;
        while(getline(in,line)){
            istringstream stream(line.substr(0,line.find('#')));
            Words w;
            for(string x;stream>>x;) w.push_back(x);
            if(w.empty()) continue;
            require(w.size()>1 && rule.empty(),"incomplete line or trailing declaration");
            if(w[0]=="state"){
                require(init.empty(),"duplicate state");
                for(size_t i=1;i<w.size();++i){
                    auto p=w[i].find('=');
                    string name=w[i].substr(0,p);
                    require(p!=string::npos && regex_match(name,id) && !vars.count(name),"bad variable");
                    auto v=val(w[i].substr(p+1));
                    require(v.index<0,"literal initial value required");
                    vars.emplace(name,init.size());
                    init.push_back(v.literal);
                }
                continue;
            }
            require(!init.empty() && regex_match(w[1],id) && names.insert(w[1]).second,"bad declaration");
            if(w[0]=="invariant"){
                invariant=w[1]; rule=parse_guard(w,w.size()); continue;
            }
            size_t split=find(w.begin(),w.end(),"->")-w.begin();
            require(w[0]=="step" && split+1<w.size(),"expected step and updates");
            Step a{w[1],parse_guard(w,split),{}};
            set<string> written;
            for(size_t i=split+1;i<w.size();++i){
                auto p=w[i].find('=');
                string name=w[i].substr(0,p);
                require(p!=string::npos && vars.count(name) && written.insert(name).second,"bad update");
                a.updates.push_back({vars.at(name),val(w[i].substr(p+1))});
            }
            steps.push_back(a);
        }
        require(in.eof() && !steps.empty() && !rule.empty(),"missing model or invariant");
    }
};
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
