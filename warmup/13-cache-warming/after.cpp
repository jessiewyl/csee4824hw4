#include "include/experiment.hpp"

int main(int argc, char** argv) {
    auto o = lab::options(argc, argv);
    std::vector<uint64_t> target(o.n), evict(std::max<size_t>(o.n * 4, 4194304));
    for (size_t i = 0; i < target.size(); ++i) target[i] = i;
    for (size_t i = 0; i < evict.size(); ++i) evict[i] = i;
    for (int r = 0; r < o.repeats; ++r) {
        lab::observed = lab::consume(target.data(), target.size(), 8);
        auto start = lab::start_measurement();
        auto sum = lab::consume(target.data(), target.size());
        lab::result("target traversal; preparation excluded", r, o.n, start, sum);
    }
}
