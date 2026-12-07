# GCC instrumentation workflow; choose a real GCC C++ driver, not Apple's g++ alias.
CXX = g++
CXXFLAGS ?= -O3 -std=c++20 -Wall -Wextra -g
.PHONY: all clean pgo
all: before
before: before.cpp include/experiment.hpp ../include/runner.hpp ../include/perf_control.hpp
	$(CXX) $(CXXFLAGS) $< -o $@
# Training and profile-use builds deliberately use the same source and output path.
# Override TRAIN_DISTRIBUTION=regular to study a different training input.
TRAIN_DISTRIBUTION ?= random
pgo: before
	mkdir -p profiles
	rm -f profiles/*.gcda
	$(CXX) $(CXXFLAGS) -fprofile-generate=profiles after.cpp -o after
	./after --n 1000000 --repeats 3 --distribution $(TRAIN_DISTRIBUTION)
	$(CXX) $(CXXFLAGS) -Werror=missing-profile -fprofile-use=profiles after.cpp -o after
clean:
	rm -f before after profiles/*.gcda
	rm -rf before.dSYM after.dSYM benchmark.dSYM
