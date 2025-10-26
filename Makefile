.PHONY: up build test
up:
	docker compose up --build

build:
	docker build -t contract-intel-complete .

test:
	pytest -q
