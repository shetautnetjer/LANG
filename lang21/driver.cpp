// Research replay host. Fixtures supply both authorities on one machine.
// Do not use synthetic pins as a policy for release or authorization.
#include "adi/revision.hpp"
#include <chrono>
#include <iostream>
using namespace adi::ptah;

int main(int argc, char** argv) try {
    if (argc != 3) return 1;
    const std::string mode = argv[1], scope = argv[2];
    if (mode != "full" && mode != "incremental") return 1;
    RevisionSession session(scope);
    std::uint64_t epoch;
    for (;;) {
        // EOF is clean only before a new record, not after a partial header.
        std::cin >> std::ws;
        if (std::cin.bad()) return 1;
        if (std::cin.eof()) return 0;
        if (!(std::cin >> epoch)) return 1;
        std::size_t count;
        if (!(std::cin >> count) || count > 100000) return 1;
        SourceGraph g;
        for (std::size_t i=0; i<count; ++i) {
            std::string id;
            SourceFact f;
            std::size_t n;
            if (!(std::cin >> id >> f.digest >> f.head >> f.observed >> n) || n>count) return 1;
            for (std::size_t j=0; j<n; ++j) {
                std::string input;
                if (!(std::cin >> input) || !f.reads.insert(input).second) return 1;
            }
            if (!g.emplace(id,std::move(f)).second) return 1;
        }
        InventoryPolicy pin{{"capture","reference"},{epoch,{}},{{"format",1}}};
        for (const auto& [k,h] : hash_records(revision_records(scope,g),1))
            pin.anchor.members.emplace(k,h);
        auto read = [&] {
            return std::vector<Inventory>{{"capture",pin.anchor,pin.dependencies},
                                          {"reference",pin.anchor,pin.dependencies}};
        };
        using Clock = std::chrono::steady_clock;
        auto start = Clock::now();
        auto r = session.refresh(pin,g,read,mode=="full");
        auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        std::cout << ns << ' ' << r.direct_checks << ' ' << r.evaluated.size() << ' '
                  << r.invalidated.size() << ' ' << r.deferred.size() << ' '
                  << r.coverage << '\n' << r.delta << std::flush;
    }
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
