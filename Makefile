PY = uv run python -I

.PHONY: test leakcheck hooks census results

test:
	uv run pytest -q

leakcheck:
	uv run python scripts/leakcheck.py --all

hooks:
	printf '#!/bin/sh\nexec uv run python scripts/leakcheck.py\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit

results:
	uv run python -I -m mymom.score
