PYTHON ?= python3
FONT ?= medium
.PHONY: all as3000 neo check check-as3000 check-neo launch-as3000 launch-neo prepare check-layout
all: as3000 neo
as3000:
	$(PYTHON) src/launch.py --build-only
neo:
	$(PYTHON) neo/launch.py --build-only --font $(FONT)
check: check-layout check-as3000 check-neo
	$(PYTHON) tests/check-rom.py all
check-as3000:
	$(PYTHON) tests/as3000/check.py
check-neo:
	$(PYTHON) tests/neo/check.py
launch-as3000:
	$(PYTHON) src/launch.py
launch-neo:
	$(PYTHON) neo/launch.py --font $(FONT)
prepare:
	$(PYTHON) src/prepare.py as3000
	$(PYTHON) src/prepare.py neo

check-layout:
	$(PYTHON) tests/check-layout.py
