
# InvoiceGuard AI

AI-powered invoice extraction, verification, and batch processing application.

## 1. Problem Statement

Manual invoice processing requires employees to read invoices and enter details manually. This can lead to data-entry mistakes, incorrect calculations, missing information, and duplicate invoice processing.

## 2. Solution

InvoiceGuard AI uses Gemini AI to extract important information from invoices and Python-based verification checks to identify possible errors.

It allows users to upload multiple invoices, review extracted information, correct mistakes, and identify invoices that require human attention.

## 3. Features

- Upload PDF, JPG, and PNG invoices.
- Process multiple invoices in one batch.
- Extract invoice information using Gemini AI.
- Extract information from normal and scanned PDFs.
- Extract vendor name, invoice number, dates, customer name, currency, line items, subtotal, tax, and total.
- Verify line-item calculations.
- Check subtotal and tax against the invoice total.
- Identify missing required information.
- Detect possible duplicate invoices within the current application session.
- Allow users to edit extracted invoice information.
- Recheck invoices after human corrections.
- Display individual invoice results and batch processing summaries.

## 4. Technologies Used

- Python
- Streamlit
- Google Gemini API
- PyMuPDF
- Pandas
- python-dotenv
- Git and GitHub

## 5. Application Workflow

1. User uploads one or multiple invoice files.
2. The application reads PDF text or converts scanned PDF pages into images.
3. Gemini AI extracts invoice information.
4. Python verification functions check required fields and calculations.
5. The application checks for possible duplicates.
6. Results are displayed separately for each invoice.
7. A human can review and correct extracted information.
8. Verification runs again after corrections.

## 6. Installation and Setup

Clone the repository:

```bash
git clone https://github.com/mdsana14/InvoiceGuardAI.git
cd InvoiceGuardAI
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project folder and add:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder with your own Gemini API key.

## 7. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser.

## 8. Important Assumptions

- The uploaded document is expected to be an invoice.
- Gemini extracts only information it can identify from the document.
- Missing information should not be guessed.
- A missing invoice date, vendor name, invoice number, or total requires attention.
- Due date is optional in the current verification logic.
- A possible duplicate is identified using vendor name and invoice number.
- Duplicate records are maintained only during the current application session.
- Scanned PDFs are processed using image understanding, with a maximum of five pages processed per scanned PDF.
- AI extraction results must be checked by a human.

## 9. Limitations

- AI extraction may occasionally be incorrect.
- Poor image quality can affect extraction accuracy.
- Duplicate records are not permanently stored.
- Duplicate matching currently uses vendor name and invoice number.
- The application performs basic arithmetic checks, not complete accounting or tax compliance verification.
- The application does not approve or initiate payments.
- Large or complex invoices may require manual review.

## 10. Safety

InvoiceGuard AI is a decision-support tool. It does not automatically approve invoices or authorize payments. Final decisions must be made by an authorized human reviewer.

## 11. Project Status

Core invoice extraction, verification, human review, and batch processing features have been implemented and tested with sample PDF and image invoices.
