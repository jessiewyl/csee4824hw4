#define main part2_main
#include "../part2/sorting.cpp"
#undef main

struct Features {
    size_t n, record_width;
    double ascending = 0;
    double descending = 0;
    double duplicate_rate = 0;
};

static uint32_t key_of(const Rec& r) {
    return r.key;
}

static uint32_t key_of(uint32_t x) {
    return x;
}

static float key_of(float x) {
    return x;
}

template<class T>
Features profile(const std::vector<T>& input) {
    size_t n = input.size();
    Features f{n, sizeof(T)};

    if (n < 2) return f;

    size_t m = std::min<size_t>(1024, n - 1);
    size_t asc = 0, desc = 0;

    std::vector<decltype(key_of(input[0]))> sample;
    sample.reserve(m);

    for (size_t j = 0; j < m; ++j) {
        size_t i = j * (n - 1) / m;

        auto a = key_of(input[i]);
        auto b = key_of(input[i + 1]);

        asc += a < b;
        desc += a > b;
        sample.push_back(a);
    }

    std::sort(sample.begin(), sample.end());

    auto unique_end =
        std::unique(sample.begin(), sample.end());

    f.ascending = double(asc) / m;
    f.descending = double(desc) / m;
    f.duplicate_rate =
        1.0 - double(unique_end - sample.begin()) / m;

    return f;
}

template<class T>
void show(const std::vector<T>& input) {
    auto f = profile(input);

    std::printf("%zu,%zu,%.6f,%.6f,%.6f\n",
                f.n, f.record_width,
                f.ascending, f.descending,
                f.duplicate_rate);
}

#ifndef SISS_LIBRARY
int main(int argc, char** argv) {
    if (argc != 4) {
        std::fprintf(stderr,
            "Usage: ./profiler TYPE DIST N\n");
        return 1;
    }

    std::string type = argv[1], dist = argv[2];
    size_t n = std::stoull(argv[3]);

    auto keys = gen_keys(dist, n, 12345);

    if (type == "u32")
        show(build<uint32_t>(keys, dist));
    else if (type == "f32")
        show(build<float>(keys, dist));
    else if (type == "rec")
        show(build<Rec>(keys, dist));
    else
        return 1;
}

#endif
