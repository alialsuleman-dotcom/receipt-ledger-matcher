from dataclasses import dataclass
import re
from typing import Optional

INVOICE_RE = re.compile(r"\b((?:INV|REC|BILL)-[A-Z0-9-]+)\b", re.IGNORECASE)
DATE_RE = re.compile(r"(\d{4}[-/]\d{2}[-/]\d{2})")
TOTAL_RE = re.compile(
    r"(?:TOTAL|NET\s+DUE|AMOUNT|GRAND\s+TOTAL)[^\d]{0,12}(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)",
    re.IGNORECASE,
)


@dataclass
class ParsedReceipt:
    invoice_id: Optional[str]
    receipt_date: Optional[str]
    total_amount: Optional[float]
    raw_text: str


def parse_receipt_text(raw_text: str) -> ParsedReceipt:
    inv_match = INVOICE_RE.search(raw_text)
    date_match = DATE_RE.search(raw_text)
    total_matches = TOTAL_RE.findall(raw_text)

    invoice_id = inv_match.group(1).upper().strip() if inv_match else None
    receipt_date = date_match.group(1).replace("/", "-") if date_match else None

    # Take the last matching total line because receipts often list Subtotal before Grand Total.
    total_amount = None
    if total_matches:
        cleaned = total_matches[-1].replace(",", "")
        try:
            total_amount = float(cleaned)
        except ValueError:
            total_amount = None

    return ParsedReceipt(
        invoice_id=invoice_id,
        receipt_date=receipt_date,
        total_amount=total_amount,
        raw_text=raw_text,
    )
