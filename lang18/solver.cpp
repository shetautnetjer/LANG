// The input is the compiler's closed QF_LIA query, never user SMT.
#include <z3++.h>
#include <iostream>
int main(int argc, char **argv) try {
    if (argc != 2) return 2;
    z3::context ctx;
    z3::solver solver(ctx);
    solver.set("timeout", 2500u);
    solver.from_file(argv[1]);
    if (solver.assertions().size()!=2) return 2;
    auto answer = solver.check();
    std::cout << answer << '\n';
    if(answer==z3::sat) std::cout << solver.get_model() << '\n';
    return answer==z3::unknown ? 2 : 0;
} catch(const z3::exception& e) {
    std::cerr << e.msg() << '\n';
    return 2;
}
