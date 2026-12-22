// LANG-04. Use only a digest pinned by a trusted producer.
// Immutable snapshot of a complete BFS. Never import a cached verdict.
#include "graph.hpp"
#include <openssl/sha.h>
#include <filesystem>
#include <unistd.h>
#include <cstring>
#include <array>
namespace fs=std::filesystem;
constexpr unsigned cap=1100000;
static_assert(sizeof(Id)==4 && sizeof(int)==4);
string read_file(const fs::path& p,size_t maxbytes){
    auto n=fs::file_size(p);
    require(n<=maxbytes,"file too large");
    string s(n,'\0');
    ifstream in(p,ios::binary);
    require(bool(in.read(s.data(),n)) && in.peek()==EOF,"incomplete file");
    return s;
}
string digest(const string& data){
    unsigned char buf[32];
    require(SHA256(reinterpret_cast<const unsigned char*>(data.data()),data.size(),buf),"SHA256");
    string s;
    for(auto b:buf){s+="0123456789abcdef"[b>>4];s+="0123456789abcdef"[b&15];}
    return s;
}
void publish(const fs::path& dest,const string& data){
    auto tmp=dest.string()+".part.XXXXXX";
    int fd=mkstemp(tmp.data());
    require(fd>=0,"cannot create temporary snapshot");
    try{
        size_t offset=0;
        while(offset<data.size()){
            auto n=write(fd,data.data()+offset,data.size()-offset);
            require(n>0,"write failed");
            offset+=n;
        }
        require(fsync(fd)==0,"flush failed");
        int rc=close(fd); fd=-1;
        require(rc==0 && link(tmp.c_str(),dest.c_str())==0,"publish failed or destination exists");
        unlink(tmp.c_str());
    }catch(...){if(fd>=0) close(fd); unlink(tmp.c_str()); throw;}
}
Model parse(const string& src){
    Model m; istringstream in(src); m.parse(in); return m;
}
string snapshot(Graph& g,const string& src){
    string data="LANG04-v1";
    auto put=[&](Id n){data.append(reinterpret_cast<const char*>(&n),4);};
    put(0x01020304);put(src.size());data+=src;put(g.states.size());
    for(auto& s:g.states) data.append(reinterpret_cast<const char*>(s.data()),4*s.size());
    for(auto& col:g.cols){
        require(col.targets.size()==g.states.size(),"partial graph");
        data.append(reinterpret_cast<const char*>(col.targets.data()),4*col.targets.size());
    }
    return data;
}
void restore(Graph& g,const string& data,const string& pin){
    require(digest(data)==pin && data.starts_with("LANG04-v1"),"untrusted snapshot");
    size_t pos=9;
    auto get=[&](){
        require(pos+4<=data.size(),"truncated snapshot");
        Id v; memcpy(&v,data.data()+pos,4);pos+=4;return v;
    };
    require(get()==0x01020304,"wrong endian");
    auto len=get();
    require(len<=1048576 && pos+len<=data.size(),"bad source length");
    Model m=parse(data.substr(pos,len));pos+=len;
    size_t n=get(),width=m.init.size();
    require(n && n<=cap && data.size()-pos==4*n*(width+m.steps.size()),"bad dimensions");
    Result scratch; g.prepare(m,scratch);
    for(size_t i=0;i<n;i++){
        State s(width);
        memcpy(s.data(),data.data()+pos,width*4);pos+=width*4;
        g.states.push_back(move(s));
    }
    require(g.states.front()==m.init,"wrong root");
    for(auto& col:g.cols){
        col.targets.resize(n);
        memcpy(col.targets.data(),data.data()+pos,n*4); pos+=n*4;
        for(auto v:col.targets) require(v<n,"bad state ID");
    }
    g.lazy_index=true;
}
int main(int argc,char** argv) try {
    require(argc>=3,"persistent save|fresh|resume|audit MODEL [SNAPSHOT [PIN]]");
    string mode=argv[1];
    bool save=mode=="save",audit=mode=="audit",load=audit||mode=="resume";
    require((save && argc==4)||(load && argc==5)||(mode=="fresh" && argc==3),"bad arguments");
    Graph g(cap);
    auto src=read_file(argv[2],1048576);
    string pin;
    if(load) restore(g,read_file(argv[3],512ULL<<20),argv[4]);
    auto m=parse(src);
    Result r=g.run(m,!save && !audit);
    if(save){
        string data=snapshot(g,src);
        require(data.size()<=512ULL<<20,"snapshot too large");
        pin=digest(data);
        publish(argv[3],data);
    }
    if(audit){
        Graph fresh(cap);
        auto expected=fresh.run(m);
        compare(g,r,fresh,expected);
    }
    cout<<"{\"pin\":\""<<pin<<"\",\"checked\":"<<r.safe.size()
        <<",\"evaluated\":"<<r.evaluated<<",\"failed\":"<<r.failed<<",\"trace\":";
    words(r.path); cout<<"}\n";
    return r.failed?12:0;
} catch(const exception& e){cerr<<e.what()<<'\n';return 2;}
