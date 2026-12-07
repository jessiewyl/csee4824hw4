#include "include/experiment.hpp"

int main(int argc, char** argv) {
    return lab::run(argc, argv, [](const lab::Options& o) -> uint64_t {
        const size_t n = o.n;
        std::vector<Record> records(n);
        for (auto& record : records) record.key = uint32_t(lab::random());
        uint64_t sum = 0;
        for (const auto& record : records) sum += record.key;
        return sum;
    });
}
