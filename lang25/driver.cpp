// Controlled replay only. The host provides separate anchor and authority snapshots.
#include "adi/revision.hpp"
#include <chrono>
#include <iostream>
#include <fstream>
#include <stdexcept>
using namespace adi::ptah;

static auto members() {
    decltype(InventoryPolicy{}.anchor.members) result;
    std::size_t count;
    if (!(std::cin >> count) || count > 100002) throw std::runtime_error("inventory size");
    while (count--) {
        std::string key, digest;
        if (!(std::cin >> key >> digest) || !result.emplace(key, digest).second)
            throw std::runtime_error("inventory member");
    }
    return result;
}

int main(int argc, char** argv) try {
    if (argc != 3) return 1;
    const std::string mode = argv[1], scope = argv[2];
    if (mode != "cold" && mode != "full" && mode != "delta") return 1;
    ComponentSession session(scope);
    bool initial = true;
    for (;;) {
        std::cin >> std::ws;
        if (std::cin.bad()) return 1;
        if (std::cin.eof()) break;
        std::uint64_t epoch;
        std::size_t count, budget = 1000000;
        if (!(std::cin >> epoch >> count) || count > 100000) return 1;
        SourceGraph g;
        for (std::size_t i = 0; i < count; ++i) {
            std::string id;
            SourceFact f;
            std::size_t n;
            if (!(std::cin >> id >> f.digest >> f.head >> f.observed >> n)
                || n > count || n > budget) return 1;
            budget -= n;
            for (std::size_t j = 0; j < n; ++j) {
                std::string input;
                if (!(std::cin >> input) || !f.reads.insert(input).second) return 1;
            }
            if (!g.emplace(id, std::move(f)).second) return 1;
        }
        InventoryPolicy pin{{"capture","reference"}, {epoch, members()}, {{"format",1}}};
        std::vector<std::vector<Inventory>> views;
        for (int i = 0; i < 2; ++i) {
            views.push_back({{"capture", {epoch, members()}, pin.dependencies},
                             {"reference", {epoch, members()}, pin.dependencies}});
        }
        std::size_t calls = 0;
        auto read = [&] { return std::move(views.at(calls++)); };
        using Clock = std::chrono::steady_clock;
        const auto start = Clock::now();
        const auto r = mode == "delta" && !initial ? session.refresh_delta(pin, g, read)
                                                  : session.refresh(pin, g, read, mode == "cold");
        const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        if (calls != 2 || !r.deferred.empty()) return 1;
        std::cout << ns << ' ' << r.coverage << '\n' << r.delta << std::flush;
        initial = false;
    }
    std::ifstream status("/proc/self/status");
    std::string key;
    std::size_t peak;
    while (status >> key) {
        if (key == "VmHWM:" && status >> peak && !initial) {
            std::cerr << peak << '\n';
            return 0;
        }
        std::getline(status, key);
    }
    return 1;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
