# Flipkart Scraper

A command-line scraper that retrieves Flipkart product details and stores them in a local SQLite database.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run a search:

```powershell
python app.py laptop
```

Or scrape a single product page:

```powershell
python app.py "https://www.flipkart.com/..."
```

The generated `flipkart.db` file is intentionally excluded from Git.
