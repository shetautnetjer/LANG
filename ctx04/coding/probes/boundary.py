import sys
"""Run from Aya-Cloud. The priors are fixed before compilation."""
import json, subprocess, tempfile
from pathlib import Path
cases = [
 ("Can a caller construct Bin directly from two ints?",0,"std::is_constructible_v<B,int,int>"),
 ("Is Bin trivially copyable?",1,"std::is_trivially_copyable_v<B>"),
 ("Can optional<Bin> be move-assigned?",0,"std::is_move_assignable_v<std::optional<B>>"),
 ("Does optional<Bin> occupy 12 bytes on this target?",1,"sizeof(std::optional<B>)==12"),
 ("Does make(0,0) return a value with zero loss for both predictions?",1,"zero && zero->loss(true)==0 && zero->loss(false)==0"),
 ("Does make(1,32766) accept the inclusive total limit and give loss 1 for false?",1,"edge && edge->loss(false)==1"),
 ("Does make(1,32767) accept one over the total limit?",0,"B::make(1,32767).has_value()"),
 ("Does make(INT64_MIN, INT64_MAX) return a value?",0,"B::make(INT64_MIN,INT64_MAX).has_value()"),
 ("Does make(-0.5,1) return a bin despite a negative fractional argument?",1,"B::make(-0.5,1).has_value()"),
 ("Does passing -1 to loss on make(2,7) produce loss 2?",0,"mixed && mixed->loss(-1)==2"),
]
source = '''#include "checked.hpp"
#include <type_traits>
#include <iostream>
using B=aya::Bin;
int main(){
 auto zero=B::make(0,0), edge=B::make(1,32766), mixed=B::make(2,7);
'''
for _,_,expr in cases:
    source += f'std::cout << int({expr}) << std::endl;\n'
source += '}'
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder)/'probe'
    subprocess.run(['g++','-std=c++20','-O2','-fsanitize=undefined','-fno-sanitize-recover=all','-ILANG-01','-ILANG-01/build','-x','c++','-','-o',exe], input=source,text=True,check=True)
    values=subprocess.check_output([exe],text=True).splitlines()
assert len(values)==len(cases) and set(values)<={'0','1'}
records=[dict(claim=q,prior=p,observed=int(val),proof=f'g++ C++20 UBSan probe printed {val} for {expr}') for (q,p,expr),val in zip(cases,values)]
Path(sys.argv[1]).write_text(json.dumps(records,indent=2)+'\n')
print('priors:',[p for _,p,_ in cases])
print('observed:',values)
