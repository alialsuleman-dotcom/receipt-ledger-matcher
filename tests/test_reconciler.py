import os
import tempfile
import unittest
import cv2
import numpy as np

from src.preprocess import preprocess_receipt, is_too_blurry
from src.parser import parse_receipt_text
from src.reconciler import LedgerReconciler


class TestReceiptLedgerMatcher(unittest.TestCase):
    def test_blurry_receipt_image_detection_and_preprocessing(self):
        # Synthetic crisp text image vs heavily blurred image
        crisp = np.full((200, 300, 3), 255, dtype=np.uint8)
        cv2.putText(crisp, "INV-1041 TOTAL 145.50", (15, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        blurry = cv2.GaussianBlur(crisp, (15, 15), 0)

        self.assertFalse(is_too_blurry(crisp, min_variance=40.0))
        self.assertTrue(is_too_blurry(blurry, min_variance=40.0))

        processed = preprocess_receipt(blurry)
        self.assertEqual(processed.ndim, 2)
        self.assertEqual(processed.shape, (200, 300))

    def test_parser_picks_grand_total_over_subtotal(self):
        sample = "INV-2099\nDate: 2026/12/19\nSubtotal: 100.00\nGrand Total: 1,125.50"
        parsed = parse_receipt_text(sample)
        self.assertEqual(parsed.invoice_id, "INV-2099")
        self.assertEqual(parsed.receipt_date, "2026-12-19")
        self.assertAlmostEqual(parsed.total_amount, 1125.50)

    def test_reconciler_flags_mismatch_and_missing_receipt(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as f:
            f.write("invoice_id,date,amount\n")
            f.write("INV-1,2026-12-18,50.00\n")
            f.write("INV-2,2026-12-18,75.00\n")
            f.write("INV-3,2026-12-18,20.00\n")
            ledger_path = f.name

        try:
            rec = LedgerReconciler(":memory:")
            rec.load_ledger_csv(ledger_path)
            rec.add_receipt(parse_receipt_text("INV-1 TOTAL 50.02"))
            rec.add_receipt(parse_receipt_text("INV-2 TOTAL 80.00"))
            report = rec.reconcile(tolerance=0.05)

            self.assertEqual(len(report["matched"]), 1)
            self.assertEqual(len(report["mismatched"]), 1)
            self.assertEqual(report["mismatched"][0]["diff"], 5.0)
            self.assertEqual(len(report["missing_receipts"]), 1)
            self.assertEqual(report["missing_receipts"][0]["invoice_id"], "INV-3")
            rec.close()
        finally:
            os.remove(ledger_path)

    def test_preprocess_rejects_empty_image(self):
        with self.assertRaises(ValueError):
            preprocess_receipt(np.array([]))


if __name__ == "__main__":
    unittest.main()
