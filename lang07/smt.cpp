// Emit initiation and single-step induction obligations from LANG's native AST.
#include "../LANG-01/state_model.hpp"
string literal(int n) {
    return n<0 ? "(- "+to_string(-static_cast<long long>(n))+")" : to_string(n);
}
using Terms=vector<string>;
string term(Value v,const Terms& env){
    return v.index<0 ? literal(v.literal) : env.at(v.index);
}
string formula(const Guard& g,const Terms& env){
    string s="(or";
    for(const auto& clause:g){
        s+=" (and true";
        for(auto t:clause)
            s+=string(t.equal?" (= ":" (distinct ")+term(t.a,env)+" "+term(t.b,env)+")";
        s+=")";
    }
    return s+")";
}
int main() try {
    Model m;
    m.parse(cin);
    Terms initial,vars;
    cout<<"(set-logic QF_LIA)\n";
    for(int n:m.init){
        vars.push_back("x"+to_string(vars.size()));
        initial.push_back(literal(n));
        cout<<"(declare-const "<<vars.back()<<" Int)\n";
    }
    cout<<"(assert (or (not "<<formula(m.rule,initial)<<")\n";
    for(const auto& a:m.steps){
        Terms next=vars;
        for(auto [i,v]:a.updates) next.at(i)=term(v,vars);
        cout<<" (and "<<formula(m.rule,vars)<<" "<<formula(a.guard,vars)
            <<" (not "<<formula(m.rule,next)<<"))\n";
    }
    cout<<"))\n";
} catch(const exception& e){cerr<<e.what()<<"\n";return 2;}
