#include "loss.hpp"
#include <random>
#include <iostream>
#include <array>
#include <chrono>
int main(){
    std::mt19937 rng(42);
    for(int t=0;t<10000;++t){
        std::array<int,256> p{},n{};
        bool h[256]; for(auto& v:h) v=rng()%2;
        int errors=0, score=0;
        for(int j=0;j<512;++j){
            unsigned x=rng()%256; bool y=rng()%2;
            ++(y?p:n)[x]; errors+=h[x]!=y;
        }
        for(int i=0;i<256;++i) score+=loss2(p[i],n[i],h[i]);
        if(score!=2*errors) return 1;
    }
    std::cout<<"10000 replay comparisons passed\n";
    std::array<int,16384> p,n,h;
    for(unsigned i=0;i<p.size();++i){p[i]=rng()%100;n[i]=rng()%100;h[i]=rng()%2;}
    long long sum=0;
    auto start=std::chrono::steady_clock::now();
    for(int j=0;j<2048;++j)
        for(unsigned i=0;i<p.size();++i) sum+=loss2(p[i],n[i],h[i]);
    auto secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
    std::cout<<"Hot array, M bins/s "<<2048*p.size()/secs/1e6<<" checksum "<<sum<<"\n";
}
