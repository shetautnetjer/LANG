#pragma once
#include <charconv>
#include <cstddef>
#include <locale>
#include <sstream>
#include <string>
#include <string_view>

struct WorkerRequest {
    int i;
    long long a, b, c, d;
};

template<class Int>
inline bool decimal_token(std::string_view s, Int& value) {
    if (s == "0") { value = 0; return true; }
    if (s.empty() || s.size() > 20) return false;
    auto digits = s;
    if (digits.front() == '-') digits.remove_prefix(1);
    if (digits.empty() || digits.front() < '1' || digits.front() > '9' ||
        digits.find_first_not_of("0123456789") != std::string_view::npos) return false;
    auto result = std::from_chars(s.data(), s.data()+s.size(), value);
    return result.ec == std::errc{} && result.ptr == s.data()+s.size();
}

inline bool parse_request(const std::string& line, std::size_t count, WorkerRequest& req) {
    if (line.find_first_not_of("0123456789- \t") != std::string::npos) return false;
    std::istringstream input(line);
    input.imbue(std::locale::classic());
    std::string i, a, b, c, d, extra;
    return bool(input >> i >> a >> b >> c >> d) && !(input >> extra) &&
           decimal_token(i, req.i) && decimal_token(a, req.a) &&
           decimal_token(b, req.b) && decimal_token(c, req.c) && decimal_token(d, req.d) &&
           req.i >= 0 && static_cast<std::size_t>(req.i) < count;
}
