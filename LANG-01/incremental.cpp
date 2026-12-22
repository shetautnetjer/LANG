#include "graph.hpp"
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
