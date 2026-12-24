#include "loss.hpp"
#include <iostream>
int main() {
    long long p,n,h;
    while(std::cin>>p>>n>>h) {
        if (p<0 || n<0 || p>32767 || n>32767 || p+n>32767 || (h!=0 && h!=1)) return 2;
        std::cout << loss2(int(p),int(n),bool(h)) << '\n';
    }
    return std::cin.eof()?0:2;
}
