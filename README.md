# receipt-ledger-matcher

An OpenCV + SQLite reconciliation tool that cleans up noisy thermal receipt photos, parses invoice IDs and totals, and checks them against a daily accounting ledger CSV to catch missing receipts or cash discrepancies.

## Background

During end-of-day cash reconciliation in a retail showroom (100+ daily transactions), most discrepancies came down to two things: a mistyped digit in the POS ledger or a missing paper receipt. This tool automates the preprocessing and cross-checking step using OpenCV and an embedded SQLite database.

## Local setup

1. Install Python dependencies:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

2. For image OCR (`--receipts-dir`), install the Tesseract binary on your OS (e.g., `apt install tesseract-ocr` or the UB Mannheim Windows installer) and make sure `tesseract` is in your `PATH`.

## Usage

Dry-run reconciliation using pre-extracted text files (no Tesseract needed):
```bash
python main.py --ledger data/sample_ledger.csv --text-dir data/sample_ocr_texts
```

Run directly on receipt photos:
```bash
python main.py --ledger data/sample_ledger.csv --receipts-dir path/to/receipt_images --tolerance 0.05
```

### Example terminal output

```text
Loaded 4 ledger entries from data/sample_ledger.csv
------------------------------------------------------------
Matched           : 2
Mismatched        : 1
Missing in ledger : 0
Missing receipts  : 1
  [DIFF] INV-1042: ledger=89.00, receipt=95.0, diff=6.0
  [NO RECEIPT] INV-1044: expected 64.20
```

## Running tests

```bash
pytest -v
# or:
python -m unittest discover -s tests -v
```

## Known Limitations

- Handwritten invoices fail OCR almost every time; this pipeline only works reliably on printed thermal or laser receipts.
- Heavily crumpled paper or harsh shadow gradients across the receipt still break adaptive thresholding.
- Regex total extraction assumes English labels (`TOTAL`, `GRAND TOTAL`, `NET DUE`). Supporting Arabic-only receipts will require switching to an Arabic Tesseract traineddata model (`ara`) and extending the regex patterns.
