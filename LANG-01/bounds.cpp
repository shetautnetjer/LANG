#include <iostream>
#include "checked.hpp"
#include <type_traits>
static_assert(!std::is_assignable_v<aya::Bin&, aya::Bin>);
static_assert(!aya::Bin::make(-1,0) && !aya::Bin::make(0,-1));
static_assert(!aya::Bin::make(32767,1) && !aya::Bin::make(0,32768));
static_assert(!aya::Bin::make(INT64_MAX,INT64_MAX));
static_assert(!aya::Bin::make(INT64_MIN,0));
int main(){
    for (int total : {0,1,2,255,512,32766,32767})
        for(int p=0;p<=total;++p){
            const int n=total-p;
            const auto bin=aya::Bin::make(p,n);
            if(!bin || bin->loss(true)!=n || bin->loss(false)!=p) return 2;
            if(loss2(p,n,false)!=2*p || loss2(p,n,true)!=2*n) return 1;
        }
    std::cout<<"Boundary sweeps passed with UBSan\n";
}
