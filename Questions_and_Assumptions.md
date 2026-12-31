
Questions and Assumptions
1. Questions Considered During Development
Q1. What information should be extracted from an invoice?
The application extracts:
	Vendor name
	Invoice number
	Invoice date
	Due date
	Customer name
	Currency
	Line-item descriptions
	Quantity
	Unit price
	Line-item amount
	Subtotal
	Tax
	Total
Q2. How should missing information be handled?
Missing information should not be guessed by AI. The application displays unavailable fields and flags missing required information for human review.
Q3. How can incorrect calculations be identified?
Python Decimal-based calculations are used to check:
	Quantity multiplied by unit price against line-item amount.
	Sum of line-item amounts against subtotal.
	Subtotal plus tax against total.
A tolerance of 0.01 is used for these comparisons.
Q4. How can duplicate invoices be identified?
The application compares the vendor name and invoice number of processed invoices. A matching combination is flagged as a possible duplicate.
Q5. Should AI automatically approve an invoice?
No. AI extraction is not proof of correctness. The application provides verification results and keeps final decisions with a human reviewer.
Q6. How should scanned invoices be processed?
Scanned PDFs are converted into page images using PyMuPDF. JPG and PNG files are also supported. Gemini image understanding is used to extract their information.
Q7. What happens when an invoice contains incorrect extracted values?
The human reviewer can edit the extracted fields and line items. The application then runs its verification checks again.
2. Assumptions
1. Uploaded documents are intended to be invoices.
2. Invoice details may appear in different layouts.
3. Some invoices may contain missing or unclear information.
4. Currency values are extracted as displayed and are not converted.
5. Due date is optional in the current verification logic.
6. Vendor name and invoice number are used together for duplicate detection.
7. Duplicate history is maintained only during the current session.
8. Scanned PDF processing is limited to five pages per document.
9. Gemini API availability and response quality affect extraction.
10. Human review is necessary before any payment decision.
3. Future Improvements
	Permanent duplicate detection using a database.
	Better duplicate matching when vendor names have spelling variations.
	Support for larger multi-page invoices.
	Export verification reports.
	Improved extraction confidence indicators.
	More advanced accounting and tax validation.
	User authentication and role-based access.


