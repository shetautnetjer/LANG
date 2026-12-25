// Independent SDK process. Do not link both adi:: libraries into one image.
#include "adi/harness/receipt_schedule.hpp"
#include <iostream>
int main() {
    using Schedule = adi::harness::ReceiptSchedule;
    std::string scope;
    std::size_t n;
    if (!(std::cin >> scope >> n)) return 1;
    Schedule::Reads work;
    for (std::size_t i=0; i<n; ++i) {
        std::string name;
        if (!(std::cin >> name)) return 1;
        work[name].insert(name);
    }
    Schedule schedule(work);
    std::uint64_t epoch;
    std::string pin;
    std::size_t len;
    while (std::cin >> epoch >> pin >> len) {
        if (len > 16000000 || std::cin.get()!='\n') return 1;
        std::string frame(len, '\0');
        if (!std::cin.read(frame.data(), static_cast<std::streamsize>(len))) return 1;
        auto result = schedule.apply(frame, scope, epoch, pin);
        std::cout << (result.accepted ? "ok" : "blocked");
        for (const auto& id : result.recheck) std::cout << ' ' << id;
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
