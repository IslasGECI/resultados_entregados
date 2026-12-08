.PHONY: acceptance canario check clean format install tests

all: check tests acceptance

module = resultados_entregados

acceptance:
	pytest --verbose tests/test_acceptance_*.py

canario:
	pytest --verbose tests/test_canary.py -m canario

check:
	black --check --line-length 100 ${module}
	black --check --line-length 100 tests
	flake8 --max-line-length 100 ${module}
	flake8 --max-line-length 100 tests
	mypy ${module}
	mypy tests

clean:
	rm --force --recursive .*_cache
	rm --force --recursive ${module}.egg-info
	rm --force --recursive ${module}/__pycache__
	rm --force --recursive tests/__pycache__

format:
	black --line-length 100 ${module}
	black --line-length 100 tests

install:
	pip install --editable .

tests:
	pytest --verbose --ignore-glob='*_acceptance_*.py' --ignore=tests/test_canary.py
