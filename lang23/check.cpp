// Host fixture runner. Arguments and files must be controlled by the test host.
#include "adi/goal.hpp"
#include <exception>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>

static std::string read_file(const char* path) {
    std::ifstream in(path, std::ios::binary | std::ios::ate);
    const auto n = in.tellg();
    if (n <= 0 || n > 16777216) throw std::runtime_error("bad length");
    std::string value(static_cast<std::size_t>(n), '\0');
    in.seekg(0);
    if (!in.read(value.data(), n) || in.peek() != EOF) throw std::runtime_error("bad read");
    return value;
}

int main(int argc, char** argv) try {
    if (argc != 10) return 2;
    const adi::ptah::GoalPins pins{argv[1], argv[2], argv[3]};
    const auto goal = read_file(argv[4]), source = read_file(argv[5]);
    const auto elf = read_file(argv[6]), verdict = read_file(argv[7]);
    auto result = adi::ptah::compare_build(pins, {goal, source, elf, verdict,
        std::string_view(argv[8]) == "1", std::string_view(argv[9]) == "1"});
    for (auto flag : result.flags) std::cout.put(static_cast<char>(flag));
    return result.matched() ? 0 : 1;
} catch (const std::exception&) {
    return 2;
}
