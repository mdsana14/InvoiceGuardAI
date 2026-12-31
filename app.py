
import streamlit as st
import fitz
import os
import json
from decimal import Decimal, InvalidOperation
from dotenv import load_dotenv
from google import genai
from google.genai import types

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

# Initialize session storage
if "processed_invoices" not in st.session_state:
    st.session_state["processed_invoices"] = set()

uploaded_files = st.file_uploader(
    "Upload invoices",
    type=["pdf", "png", "jpg", "jpeg"],
    accept_multiple_files=True
)


# -----------------------------------------
# 1. GEMINI AI INVOICE EXTRACTION
# -----------------------------------------

def extract_invoice_details(invoice_text):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            api_key = None
        
    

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
        config={"response_mime_type": "application/json"}
    )

    return json.loads(response.text)

def extract_invoice_from_image(image_parts):

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("Gemini API key not found in .env file.")

    client = genai.Client(api_key=api_key)

    prompt = """
    You are an invoice data extraction assistant.

    Read the provided invoice image or scanned document.

    Return ONLY valid JSON with this structure:

    {
        "vendor_name": null,
        "invoice_number": null,
        "invoice_date": null,
        "due_date": null,
        "customer_name": null,
        "currency": null,
        "line_items": [
            {
                "description": null,
                "quantity": null,
                "unit_price": null,
                "amount": null
            }
        ],
        "subtotal": null,
        "tax": null,
        "total": null,
        "missing_fields": []
    }

    Rules:
    - Do not guess missing information.
    - Use null for unavailable values.
    - Keep amounts and quantities as numbers.
    - Use an empty list if no line items are found.
    - Mention important missing fields in missing_fields.
    - Extract only information visible in the document.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[prompt] + image_parts,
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
        number = Decimal(str(value))

        if not number.is_finite():
            return None

        return number

    except (InvalidOperation, ValueError, TypeError):
        return None


def convert_amount(value):

    if value is None or str(value).strip() == "":
        return None

    number = to_decimal(value)

    if number is None:
        return value

    return float(number)


# -----------------------------------------
# 3. INVOICE VERIFICATION
# -----------------------------------------

def verify_invoice(data):

    issues = []

    required_fields = [
        "vendor_name",
        "invoice_number",
        "invoice_date",
        "total"
    ]

    for field in required_fields:

        if not data.get(field):
            issues.append(f"Missing required field: {field}")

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

        issues.append(
            "No valid line items available for subtotal verification."
        )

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

def get_invoice_key(data):

    vendor = str(
        data.get("vendor_name") or ""
    ).strip().lower()

    invoice_number = str(
        data.get("invoice_number") or ""
    ).strip().lower()

    if not vendor or not invoice_number:
        return None

    return (vendor, invoice_number)


def check_duplicate(data):

    invoice_key = get_invoice_key(data)

    if invoice_key is None:
        return False

    processed = st.session_state["processed_invoices"]

    if invoice_key in processed:
        return True

    processed.add(invoice_key)

    return False


# -----------------------------------------
# 5. HUMAN REVIEW AND EDITING
# -----------------------------------------

def edit_invoice_details(data):

    st.divider()
    st.header("Human Review and Edit")
    st.write(
        "Review the extracted information. "
        "Correct any mistakes before continuing."
    )

    with st.form("invoice_edit_form"):

        st.subheader("Basic Information")

        col1, col2 = st.columns(2)

        with col1:

            vendor_name = st.text_input(
                "Vendor Name",
                value=str(data.get("vendor_name") or "")
            )

            invoice_number = st.text_input(
                "Invoice Number",
                value=str(data.get("invoice_number") or "")
            )

            invoice_date = st.text_input(
                "Invoice Date",
                value=str(data.get("invoice_date") or "")
            )

        with col2:

            customer_name = st.text_input(
                "Customer Name",
                value=str(data.get("customer_name") or "")
            )

            due_date = st.text_input(
                "Due Date",
                value=str(data.get("due_date") or "")
            )

            currency = st.text_input(
                "Currency",
                value=str(data.get("currency") or "")
            )

        st.subheader("Invoice Amounts")

        amount1, amount2, amount3 = st.columns(3)

        with amount1:

            subtotal = st.text_input(
                "Subtotal",
                value=str(data.get("subtotal") or "")
            )

        with amount2:
            tax = st.text_input(
                "Tax",
                value=(
                    str(data.get("tax"))
                    if data.get("tax") is not None
                    else ""
                )
            )   

        with amount3:

            total = st.text_input(
                "Total",
                value=str(data.get("total") or "")
            )

        st.subheader("Edit Line Items")

        items = data.get("line_items") or []

        if items:

            edited_items = st.data_editor(
                items,
                num_rows="dynamic",
                use_container_width=True,
                key="invoice_line_items_editor"
            )

        else:

            edited_items = []

            st.info(
                "No line items were extracted. "
                "Line-item editing is unavailable."
            )

        save_button = st.form_submit_button(
            "Save Changes and Recheck Invoice",
            type="primary"
        )

    if save_button:

        old_key = get_invoice_key(data)

        # Update the extracted information
        data["vendor_name"] = vendor_name.strip() or None
        data["invoice_number"] = invoice_number.strip() or None
        data["invoice_date"] = invoice_date.strip() or None
        data["customer_name"] = customer_name.strip() or None
        data["due_date"] = due_date.strip() or None
        data["currency"] = currency.strip() or None

        data["subtotal"] = convert_amount(subtotal)
        data["tax"] = convert_amount(tax)
        data["total"] = convert_amount(total)
        

        if items:
            if hasattr(edited_items, "to_dict"):
                data["line_items"] = edited_items.to_dict(
                    orient="records"
                )
            else:
                data["line_items"] = edited_items

        # Update missing field information
        data["missing_fields"] = [
            field
            for field in [
                "vendor_name",
                "invoice_number",
                "invoice_date",
                "total"
            ]
            if not data.get(field)
        ]

        # Recheck duplicate status if the invoice identity changed
        new_key = get_invoice_key(data)

        if new_key != old_key:

            processed = st.session_state["processed_invoices"]

            if old_key is not None:
                processed.discard(old_key)

            if new_key is None:

                st.session_state["is_duplicate"] = False

            elif new_key in processed:

                st.session_state["is_duplicate"] = True

            else:

                processed.add(new_key)
                st.session_state["is_duplicate"] = False

        st.session_state["invoice_data"] = data
        st.session_state["review_saved"] = True

        st.rerun()




# -----------------------------------------
# 6. MULTIPLE PDF AND IMAGE UPLOAD
# -----------------------------------------

if uploaded_files:

    st.success(
        f"{len(uploaded_files)} invoice(s) uploaded successfully."
    )

    # Process all uploaded invoices
    if st.button(
        "Extract and Verify All Invoices",
        type="primary"
    ):

        st.session_state.pop("batch_invoices", None)
        st.session_state.pop("invoice_data", None)
        st.session_state.pop("is_duplicate", None)
        st.session_state.pop("review_saved", None)

        results = []

        for file_index, uploaded_file in enumerate(uploaded_files):

            st.write(f"Processing: {uploaded_file.name}")

            try:

                image_parts = []
                extracted_text = ""

                file_bytes = uploaded_file.getvalue()
                file_name = uploaded_file.name.lower()

                if file_name.endswith(".pdf"):

                    pdf_document = fitz.open(
                        stream=file_bytes,
                        filetype="pdf"
                    )

                    for page in pdf_document:

                        extracted_text += page.get_text() + "\n"

                    if not extracted_text.strip():

                        st.info(
                            f"Scanned PDF detected: {uploaded_file.name}"
                        )

                        for page in pdf_document:

                            pixmap = page.get_pixmap(
                                dpi=150,
                                alpha=False
                            )

                            image_bytes = pixmap.tobytes("png")

                            image_parts.append(
                                types.Part.from_bytes(
                                    data=image_bytes,
                                    mime_type="image/png"
                                )
                            )

                            if len(image_parts) >= 5:
                                break

                    pdf_document.close()

                else:

                    mime_type = (
                        "image/png"
                        if file_name.endswith(".png")
                        else "image/jpeg"
                    )

                    image_parts.append(
                        types.Part.from_bytes(
                            data=file_bytes,
                            mime_type=mime_type
                        )
                    )

                # Gemini extraction
                if extracted_text.strip():

                    invoice_data = extract_invoice_details(
                        extracted_text
                    )

                else:

                    invoice_data = extract_invoice_from_image(
                        image_parts
                    )

                # Duplicate detection
                is_duplicate = check_duplicate(invoice_data)

                results.append({
                    "filename": uploaded_file.name,
                    "data": invoice_data,
                    "is_duplicate": is_duplicate,
                    "error": None
                })

            except Exception as error:

                results.append({
                    "filename": uploaded_file.name,
                    "data": None,
                    "is_duplicate": False,
                    "error": str(error)
                })

        st.session_state["batch_invoices"] = results

        st.rerun()

    # Display batch results
    if "batch_invoices" in st.session_state:

        results = st.session_state["batch_invoices"]

        st.divider()
        st.header("Batch Processing Results")

        successful = sum(
            1 for item in results
            if item["data"] is not None
        )

        failed = len(results) - successful

        col1, col2, col3 = st.columns(3)

        col1.metric("Total Invoices", len(results))
        col2.metric("Successfully Processed", successful)
        col3.metric("Failed", failed)

        # Summary table
        summary = []

        for index, item in enumerate(results):

            if item["data"] is None:

                summary.append({
                    "Invoice": item["filename"],
                    "Vendor": "Processing failed",
                    "Invoice Number": "-",
                    "Total": "-",
                    "Status": "Processing Error"
                })

            else:

                data = item["data"]
                verification = verify_invoice(data)

                if item["is_duplicate"]:
                    status = "Possible Duplicate"

                elif verification["passed"]:
                    status = "Ready for Human Review"

                else:
                    status = "Needs Human Review"

                summary.append({
                    "Invoice": item["filename"],
                    "Vendor": data.get("vendor_name") or "Not found",
                    "Invoice Number": data.get("invoice_number") or "Not found",
                    "Total": data.get("total"),
                    "Status": status
                })

        st.dataframe(
            summary,
            use_container_width=True
        )

        # Select one invoice for detailed review
        st.divider()
        st.header("Review Individual Invoice")

        successful_items = [
            item for item in results
            if item["data"] is not None
        ]

        if successful_items:

            selected_label = st.selectbox(
                "Select an invoice to review",
                [
                    f"{index + 1}. {item['filename']}"
                    for index, item in enumerate(successful_items)
                ]
            )

            selected_index = [
                f"{index + 1}. {item['filename']}"
                for index, item in enumerate(successful_items)
            ].index(selected_label)

            selected_item = successful_items[selected_index]

            data = selected_item["data"]
            is_duplicate = selected_item["is_duplicate"]

            st.subheader(selected_item["filename"])

            verification = verify_invoice(data)

            if is_duplicate:

                st.error("Possible Duplicate Invoice Detected!")

                st.warning(
                    "An invoice with the same vendor name "
                    "and invoice number was already processed."
                )

            elif verification["passed"]:

                st.success("All basic verification checks passed.")

            else:

                st.error("Verification issues found.")

            if verification["passed"] and not is_duplicate:

                st.subheader("Ready for Human Review")

            else:

                st.subheader("Needs Human Review")

            for issue in verification["issues"]:
                st.warning(issue)

            # Human editing
            edit_invoice_details(data)

            # Current invoice details
            st.divider()
            st.header("Current Invoice Details")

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

                st.dataframe(
                    items,
                    use_container_width=True
                )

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

                st.success(
                    "No required fields are currently missing."
                )

            if st.session_state.get("review_saved", False):

                st.success(
                    "Your corrections have been saved and "
                    "the invoice has been checked again."
                )

            st.info(
                "AI extraction is not proof of correctness. "
                "Please verify the invoice before making "
                "any payment decision."
            )

        else:

            st.warning("No invoices were successfully processed.")

        # Display processing errors
        for item in results:

            if item["error"]:

                st.error(
                    f"{item['filename']}: {item['error']}"
                )

else:

    st.info("Please upload one or more invoice files to begin.")
