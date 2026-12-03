FOLDERS := $(wildcard 0*-*)

.PHONY: install test

install:
	@for d in $(FOLDERS); do \
	  if [ -f $$d/requirements-dev.txt ]; then echo "== $$d"; pip install -q -r $$d/requirements-dev.txt; \
	  else echo "== $$d (no Python requirements)"; fi; \
	done

test:
	@scripts/test-all.sh
