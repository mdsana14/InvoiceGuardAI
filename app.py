
import streamlit as st
import fitz
import os
import json
from decimal import Decimal, InvalidOperation
from dotenv import load_dotenv
from google import genai

# Load API key from .env
load_dotenv()

# Page configuration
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

# Initialize session storage
if "processed_invoices" not in st.session_state:
    st.session_state["processed_invoices"] = set()

uploaded_file = st.file_uploader(
    "Upload an invoice",
    type=["pdf", "png", "jpg", "jpeg"]
)


# -----------------------------------------
# 1. GEMINI AI INVOICE EXTRACTION
# -----------------------------------------

def extract_invoice_details(invoice_text):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("Gemini API key not found in .env file.")

    client = genai.Client(api_key=api_key)

    prompt = f"""
    You are an invoice data extraction assistant.

    Read the invoice text and extract the information.

    Return ONLY valid JSON with this structure:

    {{
        "vendor_name": null,
        "invoice_number": null,
        "invoice_date": null,
        "due_date": null,
        "customer_name": null,
        "currency": null,
        "line_items": [
            {{
                "description": null,
                "quantity": null,
                "unit_price": null,
                "amount": null
            }}
        ],
        "subtotal": null,
        "tax": null,
        "total": null,
        "missing_fields": []
    }}

    Rules:
    - Do not guess missing information.
    - Use null for unavailable values.
    - Keep amounts and quantities as numbers.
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


# -----------------------------------------
# 2. NUMBER CONVERSION
# -----------------------------------------

def to_decimal(value):

    if value is None or value == "":
        return None

    try:
        return Decimal(str(value))

    except (InvalidOperation, ValueError, TypeError):
        return None


# -----------------------------------------
# 3. INVOICE VERIFICATION
# -----------------------------------------

def verify_invoice(data):

    issues = []

    # Check required fields
    required_fields = [
        "vendor_name",
        "invoice_number",
        "invoice_date",
        "total"
    ]

    for field in required_fields:

        if not data.get(field):
            issues.append(f"Missing required field: {field}")

    # Check line-item calculations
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
                f"Line item {index}: Quantity multiplied by "
                "unit price does not match the amount."
            )

        item_amounts.append(amount)

    # Check subtotal
    subtotal = to_decimal(data.get("subtotal"))

    if subtotal is None:

        issues.append("Subtotal is missing or invalid.")

    elif item_amounts:

        calculated_subtotal = sum(item_amounts, Decimal("0"))

        if abs(calculated_subtotal - subtotal) > Decimal("0.01"):

            issues.append(
                "Subtotal does not match the sum of line-item amounts."
            )

    else:

        issues.append("No valid line items available for subtotal verification.")

    # Check tax and total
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


# -----------------------------------------
# 4. DUPLICATE INVOICE DETECTION
# -----------------------------------------

def check_duplicate(data):

    vendor = str(
        data.get("vendor_name") or ""
    ).strip().lower()

    invoice_number = str(
        data.get("invoice_number") or ""
    ).strip().lower()

    # Cannot reliably check duplicates without both fields
    if not vendor or not invoice_number:
        return False

    invoice_key = (vendor, invoice_number)

    processed = st.session_state["processed_invoices"]

    if invoice_key in processed:
        return True

    processed.add(invoice_key)

    return False


# -----------------------------------------
# 5. PDF UPLOAD AND TEXT EXTRACTION
# -----------------------------------------

if uploaded_file is not None:

    st.success(f"Uploaded: {uploaded_file.name}")

    if uploaded_file.name.lower().endswith(".pdf"):

        try:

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

                # AI extraction button
                if st.button(
                    "Extract Invoice Details",
                    type="primary"
                ):

                    with st.spinner(
                        "Gemini AI is analyzing your invoice..."
                    ):

                        try:

                            invoice_data = extract_invoice_details(
                                extracted_text
                            )

                            # Store the new result
                            st.session_state["invoice_data"] = invoice_data

                            # Check duplicate status
                            is_duplicate = check_duplicate(invoice_data)

                            st.session_state["is_duplicate"] = is_duplicate

                        except Exception as error:

                            st.error(f"Extraction failed: {error}")

                # Display results
                if "invoice_data" in st.session_state:

                    data = st.session_state["invoice_data"]

                    is_duplicate = st.session_state.get(
                        "is_duplicate", False
                    )

                    # Run independent verification
                    verification = verify_invoice(data)

                    # ---------------------------------
                    # VERIFICATION RESULTS
                    # ---------------------------------

                    st.divider()
                    st.header("Invoice Verification")

                    if is_duplicate:

                        st.error("Possible Duplicate Invoice Detected!")

                        st.warning(
                            "An invoice with the same vendor name "
                            "and invoice number was already processed."
                        )

                    elif verification["passed"]:

                        st.success(
                            "All basic verification checks passed."
                        )

                    else:

                        st.error("Verification issues found.")

                    if verification["passed"] and not is_duplicate:

                        st.subheader("Ready for Human Review")

                    else:

                        st.subheader("Needs Human Review")

                    # Display verification issues
                    if verification["issues"]:

                        for issue in verification["issues"]:
                            st.warning(issue)

                    # ---------------------------------
                    # EXTRACTED INVOICE DETAILS
                    # ---------------------------------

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

                    # Line items
                    st.subheader("Line Items")

                    items = data.get("line_items") or []

                    if items:

                        st.dataframe(
                            items,
                            use_container_width=True
                        )

                    else:

                        st.info("No line items were extracted.")

                    # Invoice amounts
                    st.subheader("Invoice Amounts")

                    a, b, c = st.columns(3)

                    a.metric(
                        "Subtotal",
                        str(data.get("subtotal"))
                    )

                    b.metric(
                        "Tax",
                        str(data.get("tax"))
                    )

                    c.metric(
                        "Total",
                        str(data.get("total"))
                    )

                    # Missing information
                    st.subheader("Missing Information")

                    missing = data.get("missing_fields") or []

                    if missing:

                        st.warning(", ".join(missing))

                    else:

                        st.success(
                            "No missing fields reported by AI."
                        )

                    st.info(
                        "AI extraction is not proof of correctness. "
                        "Please verify the invoice before making any "
                        "payment decision."
                    )

            else:

                st.warning(
                    "No readable text found. This may be a scanned PDF. "
                    "Image processing will be added separately."
                )

        except Exception as error:

            st.error(f"Unable to read PDF: {error}")

    else:

        st.warning(
            "Image uploaded successfully. "
            "Image-based invoice extraction will be added separately."
        )
