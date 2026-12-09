#include <vector>
#include <cstddef>
#include <iostream>

void kernel_before(float*, const float*, const float*, std::size_t);
void kernel_after(float*, const float*, const float*, std::size_t);

int main() {
    for (std::size_t n : {1, 2, 3, 4, 5, 17, 1048576}) {
        std::vector<float> a(n), b(n);
        std::vector<float> c_before(n), c_after(n);

        for (std::size_t i = 0; i < n; ++i) {
            a[i] = float(i % 121);
            b[i] = float(i % 97);
        }

        kernel_before(
            c_before.data(), a.data(), b.data(), n
        );

        kernel_after(
            c_after.data(), a.data(), b.data(), n
        );

        for (std::size_t i = 0; i < n; ++i) {
            float expected = float(i % 121 + 3 * (i % 97));

            if (c_before[i] != expected ||
                c_after[i] != expected) {
                std::cerr << "Mismatch: n=" << n
                          << ", i=" << i << '\n';
                return 1;
            }
        }

        std::cout << "Element-wise PASS: n=" << n << '\n';
    }

    return 0;
}
