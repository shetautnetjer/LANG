#include "loss.hpp"
#include <random>
int main() {
    std::mt19937 rng(1301729);
    for (int i=0;i<100000;++i) {
        int total = rng()%32768;
        int p = rng()%(total+1), n = total-p;
        if (loss2(p,n,true)!=2*n || loss2(p,n,false)!=2*p) return 1;
    }
}
