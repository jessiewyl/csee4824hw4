CXX = g++
# No -march: one common x86-64 binary, so Intel and AMD run the same instructions.
CXXFLAGS ?= -O2 -std=c++20 -Wall -Wextra -g
# On a Mac with Homebrew Boost, run:  make CPPFLAGS=-I/opt/homebrew/include
CPPFLAGS ?=
 
.PHONY: all clean
all: sorting

sorting: sorting.cpp
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $< -o $@
 
clean:
	rm -f sorting
