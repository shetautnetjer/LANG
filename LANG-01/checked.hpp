#pragma once
#include "loss.hpp"
#include <optional>
#include <cstdint>

// CPU boundary for one immutable bin. No allocation or theorem prover.
namespace aya {
class Bin final {
    const int p_, n_;
    constexpr Bin(int p, int n) noexcept : p_(p), n_(n) {}
public:
    [[nodiscard]] static constexpr std::optional<Bin> make(std::int64_t p, std::int64_t n) noexcept {
        // Test before addition so malformed inputs cannot overflow the guard.
        if (p < 0 || n < 0 || p > 32767 || n > 32767 - p) return std::nullopt;
        return Bin(static_cast<int>(p), static_cast<int>(n));
    }
    [[nodiscard]] int loss(bool prediction) const noexcept {
        return loss2(p_, n_, prediction) / 2;
    }
};
}
