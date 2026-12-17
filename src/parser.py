import re
from dataclasses import dataclass
from typing import Optional

INVOICE_RE = re.compile(r'(?:INV|REC|BILL)[#:\s-]*([A-Z0-9-]+)', re.IGNORECASE)
@dataclass
class ParsedReceipt:
    invoice_id: Optional[str]
    receipt_date: Optional[str]
    total_amount: Optional[float]
    raw_text: str
