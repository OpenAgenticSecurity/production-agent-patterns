.PHONY: check test catalog agent-check

export PYTHONDONTWRITEBYTECODE = 1

# Structure, bilingual parity, neutrality, hygiene, and generated-file freshness.
check:
	bash scripts/check-docs.sh

# Unit tests for the checker, the catalog generator, the probes, and the site.
test:
	python3 -m unittest discover -b -s tests

# Regenerate catalog.json and docs/catalog*.md from the pillars and bindings.
catalog:
	python3 scripts/build_catalog.py

agent-check: check test

.PHONY: site preview
site: catalog
	python3 scripts/render_site.py

preview: site
	python3 -m http.server 4180 --bind 127.0.0.1 --directory dist/site
