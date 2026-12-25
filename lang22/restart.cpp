// Research replay host. Fixtures supply both authorities on one machine.
// Do not use synthetic pins as a policy for release or authorization.
#include "adi/revision.hpp"
#include <iostream>
using namespace adi::ptah;

int main(int argc, char** argv) try {
    if (argc != 3) return 1;
    const std::string scope = argv[1], digest = argv[2];
    RevisionSession session(scope);
    std::size_t bytes;
    if (!(std::cin >> bytes) || bytes > 128u * 1024 * 1024 || std::cin.get() != '\n') return 1;
    if (digest != "-") {
        std::string saved(bytes, '\0');
        if (!std::cin.read(saved.data(), static_cast<std::streamsize>(bytes))) return 1;
        session.restore(saved, digest);
    } else if (bytes) return 1;
    std::uint64_t epoch;
    if (!(std::cin >> epoch)) return 1;
    {
        std::size_t count;
        if (!(std::cin >> count) || !count || count > 100000) return 1;
        SourceGraph g;
        std::size_t budget = 1000000;
        for (std::size_t i=0; i<count; ++i) {
            std::string id;
            SourceFact f;
            std::size_t n;
            if (!(std::cin >> id >> f.digest >> f.head >> f.observed >> n) || n>count || n>budget) return 1;
            budget -= n;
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
        std::cin >> std::ws;
        if (!std::cin.eof()) return 1;
        auto r = session.refresh(pin,g,read);
        if (!r.deferred.empty()) return 1;
        std::cout << r.evaluated.size() << ' ' << r.coverage << ' '
                  << r.delta.size() << '\n' << r.delta << session.checkpoint();
    }
    return std::cout ? 0 : 1;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 2;
}
