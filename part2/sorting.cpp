#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#include <sys/resource.h>
#include <boost/sort/spreadsort/spreadsort.hpp>
#ifdef __linux__
#include <linux/perf_event.h>
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <unistd.h>
#endif

struct Rec {
    uint32_t key;
    uint32_t pos;
    uint8_t payload[56];

};

struct EvSpec { uint32_t type; uint64_t config; };

class CounterGroup {
public:
    explicit CounterGroup(const std::vector<EvSpec>& specs) : vals_(specs.size(), -1) {
#ifdef __linux__
        for (const auto& s : specs) {
            perf_event_attr a;
            std::memset(&a, 0, sizeof a);
            a.size = sizeof a;
            a.type = s.type;
            a.config = s.config;
            a.disabled = (leader_ < 0);
            a.exclude_kernel = 1;
            a.exclude_hv = 1;
            a.read_format = PERF_FORMAT_GROUP | PERF_FORMAT_TOTAL_TIME_ENABLED |
                            PERF_FORMAT_TOTAL_TIME_RUNNING;
            int fd = (int)syscall(SYS_perf_event_open, &a, 0, -1, leader_, 0);
            fds_.push_back(fd);
            if (fd >= 0 && leader_ < 0) leader_ = fd;
        }
#else
        fds_.assign(specs.size(), -1);
#endif
    }
    ~CounterGroup() {
#ifdef __linux__
        for (int fd : fds_) if (fd >= 0) close(fd);
#endif
    }
    void start() {
#ifdef __linux__
        if (leader_ < 0) return;
        ioctl(leader_, PERF_EVENT_IOC_RESET, PERF_IOC_FLAG_GROUP);
        ioctl(leader_, PERF_EVENT_IOC_ENABLE, PERF_IOC_FLAG_GROUP);
#endif
    }
    void stop() {
#ifdef __linux__
        if (leader_ < 0) return;
        ioctl(leader_, PERF_EVENT_IOC_DISABLE, PERF_IOC_FLAG_GROUP);
        uint64_t buf[3 + 16] = {0};          // nr, time_enabled, time_running, values...
        if (read(leader_, buf, sizeof buf) <= 0) return;
        uint64_t enabled = buf[1], running = buf[2];
        run_pct_ = enabled ? 100.0 * double(running) / double(enabled) : 0.0;
        double scale = running ? double(enabled) / double(running) : 0.0;
        size_t k = 0;
        for (size_t i = 0; i < fds_.size(); ++i) {
            if (fds_[i] < 0) { vals_[i] = -1; continue; }
            vals_[i] = (long long)(double(buf[3 + k]) * scale);
            ++k;
        }
#endif
    }
    long long value(size_t i) const { return vals_[i]; }
    double run_pct() const { return run_pct_; }
private:
    std::vector<int> fds_;
    int leader_ = -1;
    std::vector<long long> vals_;
    double run_pct_ = -1.0;
};

#ifdef __linux__
static const std::vector<EvSpec> CORE_EVENTS = {
    {PERF_TYPE_HARDWARE, PERF_COUNT_HW_CPU_CYCLES},
    {PERF_TYPE_HARDWARE, PERF_COUNT_HW_INSTRUCTIONS},
    {PERF_TYPE_HARDWARE, PERF_COUNT_HW_BRANCH_INSTRUCTIONS},
    {PERF_TYPE_HARDWARE, PERF_COUNT_HW_BRANCH_MISSES},
};
static const std::vector<EvSpec> MEM_EVENTS = {
    {PERF_TYPE_HARDWARE, PERF_COUNT_HW_CACHE_MISSES},   // last-level cache misses (generic alias)
    {PERF_TYPE_HW_CACHE, PERF_COUNT_HW_CACHE_DTLB | (PERF_COUNT_HW_CACHE_OP_READ << 8) |
                         (PERF_COUNT_HW_CACHE_RESULT_MISS << 16)},  // dTLB load misses
};
#else
static const std::vector<EvSpec> CORE_EVENTS(4, EvSpec{0, 0});
static const std::vector<EvSpec> MEM_EVENTS(2, EvSpec{0, 0});
#endif

// ---------------------------------------------------------------- input generation
// All distributions are generated as 32-bit keys from a seeded RNG, so every
// algorithm sees exactly the same input for a given (dist, n, seed).
static std::vector<uint32_t> gen_keys(const std::string& dist, size_t n, uint64_t seed) {
    std::mt19937_64 rng(seed);
    std::vector<uint32_t> k(n);
    std::uniform_int_distribution<uint32_t> full(0, UINT32_MAX);
    if (dist == "uniform") {
        for (auto& x : k) x = full(rng);                       // every 32-bit value equally likely
    } else if (dist == "nearly") {
        for (auto& x : k) x = full(rng);
        std::sort(k.begin(), k.end());                         // sorted ascending ...
        std::uniform_int_distribution<size_t> idx(0, n - 1);
        size_t swaps = std::max<size_t>(1, n / 100);           // ... then 1% random pair swaps
        for (size_t s = 0; s < swaps && n > 1; ++s) std::swap(k[idx(rng)], k[idx(rng)]);
    } else if (dist == "dups") {
        std::uniform_int_distribution<uint32_t> small(0, 99);  // only 100 distinct values
        for (auto& x : k) x = small(rng);
    } else if (dist == "longtail") {
        // Pareto(x_min = 1, alpha = 1.1), shifted to start at 0: ~53% zeros, ~10% >= 7,
        // a thin tail reaching into the billions (capped at 4e9).
        std::uniform_real_distribution<double> u01(0.0, 1.0);
        for (auto& x : k) {
            double u = 1.0 - u01(rng);                         // (0, 1]
            double v = std::floor(std::pow(u, -1.0 / 1.1)) - 1.0;
            x = (uint32_t)std::min(v, 4.0e9);
        }
    } else if (dist == "reverse") {                            // out-of-distribution test
        for (auto& x : k) x = full(rng);
        std::sort(k.begin(), k.end(), std::greater<uint32_t>());
    } else if (dist == "allequal") {                           // out-of-distribution test
        std::fill(k.begin(), k.end(), 42u);
    } else {
        throw std::runtime_error("unknown dist: " + dist);
    }
    return k;
}

static bool signed_float_map(const std::string& dist) {
    return dist == "uniform" || dist == "nearly" || dist == "reverse";
}

template <class T> std::vector<T> build(const std::vector<uint32_t>& keys, const std::string& dist);

template <> std::vector<uint32_t> build(const std::vector<uint32_t>& keys, const std::string&) {
    return keys;
}
template <> std::vector<float> build(const std::vector<uint32_t>& keys, const std::string& dist) {
    // Monotonic mappings, so nearly-sorted / reverse order is preserved.
    // uniform/nearly/reverse: shift to a signed range (about -2.1e9 .. 2.1e9, includes negatives).
    // dups/longtail/allequal: the key value itself (small values stay exact and distinct).
    std::vector<float> v(keys.size());
    bool s = signed_float_map(dist);
    for (size_t i = 0; i < keys.size(); ++i)
        v[i] = s ? float(double(keys[i]) - 2147483648.0) : float(keys[i]);
    return v;
}
template <> std::vector<Rec> build(const std::vector<uint32_t>& keys, const std::string&) {
    std::vector<Rec> v(keys.size());
    for (size_t i = 0; i < keys.size(); ++i) {
        v[i].key = keys[i];
        v[i].pos = (uint32_t)i;
        for (int j = 0; j < 56; ++j) v[i].payload[j] = uint8_t(i * 7 + j);
    }
    return v;
}

// ---------------------------------------------------------------- algorithms
enum Algo { STABLE_SORT, HEAPSORT, SPREADSORT };

static Algo parse_algo(const std::string& s) {
    if (s == "stable_sort") return STABLE_SORT;
    if (s == "heapsort") return HEAPSORT;
    if (s == "spreadsort") return SPREADSORT;
    throw std::runtime_error("unknown algo: " + s);
}

static void spread(std::vector<uint32_t>& v) { boost::sort::spreadsort::integer_sort(v.begin(), v.end()); }
static void spread(std::vector<float>& v)    { boost::sort::spreadsort::float_sort(v.begin(), v.end()); }
static void spread(std::vector<Rec>& v) {
    boost::sort::spreadsort::integer_sort(
        v.begin(), v.end(),
        [](const Rec& r, unsigned shift) { return r.key >> shift; },
        [](const Rec& a, const Rec& b) { return a.key < b.key; });
}

template <class T, class Less>
static void sort_one(Algo algo, std::vector<T>& v, Less less) {
    switch (algo) {
        case STABLE_SORT: std::stable_sort(v.begin(), v.end(), less); break;
        case HEAPSORT:    std::make_heap(v.begin(), v.end(), less);
                          std::sort_heap(v.begin(), v.end(), less); break;
        case SPREADSORT:  spread(v); break;
    }
}

// ---------------------------------------------------------------- validation
// Keys must match the reference (sorted + same multiset). For records we also check
// every original position appears exactly once with its own key and payload, and
// separately report whether equal keys kept their original order (stability).
static bool validate(const std::vector<uint32_t>& out, const std::vector<uint32_t>& ref,
                     const std::vector<uint32_t>&, bool& stable_ok) {
    stable_ok = true;
    return out == ref;
}
static bool validate(const std::vector<float>& out, const std::vector<float>& ref,
                     const std::vector<float>&, bool& stable_ok) {
    stable_ok = true;
    return out == ref;
}
static bool validate(const std::vector<Rec>& out, const std::vector<Rec>& ref,
                     const std::vector<Rec>& input, bool& stable_ok) {
    stable_ok = true;
    if (out.size() != ref.size()) return false;
    std::vector<char> seen(out.size(), 0);
    for (size_t i = 0; i < out.size(); ++i) {
        const Rec& r = out[i];
        if (r.key != ref[i].key) return false;
        if (r.pos >= out.size() || seen[r.pos]) return false;
        seen[r.pos] = 1;
        if (input[r.pos].key != r.key) return false;
        if (std::memcmp(r.payload, input[r.pos].payload, sizeof r.payload) != 0) return false;
        if (i > 0 && r.key == out[i - 1].key && r.pos < out[i - 1].pos) stable_ok = false;
    }
    return true;
}

// ---------------------------------------------------------------- driver
struct Args {
    std::string algo = "stable_sort", type = "u32", dist = "uniform";
    size_t n = 1u << 20;
    int trials = 5;
    int batch = 1;        // sort this many independent copies per timed region (for small n)
    uint64_t seed = 12345;
    bool header = false;
};

static void print_val(long long v) {
    if (v < 0) std::printf(",NA"); else std::printf(",%lld", v);
}

template <class T, class Less>
static int run(const Args& a, const std::vector<uint32_t>& keys, Less less) {
    const Algo algo = parse_algo(a.algo);
    std::vector<T> input = build<T>(keys, a.dist);
    std::vector<T> ref = input;
    std::stable_sort(ref.begin(), ref.end(), less);

    CounterGroup core(CORE_EVENTS), mem(MEM_EVENTS);
    std::vector<std::vector<T>> work(a.batch);
    int failures = 0;

    for (int t = 0; t < a.trials; ++t) {
        for (auto& w : work) w = input;                 // fresh identical copies (not timed)

        core.start();
        mem.start();
        auto t0 = std::chrono::steady_clock::now();
        for (auto& w : work) sort_one(algo, w, less);   // TIMED REGION
        auto t1 = std::chrono::steady_clock::now();
        mem.stop();
        core.stop();

        bool valid = true, stable_ok = true;
        for (auto& w : work) {
            bool s = true;
            valid = valid && validate(w, ref, input, s);
            stable_ok = stable_ok && s;
        }
        if (!valid) ++failures;

        rusage ru;
        getrusage(RUSAGE_SELF, &ru);
        long long ns = std::chrono::duration_cast<std::chrono::nanoseconds>(t1 - t0).count();

        std::printf("%s,%s,%s,%zu,%d,%d,%lld", a.algo.c_str(), a.type.c_str(), a.dist.c_str(),
                    a.n, a.batch, t, ns);
        for (size_t i = 0; i < 4; ++i) print_val(core.value(i));
        for (size_t i = 0; i < 2; ++i) print_val(mem.value(i));
        std::printf(",%.1f,%.1f,%ld,%d,%d\n", core.run_pct(), mem.run_pct(),
                    (long)ru.ru_maxrss, valid ? 1 : 0, stable_ok ? 1 : 0);
    }
    if (failures)
        std::fprintf(stderr, "VALIDATION FAILED: %s %s %s n=%zu (%d trials)\n",
                     a.algo.c_str(), a.type.c_str(), a.dist.c_str(), a.n, failures);
    return failures ? 2 : 0;
}

int main(int argc, char** argv) {
    Args a;
    for (int i = 1; i < argc; ++i) {
        std::string k = argv[i];
        auto next = [&]() -> std::string {
            if (i + 1 >= argc) throw std::runtime_error("missing value for " + k);
            return argv[++i];
        };
        if (k == "--header") a.header = true;
        else if (k == "--algo") a.algo = next();
        else if (k == "--type") a.type = next();
        else if (k == "--dist") a.dist = next();
        else if (k == "--n") a.n = std::stoull(next());
        else if (k == "--trials") a.trials = std::stoi(next());
        else if (k == "--batch") a.batch = std::stoi(next());
        else if (k == "--seed") a.seed = std::stoull(next());
        else throw std::runtime_error("unknown option: " + k);
    }
    if (a.header) {
        std::printf("algo,type,dist,n,batch,trial,ns,cycles,instructions,branches,branch_misses,"
                    "cache_misses,dtlb_load_misses,run_pct_core,run_pct_mem,maxrss_kb,valid,stable_ok\n");
        return 0;
    }
    if (a.n < 1 || a.trials < 1 || a.batch < 1) throw std::runtime_error("n, trials, batch must be >= 1");

    std::vector<uint32_t> keys = gen_keys(a.dist, a.n, a.seed);
    if (a.type == "u32") return run<uint32_t>(a, keys, std::less<uint32_t>());
    if (a.type == "f32") return run<float>(a, keys, std::less<float>());
    if (a.type == "rec")
        return run<Rec>(a, keys, [](const Rec& x, const Rec& y) { return x.key < y.key; });
    throw std::runtime_error("unknown type: " + a.type);
}
