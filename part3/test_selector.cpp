#include <iostream>
#include <array>
#include "selector.hpp"

int main() {
    std::array<float, 7> x;

    while (std::cin >> x[0] >> x[1] >> x[2]
                    >> x[3] >> x[4] >> x[5]
                    >> x[6]) {
        std::cout << select_algorithm(x) << '\n';
    }

    return 0;
}
