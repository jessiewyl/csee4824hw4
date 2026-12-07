#include "include/experiment.hpp"

int main(int argc, char** argv) {
    auto o = lab::options(argc, argv);
    const size_t bytes = o.n * sizeof(uint64_t);
    void* memory = mmap(nullptr, bytes, PROT_READ | PROT_WRITE,
                        MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (memory == MAP_FAILED) throw std::runtime_error("mmap failed");
    if (madvise(memory, bytes, MADV_NOHUGEPAGE) != 0) perror("madvise");
    auto* p = static_cast<uint64_t*>(memory);
    size_t stride = size_t(sysconf(_SC_PAGESIZE)) / sizeof(uint64_t);
    for (size_t i = 0; i < o.n; i += stride) p[i] = i + 1;
    for (int r = 0; r < o.repeats; ++r) {
        auto start = lab::start_measurement();
        auto sum = lab::consume(p, o.n, stride);
        lab::result("page-stride traversal", r, o.n, start, sum);
    }
    std::ifstream smaps("/proc/self/smaps");
    std::string line;
    bool inside = false;
    size_t huge_kb = 0;
    const auto address = reinterpret_cast<uintptr_t>(memory);
    while (std::getline(smaps, line)) {
        unsigned long lo, hi;
        if (std::sscanf(line.c_str(), "%lx-%lx", &lo, &hi) == 2)
            inside = lo <= address && address < hi;
        else if (inside && line.rfind("AnonHugePages:", 0) == 0) {
            std::sscanf(line.c_str(), "AnonHugePages: %zu kB", &huge_kb);
            break;
        }
    }
    std::cout << "mapping_AnonHugePages_kB=" << huge_kb << '\n';
    if (!huge_kb) std::cout << "Huge-page backing not confirmed.\n";
    munmap(memory, bytes);
}

