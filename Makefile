PY = uv run python -I

.PHONY: test leakcheck releasecheck hooks census results

test:
	uv run pytest -q

leakcheck:
	uv run python scripts/leakcheck.py --all

releasecheck:
	uv run python -I scripts/releasecheck.py

hooks:
	printf '#!/bin/sh\nexec uv run python scripts/leakcheck.py\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit

census:
	$(PY) -m mymom.census

results:
	$(PY) -m mymom.score
