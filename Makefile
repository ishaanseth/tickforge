# Convenience targets. Every target is a thin wrapper over cmake / pip / pytest.
PY ?= python3
BUILD ?= build
DATE ?= 07302019
SYMBOLS ?= AAPL MSFT INTC CSCO

.PHONY: all build test cpptest pytest lint bench data figures notebooks clean

all: build test

build:            ## C++ library, tools, tests, benchmarks + editable Python package
	cmake -S . -B $(BUILD) -DCMAKE_BUILD_TYPE=Release
	cmake --build $(BUILD) -j
	$(PY) -m pip install --no-build-isolation -e . -q

cpptest: build
	ctest --test-dir $(BUILD) --output-on-failure -j

pytest:
	$(PY) -m pytest -q

test: cpptest pytest

lint:
	ruff check python tests scripts
	ruff format --check python tests scripts
	mypy

data:             ## one command: download Nasdaq ITCH 5.0 sample, verify md5, extract symbols
	$(PY) -m tickforge.data all --date $(DATE) --out data --symbols $(SYMBOLS)

bench: build      ## C++ micro-benchmarks + latency percentiles + Python comparisons -> results/
	$(PY) scripts/run_benchmarks.py --build $(BUILD) --out results

figures:          ## regenerate docs/figures and results/*.json from real runs
	$(PY) scripts/make_figures.py --out docs/figures --results results

notebooks:
	$(PY) scripts/run_notebooks.py

clean:
	rm -rf $(BUILD) _skbuild *.egg-info
