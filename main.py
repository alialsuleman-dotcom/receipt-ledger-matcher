import argparse
import os
import sys
import cv2

from src.preprocess import preprocess_receipt, is_too_blurry
from src.parser import parse_receipt_text
from src.reconciler import LedgerReconciler


def run_ocr(preprocessed_img) -> str:
    try:
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "pytesseract is required for image OCR. Install it or use --text-dir for dry runs."
        ) from exc
    return pytesseract.image_to_string(preprocessed_img, config="--psm 6")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Preprocess receipt scans and reconcile totals against a daily sales ledger."
    )
    parser.add_argument("--ledger", required=True, help="Path to daily ledger CSV")
    parser.add_argument("--receipts-dir", help="Directory containing receipt images (.jpg/.png)")
    parser.add_argument("--text-dir", help="Directory containing pre-extracted OCR .txt files (for testing without Tesseract)")
    parser.add_argument("--tolerance", type=float, default=0.05, help="Allowed rounding difference")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    reconciler = LedgerReconciler()
    count = reconciler.load_ledger_csv(args.ledger)
    print(f"Loaded {count} ledger entries from {args.ledger}")

    if args.text_dir:
        for fname in sorted(os.listdir(args.text_dir)):
            if not fname.endswith(".txt"):
                continue
            with open(os.path.join(args.text_dir, fname), "r", encoding="utf-8") as f:
                parsed = parse_receipt_text(f.read())
            reconciler.add_receipt(parsed)
    elif args.receipts_dir:
        for fname in sorted(os.listdir(args.receipts_dir)):
            if not fname.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            img = cv2.imread(os.path.join(args.receipts_dir, fname))
            if is_too_blurry(img):
                print(f"[WARN] {fname} looks blurry; OCR accuracy may drop.")
            cleaned = preprocess_receipt(img)
            raw_text = run_ocr(cleaned)
            reconciler.add_receipt(parse_receipt_text(raw_text))
    else:
        print("Provide either --receipts-dir or --text-dir.")
        return 1

    report = reconciler.reconcile(tolerance=args.tolerance)
    print("-" * 60)
    print(f"Matched           : {len(report['matched'])}")
    print(f"Mismatched        : {len(report['mismatched'])}")
    print(f"Missing in ledger : {len(report['missing_in_ledger'])}")
    print(f"Missing receipts  : {len(report['missing_receipts'])}")

    for item in report["mismatched"]:
        print(
            f"  [DIFF] {item['invoice_id']}: ledger={item['ledger_amount']:.2f}, "
            f"receipt={item['receipt_amount']}, diff={item['diff']}"
        )
    for item in report["missing_receipts"]:
        print(f"  [NO RECEIPT] {item['invoice_id']}: expected {item['ledger_amount']:.2f}")

    reconciler.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
