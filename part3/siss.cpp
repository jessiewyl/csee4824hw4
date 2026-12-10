#define SISS_LIBRARY
#include "profiler.cpp"
#undef SISS_LIBRARY

#include "selector.hpp"
#include <fstream>
#include <iostream>

using Clock = std::chrono::steady_clock;

static long long elapsed_ns(
    Clock::time_point a,
    Clock::time_point b) {

    return std::chrono::duration_cast<
        std::chrono::nanoseconds>(b - a).count();
}

template<class T>
std::vector<T> read_input(const std::string& path) {
    std::ifstream file(path,
        std::ios::binary | std::ios::ate);

    if (!file)
        throw std::runtime_error("Cannot open input");

    auto bytes = file.tellg();

    if (bytes < 0 || bytes % sizeof(T) != 0)
        throw std::runtime_error("Invalid file size");

    std::vector<T> data(
        static_cast<size_t>(bytes) / sizeof(T));

    file.seekg(0);

    if (!data.empty() &&
        !file.read(reinterpret_cast<char*>(data.data()),
                   bytes))
        throw std::runtime_error("Cannot read input");

    return data;
}

template<class T>
void write_output(const std::string& path,
                  const std::vector<T>& data) {
    std::ofstream file(path, std::ios::binary);

    if (!file)
        throw std::runtime_error("Cannot open output");

    if (!data.empty())
        file.write(
            reinterpret_cast<const char*>(data.data()),
            data.size() * sizeof(T));

    file.close();

    if (!file)
        throw std::runtime_error("Cannot write output");
}

template<class T, class Less>
int run_siss(
    const std::string& input_path,
    const std::string& output_path,
    int arch_code,
    int type_code,
    const std::string& mode,
    bool require_stable,
    Less less) {

    auto input = read_input<T>(input_path);

    // Input contract: finite floats and original record positions.
    if constexpr (std::is_same_v<T, float>) {
        for (float x : input)
            if (!std::isfinite(x))
                throw std::runtime_error("Non-finite float");
    }

    if constexpr (std::is_same_v<T, Rec>) {
        for (size_t i = 0; i < input.size(); ++i)
            if (input[i].pos != i)
                throw std::runtime_error("Invalid original position");
    }

    auto out = input;

    Features f{};
    long long profile_ns = 0;
    long long early_ns = 0;

    const bool adaptive =
        mode == "auto" || mode == "auto_v2";

    const char* early_choice = nullptr;

    // V2: Skip profiling when the decision is already known.
    // These rules are derived from the current trained tree.
    if (mode == "auto_v2") {
        auto e0 = Clock::now();

        if (require_stable)
            early_choice = "stable_sort";
        else if (arch_code == 0 ||
                 input.size() <= 2048 ||
                 type_code == 2)
            early_choice = "spreadsort";

        early_ns = elapsed_ns(e0, Clock::now());
    }


    // Fixed-algorithm baselines skip profiling.
    if (adaptive && !early_choice) {
        auto p0 = Clock::now();
        f = profile(out);
        auto p1 = Clock::now();

        profile_ns = elapsed_ns(p0, p1);
    }

    auto s0 = Clock::now();

    std::string chosen = mode;

    if (early_choice) {
        chosen = early_choice;
    } else if (adaptive) {
        std::array<float, 7> x = {
            float(arch_code),
            float(type_code),
            float(std::log2(std::max<size_t>(1, f.n))),
            float(f.record_width),
            float(f.ascending),
            float(f.descending),
            float(f.duplicate_rate)
        };

        chosen = select_algorithm(x);

        if (require_stable)
            chosen = "stable_sort";
    }

    if (require_stable && chosen != "stable_sort")
        throw std::runtime_error("Algorithm is not stable");

    Algo algo = parse_algo(chosen);

    auto s1 = Clock::now();

    // Execute only the selected algorithm.
    auto t0 = Clock::now();
    sort_one(algo, out, less);
    auto t1 = Clock::now();

    long long selection_ns = early_ns + elapsed_ns(s0, s1);
    long long sorting_ns = elapsed_ns(t0, t1);

    long long total_ns =
        profile_ns + selection_ns + sorting_ns;

    // Validation occurs after timing.
    auto ref = input;
    std::stable_sort(ref.begin(), ref.end(), less);

    bool stable_ok = true;
    bool valid = validate(out, ref, input, stable_ok);

    if (algo == STABLE_SORT && !stable_ok)
        valid = false;

    if (valid)
        write_output(output_path, out);

    std::cout
        << mode << ","
        << chosen << ","
        << input.size() << ","
        << profile_ns << ","
        << selection_ns << ","
        << sorting_ns << ","
        << total_ns << ","
        << valid << ","
        << stable_ok << "\n";

    return valid ? 0 : 2;
}

int main(int argc, char** argv) {
    try {
        if (argc != 7) {
            std::cerr
                << "Usage: ./siss ARCH TYPE INPUT OUTPUT "
                << "MODE REQUIRE_STABLE\n";
            return 1;
        }

        std::string arch = argv[1];
        std::string type = argv[2];
        std::string mode = argv[5];
        std::string stability = argv[6];

        if (arch != "intel" && arch != "amd")
            throw std::runtime_error("Unknown architecture");

        if (stability != "0" && stability != "1")
            throw std::runtime_error("Invalid stability flag");

        int arch_code = (arch == "amd");
        bool require_stable = (stability == "1");

        if (type == "u32")
            return run_siss<uint32_t>(
                argv[3], argv[4], arch_code, 0,
                mode, require_stable,
                std::less<uint32_t>());

        if (type == "f32")
            return run_siss<float>(
                argv[3], argv[4], arch_code, 1,
                mode, require_stable,
                std::less<float>());

        if (type == "rec")
            return run_siss<Rec>(
                argv[3], argv[4], arch_code, 2,
                mode, require_stable,
                [](const Rec& a, const Rec& b) {
                    return a.key < b.key;
                });

        throw std::runtime_error("Unknown data type");

    } catch (const std::exception& e) {
        std::cerr << e.what() << "\n";
        return 1;
    }
}
