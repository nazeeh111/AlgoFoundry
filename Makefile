CXX ?= c++
CXXFLAGS ?= -O3 -std=c++17 -ffp-contract=off -Wall -Wextra -pedantic
PYTHON ?= python3
.PHONY: all check
all: build/forge

build/forge: src/forge.cpp src/state.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) src/forge.cpp -o $@

check: all
	$(PYTHON) -m unittest discover -s tests -v
