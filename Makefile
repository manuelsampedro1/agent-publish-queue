.PHONY: test lint build smoke

test:
	PYTHONPATH=src python3 -m unittest discover -s tests

lint:
	python3 -m py_compile src/agent_publish_queue/*.py tests/test_cli.py

build:
	python3 -m py_compile src/agent_publish_queue/*.py tests/test_cli.py

smoke:
	PYTHONPATH=src python3 -m agent_publish_queue . --include-clean
	PYTHONPATH=src python3 -m agent_publish_queue . --include-clean --format json > /tmp/agent-publish-queue.json
