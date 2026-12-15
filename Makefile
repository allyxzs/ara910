.PHONY: build test demo grafico serve assets check clean

build:
	python3 -m compileall -q src bin/ara910

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara910 demo

grafico:
	./bin/ara910 grafico

serve:
	./bin/ara910 serve

assets:
	python3 tools/make_assets.py

check: test demo
	./bin/ara910 grafico /tmp/grafico-910.svg
	diff assets/grafico.svg /tmp/grafico-910.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
