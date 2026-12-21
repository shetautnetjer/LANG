#include "loss.hpp"
// One thread per validated bin; caller owns allocation and reduction.
extern "C" __global__ void batch(const int* p,const int* n,const bool* h,int* out,unsigned count){
    auto i=blockIdx.x*blockDim.x+threadIdx.x;
    if(i<count) out[i]=loss2(p[i],n[i],h[i]);
}
