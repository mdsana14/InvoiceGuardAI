
import streamlit as st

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
    type=["pdf", "png", "jpg", "jpeg"],
    help="Upload an invoice in PDF or image format."
)

if uploaded_file is not None:
    st.success(f"File uploaded successfully: {uploaded_file.name}")

    st.info(
        "Your invoice is ready for processing. "
        "AI extraction and verification will be added next."
    )
else:
    st.caption("Supported formats: PDF, PNG, JPG and JPEG")
