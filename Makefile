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

all: build/discover

build/discover: src/discover.cpp src/graph.hpp src/local.hpp src/factor.hpp src/profile.hpp src/state.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) src/discover.cpp -o $@

.PHONY: audit
audit: build/audit
	build/audit

build/audit: tests/audit.cpp src/factor.hpp src/state.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) -I src tests/audit.cpp -o $@

all: build/table

build/table: src/table.cpp src/graph.hpp src/local.hpp src/profile.hpp src/factor.hpp src/state.hpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) src/table.cpp -o $@
