PYTHON ?= python3

.PHONY: env build-hw1 run-hw1 install-mlflow run-mlflow-db run-rustfs init-rustfs upload-data freshbuild

env:
	@test -f .env || cp .env.example .env

build-hw1:
	docker compose build train api

run-hw1:
	docker compose up -d train api

install-mlflow:
	$(PYTHON) -m pip install --group train --group mlflow

run-mlflow-db:
	docker compose up -d --wait ml_flow_postgress-db

run-rustfs: env
	docker compose up -d rustfs

# Конечно этот безумный curl был навайбкожен, мы же не bash пришли учить) ну и я надеюсь что старт хранилки будет явно не на мне а на dev-ops по согласованию ИБ вот он иснтрукции по разворчиванию и будет писать)
init-rustfs upload-data: run-rustfs
	@set -eu; \
	endpoint="http://$$(docker compose port rustfs 9000)"; \
	bucket=mlops-hw1; \
	if [ "$@" = upload-data ] && [ ! -s data/train.csv ]; then \
		printf '%s\n' 'Expected a non-empty data/train.csv' >&2; \
		exit 1; \
	fi; \
	curl -q --noproxy '*' --fail --silent --show-error --retry 10 --retry-connrefused \
		--retry-max-time 30 --max-time 5 "$$endpoint/health" >/dev/null; \
	access_key=$$(docker compose exec -T rustfs printenv RUSTFS_ACCESS_KEY); \
	secret_key=$$(docker compose exec -T rustfs printenv RUSTFS_SECRET_KEY); \
	credentials="$$access_key:$$secret_key"; \
	if [ -z "$$access_key" ] || [ -z "$$secret_key" ] || \
		[ "$$credentials" != "$$(printf '%s' "$$credentials" | tr -d '\r\n')" ]; then \
		printf '%s\n' 'Invalid RustFS credentials' >&2; \
		exit 1; \
	fi; \
	credentials=$$(printf '%s' "$$credentials" | sed 's/[\\"]/\\&/g'); \
	request() { \
		resource=$$1; shift; \
		printf 'user = "%s"\n' "$$credentials" | \
			curl -q --config - --noproxy '*' --silent --show-error --max-time 10 \
				--aws-sigv4 aws:amz:us-east-1:s3 --output /dev/null --write-out '%{http_code}' \
				"$$@" "$$endpoint/$$resource"; \
	}; \
	status=$$(request "$$bucket" --head); \
	case "$$status" in \
		200) printf 'RustFS bucket %s already exists\n' "$$bucket" ;; \
		404) \
			status=$$(request "$$bucket" --request PUT); \
			case "$$status" in \
				200|409) status=$$(request "$$bucket" --head) ;; \
				*) printf 'Could not create RustFS bucket %s (HTTP %s)\n' "$$bucket" "$$status" >&2; exit 1 ;; \
			esac; \
			if [ "$$status" != 200 ]; then \
				printf 'Could not verify RustFS bucket %s (HTTP %s)\n' "$$bucket" "$$status" >&2; \
				exit 1; \
			fi; \
			printf 'RustFS bucket %s is ready\n' "$$bucket" ;; \
		*) printf 'Could not access RustFS bucket %s (HTTP %s)\n' "$$bucket" "$$status" >&2; exit 1 ;; \
	esac; \
	if [ "$@" = upload-data ]; then \
		status=$$(request "$$bucket/train.csv" --upload-file data/train.csv --header 'Content-Type: text/csv'); \
		if [ "$$status" != 200 ]; then \
			printf 'Could not upload data/train.csv (HTTP %s)\n' "$$status" >&2; \
			exit 1; \
		fi; \
		printf 'Uploaded data/train.csv to s3://%s/train.csv\n' "$$bucket"; \
	fi

freshbuild: env
	docker compose config --quiet
	$(MAKE) install-mlflow
	$(MAKE) build-hw1
	$(MAKE) run-mlflow-db
	$(MAKE) upload-data
	docker compose up -d --force-recreate --wait train api
