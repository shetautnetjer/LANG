#include <iostream>
#include <sstream>
#include <fstream>
#include <vector>
#include <map>
#include <stdexcept>
using namespace std;

// Each operand is an index into the immutable value table.
// h is the only boolean; all other slots hold checked signed integers.
struct Node { string op; int a,b; };
string ref(int i) {
    if(i<3) return vector<string>{"p","n","h"}.at(i);
    return "v"+to_string(i);
}
string expr(Node x,string lang){
    string a=ref(x.a), b=ref(x.b);
    if(x.op=="pick"){
        if(lang=="smt") return "(ite h "+a+" "+b+")";
        if(lang=="lean") return "(if h then "+a+" else "+b+")";
        if(lang=="alien") return "(if (= h 1) "+a+" "+b+")";
        return "(h ? "+a+" : "+b+")";
    }
    string op=x.op=="add"?"+":"-";
    if(lang=="smt" || lang=="alien") return "("+op+" "+a+" "+b+")";
    return "("+a+" "+op+" "+b+")";
}
int main(int argc, char** argv) try {
    const bool split = argc==2 && string(argv[1])=="--obligations";
    const bool mathlib = argc==2 && string(argv[1])=="--mathlib";
    if(argc!=1 && !split && !mathlib) throw runtime_error("usage: aya [--obligations|--mathlib]");
    map<string,int> ids{{"p",0},{"n",1},{"h",2}};
    vector<Node> nodes;
    string line; int result=-1;
    auto integer=[&](string name){
        if(!ids.count(name)||ids.at(name)==2) throw runtime_error("expected integer: "+name);
        return ids.at(name);
    };
    while(getline(cin,line)){
        istringstream row(line.substr(0,line.find('#')));
        string cmd,name,eq,op,a,b,c,extra;
        if(!(row>>cmd)) continue;
        if(result>=0) throw runtime_error("after return");
        if(cmd=="return" && (row>>name) && !(row>>extra)){
            result=integer(name); continue;
        }
        if(cmd!="let" || !(row>>name>>eq>>op) || eq!="=" || ids.count(name)
            || nodes.size()>=64 || (op!="add" && op!="sub" && op!="pick"))
            throw runtime_error("invalid or repeated binding: "+line);
        if(op=="pick" && (!(row>>c)||c!="h")) throw runtime_error("expected boolean h");
        if(!(row>>a>>b) || row>>extra) throw runtime_error("wrong arity");
        nodes.push_back({op,integer(a),integer(b)});
        ids.emplace(name,int(nodes.size())+2);
    }
    if(result<0) throw runtime_error("missing return");
    ofstream cpp("loss.hpp"), smt("check.smt2"), lean("Loss.lean"), alien("loss.aln");
    for(auto f:{&cpp,&smt,&lean,&alien}) f->exceptions(ios::badbit|ios::failbit);
    cpp<<"#pragma once\n#ifdef __CUDACC__\n__host__ __device__\n#endif\n"
          "inline int loss2(int p,int n,bool h){\n";
    const string domain="(set-logic QF_LIA)\n(declare-const p Int)\n(declare-const n Int)\n"
         "(declare-const h Bool)\n(assert (and (>= p 0) (>= n 0) (<= (+ p n) 32767)))\n";
    smt<<domain;
    lean<<(mathlib ? "import Mathlib.Tactic.Ring" : "import Std")<<"\ndef loss2 (p n : Int) (h : Bool) : Int :=\n";
    alien<<"(def loss2 ((p i64) (n i64) (h i64)) -> i64\n";
    // Emit one standalone query per check. Bindings are topologically ordered.
    auto obligation = [&](int root, const string& violation) {
        vector<bool> needed(nodes.size()+3);
        needed.at(root)=true;
        for(int j=root;j>=3;--j) if(needed[j]){
            auto node=nodes.at(j-3);
            needed.at(node.a)=true;
            needed.at(node.b)=true;
        }
        cout<<domain;
        for(int j=3;j<=root;++j) if(needed[j])
            cout<<"(define-fun "<<ref(j)<<" () Int "<<expr(nodes[j-3],"smt")<<")\n";
        cout<<"(assert "<<violation<<")\n(check-sat)\n(reset)\n";
    };
    string bad;
    for(int i=0;i<int(nodes.size());++i){
        auto x=nodes[i];string v=ref(i+3);
        cpp<<"  [[maybe_unused]] const int "<<v<<" = "<<expr(x,"cpp")<<";\n";
        smt<<"(define-fun "<<v<<" () Int "<<expr(x,"smt")<<")\n";
        string bounds=" (< "+v+" (- 2147483648)) (> "+v+" 2147483647)";
        bad+=bounds;
        if(split) obligation(i+3, "(or"+bounds+")");
        lean<<"  let "<<v<<" := "<<expr(x,"lean")<<"\n";
        alien<<"  (let (("<<v<<" "<<expr(x,"alien")<<"))\n";
    }
    string r=ref(result);
    cpp<<"  return "<<r<<";\n}\nstatic_assert(sizeof(int)==4);\n";
    if(split) obligation(result, "(distinct "+r+" (* 2 (ite h n p)))");
    smt<<"(assert (or (distinct "<<r<<" (* 2 (ite h n p)))"<<bad<<"))\n(check-sat)\n";
    lean<<"  "<<r<<"\ntheorem correct (p n : Int) (h : Bool) :\n"
          "    loss2 p n h = 2 * (if h then n else p) := by\n"
          "  cases h <;> simp [loss2] <;> "<<(mathlib ? "ring" : "omega")<<"\n";
    if(mathlib){
        lean<<"theorem bounded (p n : Int) (h : Bool) (a : 0 ≤ p) (b : 0 ≤ n) (c : p+n ≤ 32767) :\n"
              "    0 ≤ loss2 p n h ∧ loss2 p n h ≤ 65534 := by\n"
              "  rw [correct]\n  split <;> omega\n"
              "#print axioms correct\n#print axioms bounded\n";
        // Quantify the actual SSA values. Keep sharing explicit even when
        // a chain of repeated additions would expand exponentially.
        if(!nodes.empty()){
            lean<<"set_option maxHeartbeats 3000000 in\n"
                  "theorem intermediates (p n : Int) (h : Bool) (a : 0 ≤ p) (b : 0 ≤ n) (c : p+n ≤ 32767) :\n";
            for(int i=0;i<int(nodes.size());++i){
                const auto v=ref(i+3);
                lean<<"  ∀ ("<<v<<" : Int), "<<v<<" = "<<expr(nodes[i],"lean")<<" →\n";
            }
            for(int i=0;i<int(nodes.size());++i){
                const auto v=ref(i+3);
                if(i) lean<<" ∧\n";
                lean<<"  (-2147483648 ≤ "<<v<<" ∧ "<<v<<" ≤ 2147483647)";
            }
            lean<<" := by\n  cases h <;> intros <;> omega\n#print axioms intermediates\n";
        }
    }
    alien<<"  "<<r<<string(nodes.size()+1,')')<<"\n";
    for(auto f:{&cpp,&smt,&lean,&alien}) f->close();
} catch(const exception& e){cerr<<e.what()<<'\n';return 1;}
