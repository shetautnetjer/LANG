#pragma once
#include <cstddef>
#include <sstream>
#include <string>

struct WorkerRequest {
    int i;
    long long a, b, c, d;
};

inline bool parse_request(const std::string& line, std::size_t count, WorkerRequest& req) {
    std::istringstream input(line);
    std::string extra;
    return bool(input >> req.i >> req.a >> req.b >> req.c >> req.d) &&
           !(input >> extra) && req.i >= 0 && static_cast<std::size_t>(req.i) < count;
}
