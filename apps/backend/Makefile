.PHONY: lint seed test typecheck

lint:
	.venv/bin/ruff check app tests

seed:
	.venv/bin/python -m app.db.seed

test:
	.venv/bin/pytest

typecheck:
	.venv/bin/python -m compileall app
