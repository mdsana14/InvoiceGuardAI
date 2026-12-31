import streamlit as st
import fitz

st.set_page_config(
    page_title="InvoiceGuard AI",
    page_icon="🧾",
    layout="wide"
)

st.title("🧾 InvoiceGuard AI")
st.subheader("AI-Powered Invoice Extraction and Verification")

st.write(
    "Upload an invoice to extract important details "
    "and check whether it needs human review."
)

st.divider()

st.header("Upload Invoice")

uploaded_file = st.file_uploader(
    "Choose an invoice file",
    type=["pdf", "png", "jpg", "jpeg"]
)

if uploaded_file is not None:

    st.success(f"Uploaded successfully: {uploaded_file.name}")

    if uploaded_file.name.lower().endswith(".pdf"):

        pdf_document = fitz.open(
            stream=uploaded_file.getvalue(),
            filetype="pdf"
        )

        extracted_text = ""

        for page_number, page in enumerate(pdf_document):
            extracted_text += page.get_text() + "\n"

        pdf_document.close()

        st.subheader("Extracted Invoice Text")

        if extracted_text.strip():
            st.text_area(
                "PDF Content",
                extracted_text,
                height=300
            )
            st.success("PDF text extraction completed.")
        else:
            st.warning(
                "No readable text found. This may be a scanned PDF. "
                "It needs OCR or AI image processing."
            )

    else:
        st.info(
            "Image uploaded successfully. "
            "Image text extraction will be added next."
        )

else:
    st.caption("Supported formats: PDF, PNG, JPG and JPEG")