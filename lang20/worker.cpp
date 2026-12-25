// Thin harness. Include only reviewed, trusted, local function bodies.
#include <algorithm>
#include <bit>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <numeric>
#include <optional>
#include <string>
#ifdef BENCH_SDK
#include "adi/operators.hpp"
using Op = adi::ComputeOp;
struct Precision {};
static long long operation(Op op, long long x, long long y) {
    constexpr auto limit = 1LL << 53;
    auto outside = [](long long v) { return v < -limit || v > limit; };
    // Protect the SDK's binary64 boundary, including rounding onto 2^53.
    long long exact{};
    bool overflow = op == Op::ADD ? __builtin_add_overflow(x, y, &exact)
                  : op == Op::SUB ? __builtin_sub_overflow(x, y, &exact)
                                  : __builtin_mul_overflow(x, y, &exact);
    if (outside(x) || outside(y) || overflow || outside(exact)) throw Precision{};
    auto result = adi::CognitiveOperators::compute(
        {op, {{static_cast<std::int64_t>(x), "u"}, {static_cast<std::int64_t>(y), "u"}}, {}});
    if (!result.ok || !result.value.is_numeric() ||
        result.value.as_double() != static_cast<double>(exact)) throw Precision{};
    return static_cast<long long>(result.value.as_double());
}
[[maybe_unused]] static auto add(long long x, long long y) { return operation(Op::ADD,x,y); }
[[maybe_unused]] static auto sub(long long x, long long y) { return operation(Op::SUB,x,y); }
[[maybe_unused]] static auto mul(long long x, long long y) { return operation(Op::MUL,x,y); }
#endif

#include "request.hpp"
#include "solutions.inc"

int main() {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string line;
    while (std::getline(std::cin, line)) {
        WorkerRequest req{};
        if (std::cin.eof() || !parse_request(line, sizeof(functions) / sizeof(functions[0]), req)) {
            std::cerr << "invalid worker request\n";
            return 1;
        }
        const auto [i, a, b, c, d] = req;
        std::optional<long long> value;
#ifdef BENCH_SDK
        try { value = functions[i](a,b,c,d); } catch (const Precision&) {}
#else
        value = functions[i](a,b,c,d);
#endif
        std::cout << (value ? std::to_string(*value) : "null") << std::endl;
    }
    return std::cin.bad() ? 1 : 0;
}
