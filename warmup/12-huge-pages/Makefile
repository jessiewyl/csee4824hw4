CXX = c++
CXXFLAGS ?= -O3 -std=c++20 -Wall -Wextra -g
.PHONY: all clean
all: before after
before: before.cpp include/experiment.hpp ../include/runner.hpp ../include/perf_control.hpp
	$(CXX) $(CXXFLAGS) -pthread $< -o $@
after: after.cpp include/experiment.hpp ../include/runner.hpp ../include/perf_control.hpp
	$(CXX) $(CXXFLAGS) -pthread $< -o $@
clean:
	rm -f before after *.o
	rm -rf before.dSYM after.dSYM benchmark.dSYM
