#include "include/experiment.hpp"

struct alignas(64) Cell { std::atomic<uint64_t> value{0}; };
int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        auto cells = std::make_unique<Cell[]>(o.threads);
        std::vector<std::thread> workers;
        for (int t = 0; t < o.threads; ++t) {
            workers.emplace_back([&, t]() {
                pin_worker(t);
                for (size_t i = 0; i < n; ++i) cells[t].value.fetch_add(1, std::memory_order_relaxed);
            });
        }
        for (auto& worker : workers) worker.join();
        uint64_t sum = 0;
        for (int t = 0; t < o.threads; ++t) sum += cells[t].value.load();
        return sum;
    });
}
