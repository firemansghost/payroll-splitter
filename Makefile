.PHONY: install dev run-web run-cli test clean

install:
	pip install -r requirements.txt

dev: install
	pip install pytest black flake8

run-web:
	streamlit run app.py

run-cli:
	python cli.py --help

test:
	pytest tests/ -v

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -name "*.pyc" -delete
	rm -rf .pytest_cache/
	rm -rf dist/
	rm -rf *.egg-info/

format:
	black *.py src/
	flake8 *.py src/

docker-build:
	docker build -t payroll-splitter .

docker-run:
	docker run -p 8501:8501 -v $(PWD)/data:/app/data payroll-splitter
