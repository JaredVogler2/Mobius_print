# OUROBOROS - one-command entry points.  Requires uv (https://docs.astral.sh/uv/).
PY := uv run
XVFB := xvfb-run -a -s "-screen 0 1920x1200x24"

.PHONY: env build validate quick render test test-all figures package all clean

env:            ## create the locked environment
	uv sync --extra dev

build:          ## STEP + oriented STL for every part, manifest, BOM, plates, rig, coupons
	$(PY) ouroboros build

validate:       ## full digital validation (about three hours) -> output/reports + docs/VALIDATION_RESULTS.md
	$(PY) ouroboros validate

quick:          ## coarse validation (a few minutes)
	$(PY) ouroboros validate --quick

render:         ## stills, phase strip, contact sheet, looped MP4/GIF (needs Xvfb when headless)
	$(XVFB) $(PY) ouroboros render

figures:        ## documentation figures
	$(PY) python scripts/make_figures.py

test:           ## fast test suite
	$(PY) pytest

test-all:       ## including exact gear-mesh and joint booleans
	$(PY) pytest --runslow

package:        ## versioned release archive
	$(PY) python scripts/package.py

all: env build validate test-all render figures package   ## build, verify, export everything

clean:
	rm -rf output/frames output/logs
