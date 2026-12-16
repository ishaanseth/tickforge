# Convenience targets. Every target is a thin wrapper over cmake / pip / pytest.
PY ?= python3
BUILD ?= build
DATE ?= 07302019
SYMBOLS ?= AAPL MSFT INTC CSCO

.PHONY: all build test cpptest pytest lint bench data data-study figures real-figures studies forecast notebooks clean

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

data-study:       ## both study days (30 Jul fit, 30 Aug test; about 7.7 GB of downloads)
	$(PY) -m tickforge.data all --date 07302019 --out data --symbols $(SYMBOLS)
	$(PY) -m tickforge.data all --date 08302019 --out data --symbols $(SYMBOLS)

bench: build      ## C++ micro-benchmarks + latency percentiles + Python comparisons -> results/
	$(PY) scripts/run_benchmarks.py --build $(BUILD) --out results

figures:          ## regenerate docs/figures and results/*.json from real runs
	$(PY) scripts/make_figures.py --out docs/figures --results results

real-figures:     ## the AAPL versions of the core figures (needs `make data`)
	$(PY) scripts/make_figures.py --source real --symbol AAPL --out docs/figures --results results/real

forecast:         ## out-of-sample mid-move forecasting benchmark (needs `make data-study`; --deep needs torch)
	$(PY) scripts/forecast_benchmark.py --out results/real/forecast.json

studies:          ## real-data microstructure studies -> results/real/studies.json, docs/figures/real_*.png
	$(PY) scripts/real_studies.py --out docs/figures --results results/real

notebooks:
	$(PY) scripts/run_notebooks.py

clean:
	rm -rf $(BUILD) _skbuild *.egg-info
