#include <limits>
#define main benchmark_main
#include "sorting.cpp"
#undef main

template <class T, class Less>
bool check(const char* type, const char* test,
           std::vector<T> input, Less less) {
    bool all_ok = true;
    auto ref = input;
    std::stable_sort(ref.begin(), ref.end(), less);

    for (const char* name :
         {"stable_sort", "heapsort", "spreadsort"}) {
        auto out = input;
        Algo algo = parse_algo(name);
        sort_one(algo, out, less);

        bool stable_ok = true;
        bool valid = validate(out, ref, input, stable_ok);
        bool pass = valid &&
                    (algo != STABLE_SORT || stable_ok);

        std::printf("%s,%s,%s,%s\n",
                    test, type, name,
                    pass ? "PASS" : "FAIL");
        all_ok &= pass;
    }
    return all_ok;
}

int main() {
    bool ok = true;
    std::printf("test,type,algo,result\n");

    ok &= check("u32", "empty",
                std::vector<uint32_t>{},
                std::less<uint32_t>());

    ok &= check("f32", "empty",
                std::vector<float>{},
                std::less<float>());

    ok &= check("rec", "empty",
                std::vector<Rec>{},
                [](const Rec& a, const Rec& b) {
                    return a.key < b.key;
                });


    ok &= check("u32", "sorted",
                std::vector<uint32_t>{0, 1, 2, 2, 5, 9, 100},
                std::less<uint32_t>());

    ok &= check("f32", "sorted",
                std::vector<float>{-10.5f, -2.0f, 0.0f, 1.5f, 1.5f, 8.0f},
                std::less<float>());

    ok &= check("rec", "sorted",
                build<Rec>({0, 1, 2, 2, 5, 9, 100}, "uniform"),
                [](const Rec& a, const Rec& b) {
                    return a.key < b.key;
                });


    std::vector<uint32_t> extreme_u32 = {
        UINT32_MAX, 0, 1, UINT32_MAX - 1, 0, UINT32_MAX
    };

    using F = std::numeric_limits<float>;

    std::vector<float> extreme_f32 = {
        F::max(), F::lowest(),
        0.0f, -0.0f,
        F::min(), -F::min(),
        F::denorm_min(), -F::denorm_min(),
        1.0f, -1.0f
    };

    auto rec_less = [](const Rec& a, const Rec& b) {
        return a.key < b.key;
    };

    ok &= check("u32", "extreme",
                extreme_u32, std::less<uint32_t>());

    ok &= check("f32", "extreme",
                extreme_f32, std::less<float>());

    ok &= check("rec", "extreme",
                build<Rec>(extreme_u32, "uniform"),
                rec_less);

    std::vector<uint32_t> large_u32(4096);
    std::vector<float> large_f32(4096);

    for (size_t i = 0; i < large_u32.size(); ++i) {
        large_u32[i] = extreme_u32[i % extreme_u32.size()];
        large_f32[i] = extreme_f32[i % extreme_f32.size()];
    }

    std::mt19937 rng(12345);
    std::shuffle(large_u32.begin(), large_u32.end(), rng);
    std::shuffle(large_f32.begin(), large_f32.end(), rng);

    ok &= check("u32", "extreme_large",
                large_u32, std::less<uint32_t>());

    ok &= check("f32", "extreme_large",
                large_f32, std::less<float>());

    ok &= check("rec", "extreme_large",
                build<Rec>(large_u32, "uniform"),
                rec_less);


    ok &= check("rec", "repeated_keys",
                build<Rec>({3, 1, 3, 2, 1, 3, 2, 1}, "dups"),
                rec_less);

    ok &= check("rec", "all_equal",
                build<Rec>(std::vector<uint32_t>(4096, 42), "allequal"),
                rec_less);

    ok &= check("rec", "reverse_duplicates",
                build<Rec>({9, 9, 5, 5, 3, 3, 1, 1, 0}, "reverse"),
                rec_less);

    return ok ? 0 : 1;
}
