#pragma once
#include <array>

// Generated from selector_model.joblib
// Feature order: arch_code, type_code, log_n,
// record_width, ascending, descending, duplicate_rate

inline const char* select_algorithm(
    const std::array<float, 7>& x) {
    if (x[6] <= 0.3176470100879669) {
        if (x[0] <= 0.5) {
            if (x[4] <= 0.9731445014476776) {
                return "spreadsort";
            } else {
                if (x[4] <= 0.9760740101337433) {
                    return "spreadsort";
                } else {
                    return "spreadsort";
                }
            }
        } else {
            if (x[1] <= 1.5) {
                if (x[2] <= 11.0) {
                    return "spreadsort";
                } else {
                    if (x[5] <= 0.6997070014476776) {
                        return "spreadsort";
                    } else {
                        return "stable_sort";
                    }
                }
            } else {
                return "spreadsort";
            }
        }
    } else {
        return "spreadsort";
    }
}
