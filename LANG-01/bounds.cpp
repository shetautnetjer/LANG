#include <iostream>
#include "loss.hpp"
int main(){
    for (int total : {0,1,2,255,512,32766,32767})
        for(int p=0;p<=total;++p){
            const int n=total-p;
            if(loss2(p,n,false)!=2*p || loss2(p,n,true)!=2*n) return 1;
        }
    std::cout<<"Boundary sweeps passed with UBSan\n";
}
