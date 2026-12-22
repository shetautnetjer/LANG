#include "adi/work_plan.hpp"

#include <cmath>
#include <cstddef>
#include <cstdint>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace adi {
namespace {

enum class Receipt { none, pass, fail };

struct Job {
    std::string id;
    std::string stamp;
    std::set<std::string> needs;
    std::vector<std::size_t> children;
    std::int64_t cost = 0;
    double score = 0;
    Receipt receipt = Receipt::none;
};

struct Board {
    std::string goal;
    std::string revision;
    std::int64_t budget = 0;
    std::int64_t workers = 0;
    std::map<std::string, std::size_t> ids;
    std::vector<Job> jobs;
    std::vector<std::size_t> order;
};

JsonObject decision(const char* status, JsonArray selected = {}) {
    return JsonObject{{"status", status}, {"selected", std::move(selected)}};
}

bool read_receipt(const JsonValue& value, const std::string& revision, Job& job) {
    const auto generation = value.get_string("revision");
    const auto kind = value.get_string("kind");
    const auto verdict = value.get_string("verdict");
    if (generation.empty() || value.get_string("evidence").empty() ||
        (kind != "observed" && kind != "predicted") ||
        (verdict != "pass" && verdict != "fail")) {
        return false;
    }
    if (generation == revision && kind == "observed") {
        job.receipt = verdict == "pass" ? Receipt::pass : Receipt::fail;
    }
    return true;
}

bool read_board(const JsonValue& value, bool require_stamps, Board& board) {
    board.goal = value.get_string("goal");
    board.revision = value.get_string("revision");
    board.budget = value.get_int("budget", -1);
    board.workers = value.get_int("workers");
    const auto* field = value.get("jobs");
    const auto* rows = field ? field->as_array() : nullptr;
    if (board.goal.empty() || board.revision.empty() ||
        board.budget < 0 || board.budget > 1'000'000 || board.workers < 1 || board.workers > 64 ||
        !rows || rows->empty() || rows->size() > 256) {
        return false;
    }

    auto& jobs = board.jobs;
    jobs.resize(rows->size());
    for (std::size_t i = 0; i < jobs.size(); ++i) {
        const auto& row = (*rows)[i];
        auto& job = jobs[i];
        job.id = row.get_string("id");
        if (job.id.empty() || !board.ids.emplace(job.id, i).second) return false;
        if (require_stamps) {
            job.stamp = row.get_string("stamp");
            if (job.stamp.empty()) return false;
        }
        job.cost = row.get_int("cost");
        if (job.cost < 1 || job.cost > 1'000'000) return false;
        if (const auto* field_score = row.get("score")) {
            const auto score = field_score->as_double();
            if (!score || !std::isfinite(*score) || *score < 0 || *score > 1) {
                return false;
            }
            job.score = *score;
        }
        if (const auto* receipt = row.get("receipt")) {
            if (!read_receipt(*receipt, board.revision, job)) return false;
        }
    }

    // Keep direct dependencies by ID for cross-revision comparisons. Child
    // indices are local to this board and used only for graph traversal.
    std::vector<std::size_t> pending(jobs.size());
    auto& order = board.order;
    for (std::size_t i = 0; i < jobs.size(); ++i) {
        const auto* needs = (*rows)[i].get("needs");
        const auto* deps = needs ? needs->as_array() : nullptr;
        if (!deps || deps->size() >= jobs.size()) return false;
        for (const auto& dep : *deps) {
            const auto* id = dep.as_string();
            if (!id) return false;
            const auto parent = board.ids.find(*id);
            if (parent == board.ids.end() || parent->second == i ||
                !jobs[i].needs.insert(*id).second) {
                return false;
            }
            jobs[parent->second].children.push_back(i);
        }
        pending[i] = deps->size();
        if (deps->empty()) order.push_back(i);
    }

    // Reject cycles anywhere, even in removed jobs or alongside a failure.
    for (std::size_t head = 0; head < order.size(); ++head) {
        for (const auto child : jobs[order[head]].children) {
            if (--pending[child] == 0) order.push_back(child);
        }
    }
    return order.size() == jobs.size();
}

Receipt matching_receipt(const Job& job, const Board& previous) {
    const auto found = previous.ids.find(job.id);
    if (found == previous.ids.end()) return Receipt::none;
    const auto& old = previous.jobs[found->second];
    if (job.stamp != old.stamp || job.needs != old.needs) return Receipt::none;
    return old.receipt;
}

JsonObject select_wave(const Board& board, std::vector<bool>& ready) {
    auto budget = board.budget;
    const auto& ids = board.ids;
    const auto& jobs = board.jobs;
    // Repeated bounded scans preserve ID order on equal cross products.
    // The ready set only shrinks, so a child can never join this wave.
    JsonArray selected;
    while (selected.size() < static_cast<std::size_t>(board.workers)) {
        auto best = ids.end();
        for (auto it = ids.begin(); it != ids.end(); ++it) {
            const auto& job = jobs[it->second];
            if (!ready[it->second] || job.cost > budget) continue;
            if (best == ids.end() ||
                job.score * jobs[best->second].cost > jobs[best->second].score * job.cost) {
                best = it;
            }
        }
        if (best == ids.end()) break;
        selected.emplace_back(best->first);
        budget -= jobs[best->second].cost;
        ready[best->second] = false;
    }
    if (selected.empty()) return decision("deferred");
    return decision("dispatch", std::move(selected));
}

JsonValue evaluate(const Board& board, const Board* previous) {
    struct State {
        bool dependencies_passed = true;
        bool dependencies_retained = true;
        bool retained = false;
    };
    std::vector<State> states(board.jobs.size());
    std::vector<bool> ready(board.jobs.size());
    bool conflict = false;
    std::size_t passed = 0;

    for (const auto i : board.order) {
        const auto& job = board.jobs[i];
        auto& state = states[i];
        auto receipt = state.dependencies_passed ? job.receipt : Receipt::none;
        if (previous && state.dependencies_passed && state.dependencies_retained &&
            job.receipt == Receipt::none) {
            receipt = matching_receipt(job, *previous);
            state.retained = receipt != Receipt::none;
        }
        if (receipt == Receipt::fail) conflict = true;
        if (receipt == Receipt::pass) ++passed;
        ready[i] = state.dependencies_passed && receipt == Receipt::none;
        // A fresh pass enables current observations and scheduling, but breaks
        // the chain of retained passes required to reuse descendant receipts.
        for (const auto child : job.children) {
            if (receipt != Receipt::pass) states[child].dependencies_passed = false;
            if (!state.retained) states[child].dependencies_retained = false;
        }
    }

    JsonObject result;
    if (conflict) result = decision("conflict");
    else if (passed == board.jobs.size()) result = decision("complete");
    else result = select_wave(board, ready);

    if (previous) {
        JsonArray retained;
        for (const auto& [id, i] : board.ids) {
            if (states[i].retained) retained.emplace_back(id);
        }
        result.emplace("retained", std::move(retained));
    }
    return result;
}

}  // namespace

JsonValue plan_work(const JsonValue& board) {
    const auto* history = board.get("previous");
    Board current;
    if (!read_board(board, history != nullptr, current)) return decision("invalid");
    if (!history) return evaluate(current, nullptr);

    Board previous;
    if (history->get("previous") || !read_board(*history, true, previous) ||
        previous.goal != current.goal || previous.revision == current.revision) {
        return decision("invalid");
    }
    return evaluate(current, &previous);
}

}  // namespace adi
