import sqlite3
from typing import Dict, List
import pandas as pd

from src.parser import ParsedReceipt


class LedgerReconciler:
    def __init__(self, db_path: str = ":memory:"):
        self.conn = sqlite3.connect(db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ledger_entries (
                invoice_id TEXT PRIMARY KEY,
                entry_date TEXT,
                amount REAL NOT NULL
            )
            """
        )
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS scanned_receipts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id TEXT,
                receipt_date TEXT,
                amount REAL
            )
            """
        )
        self.conn.commit()

    def load_ledger_csv(self, csv_path: str) -> int:
        df = pd.read_csv(csv_path)
        rows = [
            (str(r["invoice_id"]).strip(), str(r["date"]).strip(), float(r["amount"]))
            for _, r in df.iterrows()
        ]
        self.conn.executemany(
            "INSERT OR REPLACE INTO ledger_entries (invoice_id, entry_date, amount) VALUES (?, ?, ?)",
            rows,
        )
        self.conn.commit()
        return len(rows)

    def add_receipt(self, receipt: ParsedReceipt) -> None:
        self.conn.execute(
            "INSERT INTO scanned_receipts (invoice_id, receipt_date, amount) VALUES (?, ?, ?)",
            (receipt.invoice_id, receipt.receipt_date, receipt.total_amount),
        )
        self.conn.commit()

    def reconcile(self, tolerance: float = 0.05) -> Dict[str, List[dict]]:
        cur = self.conn.cursor()
        ledger = {
            row[0]: {"date": row[1], "amount": row[2]}
            for row in cur.execute("SELECT invoice_id, entry_date, amount FROM ledger_entries")
        }
        receipts = cur.execute(
            "SELECT invoice_id, receipt_date, amount FROM scanned_receipts"
        ).fetchall()

        matched, mismatched, missing_in_ledger = [], [], []
        seen_ids = set()

        for inv_id, r_date, r_amount in receipts:
            if not inv_id or inv_id not in ledger:
                missing_in_ledger.append(
                    {"invoice_id": inv_id, "receipt_date": r_date, "receipt_amount": r_amount}
                )
                continue

            seen_ids.add(inv_id)
            expected = ledger[inv_id]["amount"]
            if r_amount is not None and abs(r_amount - expected) <= tolerance:
                matched.append({"invoice_id": inv_id, "amount": expected})
            else:
                mismatched.append(
                    {
                        "invoice_id": inv_id,
                        "ledger_amount": expected,
                        "receipt_amount": r_amount,
                        "diff": None if r_amount is None else round(r_amount - expected, 2),
                    }
                )

        missing_receipts = [
            {"invoice_id": inv_id, "ledger_amount": info["amount"]}
            for inv_id, info in ledger.items()
            if inv_id not in seen_ids
        ]

        return {
            "matched": matched,
            "mismatched": mismatched,
            "missing_in_ledger": missing_in_ledger,
            "missing_receipts": missing_receipts,
        }

    def close(self) -> None:
        self.conn.close()
