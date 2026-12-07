#include "include/experiment.hpp"
int main(int argc, char** argv) {
    auto o = lab::options(argc, argv);
    std::vector<uint64_t> data(o.n);
    for (size_t i = 0; i < o.n; ++i) data[i] = i * 17;
    for (int r = 0; r < o.repeats; ++r) {
        auto start = lab::start_measurement();
        auto sum = lab::consume(data.data(), data.size(), 8);
        lab::result("stream traversal", r, o.n, start, sum);
    }
}
