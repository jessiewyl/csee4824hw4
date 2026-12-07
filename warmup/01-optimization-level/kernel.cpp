#include <cstddef>
void kernel(float* dst, const float* a, const float* b, size_t n) {
    for (size_t i = 0; i < n; ++i) dst[i] = a[i] + 3.0f * b[i];
}
