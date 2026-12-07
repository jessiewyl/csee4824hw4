CXX = c++
CXXFLAGS ?= -O3 -std=c++20 -Wall -Wextra -g
.PHONY: all clean
all: benchmark
benchmark: main.cpp include/experiment.hpp ../include/runner.hpp ../include/perf_control.hpp
	$(CXX) $(CXXFLAGS) $< -o $@
clean:
	rm -f benchmark
	rm -rf before.dSYM after.dSYM benchmark.dSYM
