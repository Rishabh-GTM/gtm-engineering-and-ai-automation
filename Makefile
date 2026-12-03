FOLDERS := $(wildcard 0*-*)

.PHONY: install test

install:
	@for d in $(FOLDERS); do echo "== $$d"; pip install -q -r $$d/requirements-dev.txt; done

test:
	@scripts/test-all.sh
