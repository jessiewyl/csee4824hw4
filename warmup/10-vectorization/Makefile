CXX = c++
CXXFLAGS ?= -std=c++20 -Wall -Wextra -g
.PHONY: all clean
all: before after
main.o: main.cpp include/experiment.hpp ../include/runner.hpp ../include/perf_control.hpp
	$(CXX) $(CXXFLAGS) -O2 -c $< -o $@
before.o: kernel.cpp
	$(CXX) $(CXXFLAGS) -O3 -fno-tree-vectorize -c $< -o $@
after.o: kernel.cpp
	$(CXX) $(CXXFLAGS) -O3 -ftree-vectorize -c $< -o $@
before: main.o before.o
	$(CXX) $^ -o $@
after: main.o after.o
	$(CXX) $^ -o $@
clean:
	rm -f before after *.o
	rm -rf before.dSYM after.dSYM benchmark.dSYM
