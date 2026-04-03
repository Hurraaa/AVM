.PHONY: setup seed test run clean

setup:
	pip install -r requirements.txt

seed:
	python -m src.database.seed

test:
	python -m pytest tests/ -v

run:
	streamlit run dashboard/app.py

clean:
	rm -f data/avm.db
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
