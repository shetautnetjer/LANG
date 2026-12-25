// Research-only timing probe against one pinned Ptah revision.
// It deliberately compiles against CLI internals, not a stable linking API.
// Use a separate process from the SDK. No contract-mode release operations.
#define main ptah_cli_entry
#include "ptah_language_cli.cpp"
#undef main

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::vector<std::string> sources;
    std::vector<Rows> plans;
    for (int j = 1; j < argc; ++j) {
        sources.push_back(read(argv[j]));
        plans.push_back(compile(sources.back()));
    }
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream request(line);
        int i;
        long long a, b, c, d;
        std::string extra;
        if (!(request >> i >> a >> b >> c >> d) || request >> extra ||
            i < 0 || static_cast<std::size_t>(i) >= plans.size()) {
            std::cerr << "invalid resident request\n";
            return 1;
        }
        std::ostringstream snapshot;
        char letter = 'a';
        for (auto x : {a,b,c,d}) {
            snapshot << "head arg" << letter << " read case 2\n"
                     << "obs arg" << letter << " read case " << letter
                     << " 2 direct settled i64 " << x << "\n";
            ++letter;
        }
        std::ostringstream out;
        int rc = execute(plans.at(i), sources.at(i), parse_snapshot(snapshot.str()),
                         std::nullopt, out);
        if (rc != 0 && rc != 2) {
            std::cerr << "resident execution failed\n";
            return 1;
        }
        std::cout << out.str() << std::flush;
    }
    return std::cin.bad() ? 1 : 0;
}
