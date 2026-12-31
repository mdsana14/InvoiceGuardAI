
import streamlit as st
import fitz
import os
import json
from dotenv import load_dotenv
from google import genai

# Load API key
load_dotenv()

st.set_page_config(
    page_title="InvoiceGuard AI",
    page_icon="🧾",
    layout="wide"
)

st.title("🧾 InvoiceGuard AI")
st.subheader("AI-Powered Invoice Extraction and Verification")

st.write(
    "Upload an invoice to extract important details "
    "and identify information that needs human review."
)

st.divider()

uploaded_file = st.file_uploader(
    "Upload an invoice",
    type=["pdf", "png", "jpg", "jpeg"]
)

def extract_invoice_details(invoice_text):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("Gemini API key not found in .env file.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
    You are an invoice data extraction assistant.

    Read the invoice text below and extract the information.

    Return ONLY valid JSON with this structure:

    {{
        "vendor_name": "",
        "invoice_number": "",
        "invoice_date": "",
        "due_date": "",
        "customer_name": "",
        "currency": "",
        "line_items": [
            {{
                "description": "",
                "quantity": 0,
                "unit_price": 0,
                "amount": 0
            }}
        ],
        "subtotal": 0,
        "tax": 0,
        "total": 0,
        "missing_fields": []
    }}

    Rules:
    - Do not guess missing information.
    - Use null for unavailable values.
    - Keep amounts as numbers, not strings.
    - Use an empty list if no line items are found.
    - Mention important missing fields in missing_fields.
    - Extract only information supported by the invoice.

    Invoice text:
    {invoice_text}
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )

    return json.loads(response.text)

from decimal import Decimal, InvalidOperation

def to_decimal(value):
    """Safely convert an invoice value into Decimal."""
    if value is None or value == "":
        return None

    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def verify_invoice(data):
    """Independently check extracted invoice information."""

    issues = []

    # 1. Check required fields
    required_fields = [
        "vendor_name",
        "invoice_number",
        "invoice_date",
        "total"
    ]

    for field in required_fields:
        if not data.get(field):
            issues.append(f"Missing required field: {field}")

    # 2. Check line-item calculations
    items = data.get("line_items") or []
    item_amounts = []

    for index, item in enumerate(items, start=1):
        quantity = to_decimal(item.get("quantity"))
        unit_price = to_decimal(item.get("unit_price"))
        amount = to_decimal(item.get("amount"))

        if quantity is None or unit_price is None or amount is None:
            issues.append(
                f"Line item {index}: Missing or invalid numerical values."
            )
            continue

        expected_amount = quantity * unit_price

        if abs(expected_amount - amount) > Decimal("0.01"):
            issues.append(
                f"Line item {index}: Quantity × unit price "
                f"does not match the amount."
            )

        item_amounts.append(amount)

    # 3. Check subtotal against line items
    subtotal = to_decimal(data.get("subtotal"))

    if subtotal is None:
        issues.append("Subtotal is missing or invalid.")
    elif item_amounts:
        calculated_subtotal = sum(item_amounts, Decimal("0"))

        if abs(calculated_subtotal - subtotal) > Decimal("0.01"):
            issues.append(
                "Subtotal does not match the sum of line-item amounts."
            )
    elif not items:
        issues.append("No line items available for subtotal verification.")

    # 4. Check tax and total
    tax = to_decimal(data.get("tax"))
    total = to_decimal(data.get("total"))

    if tax is None:
        issues.append("Tax is missing or invalid.")

    if total is None:
        issues.append("Total is missing or invalid.")

    if subtotal is not None and tax is not None and total is not None:
        calculated_total = subtotal + tax

        if abs(calculated_total - total) > Decimal("0.01"):
            issues.append(
                "Subtotal plus tax does not match the invoice total."
            )

    return {
        "passed": len(issues) == 0,
        "issues": issues
    }



if uploaded_file is not None:

    st.success(f"Uploaded: {uploaded_file.name}")

    if uploaded_file.name.lower().endswith(".pdf"):

        pdf_document = fitz.open(
            stream=uploaded_file.getvalue(),
            filetype="pdf"
        )

        extracted_text = ""

        for page in pdf_document:
            extracted_text += page.get_text() + "\n"

        pdf_document.close()

        if extracted_text.strip():

            with st.expander("View extracted PDF text"):
                st.text(extracted_text)

            if st.button("Extract Invoice Details", type="primary"):

                with st.spinner("Gemini AI is analyzing your invoice..."):

                    try:
                        invoice_data = extract_invoice_details(
                            extracted_text
                        )

                        st.session_state["invoice_data"] = invoice_data

                    except Exception as error:
                        st.error(f"Extraction failed: {error}")

            if "invoice_data" in st.session_state:

                data = st.session_state["invoice_data"]
                                # Verify invoice independently using Python
                verification = verify_invoice(data)

                st.divider()
                st.header("Invoice Verification")

                if verification["passed"]:
                    st.success("All basic verification checks passed.")
                    st.subheader("Ready for Human Review")
                else:
                    st.error("Verification issues found.")
                    st.subheader("Needs Human Review")

                    for issue in verification["issues"]:
                        st.warning(issue)

                st.divider()
                st.header("Extracted Invoice Details")

                col1, col2 = st.columns(2)

                with col1:
                    st.write("**Vendor Name**")
                    st.write(data.get("vendor_name") or "Not found")

                    st.write("**Invoice Number**")
                    st.write(data.get("invoice_number") or "Not found")

                    st.write("**Invoice Date**")
                    st.write(data.get("invoice_date") or "Not found")

                with col2:
                    st.write("**Customer Name**")
                    st.write(data.get("customer_name") or "Not found")

                    st.write("**Due Date**")
                    st.write(data.get("due_date") or "Not found")

                    st.write("**Currency**")
                    st.write(data.get("currency") or "Not found")

                st.subheader("Line Items")

                items = data.get("line_items") or []

                if items:
                    st.dataframe(items, use_container_width=True)
                else:
                    st.info("No line items were extracted.")

                st.subheader("Invoice Amounts")

                a, b, c = st.columns(3)

                a.metric("Subtotal", str(data.get("subtotal")))
                b.metric("Tax", str(data.get("tax")))
                c.metric("Total", str(data.get("total")))

                st.subheader("Missing Information")

                missing = data.get("missing_fields") or []

                if missing:
                    st.warning(", ".join(missing))
                else:
                    st.success("No missing fields reported by AI.")

                st.info(
                    "AI extraction is not proof of correctness. "
                    "Please verify the invoice before making any payment decision."
                )

        else:
            st.warning(
                "No readable text found. This may be a scanned PDF. "
                "Image processing will be added separately."
            )

    else:
        st.warning(
            "Image uploaded successfully. "
            "Image-based invoice extraction will be added separately."
        )
