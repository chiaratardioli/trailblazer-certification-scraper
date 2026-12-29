.PHONY: dashboard scrape test install help

# Run the Streamlit dashboard
dashboard:
	python3 -m streamlit run dashboard/app.py

# Run the Trailblazer scraper
scrape:
	python3 main.py

# Run automated tests
test:
	python3 -m pytest

# Install project dependencies
install:
	python3 -m pip install -r requirements.txt

# Show available commands
help:
	@echo "Available commands:"
	@echo "  make dashboard  - Start the BWBW dashboard"
	@echo "  make scrape     - Run the Trailblazer scraper"
	@echo "  make test       - Run automated tests"
	@echo "  make install    - Install project dependencies"
	@echo "  make help       - Show this help"