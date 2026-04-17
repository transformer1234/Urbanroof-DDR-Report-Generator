import streamlit as st
import tempfile
import os
from extractor import extract_pages, pages_to_full_text
from llm_processor import generate_ddr
from report_builder import build_report

st.set_page_config(page_title="DDR Report Generator", layout="centered")
st.title("DDR Report Generator")
st.caption("Upload an Inspection Report and a Thermal Report to generate a structured DDR.")

col1, col2 = st.columns(2)
with col1:
    inspection_file = st.file_uploader("Inspection Report (PDF)", type="pdf")
with col2:
    thermal_file = st.file_uploader("Thermal Report (PDF)", type="pdf")

if st.button("Generate DDR", disabled=not (inspection_file and thermal_file)):
    with st.spinner("Extracting documents..."):
        # save uploads to temp files
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f1:
            f1.write(inspection_file.read())
            insp_path = f1.name

        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as f2:
            f2.write(thermal_file.read())
            therm_path = f2.name

        insp_pages = extract_pages(insp_path)
        therm_pages = extract_pages(therm_path)

        insp_text = pages_to_full_text(insp_pages)
        therm_text = pages_to_full_text(therm_pages)

    with st.spinner("Generating DDR with AI..."):
        ddr = generate_ddr(insp_text, therm_text)

    with st.spinner("Building report..."):
        html_report = build_report(ddr, insp_pages, therm_pages)

    # cleanup temp files
    os.unlink(insp_path)
    os.unlink(therm_path)

    st.success("Report generated!")

    st.download_button(
        label="Download DDR (HTML)",
        data=html_report,
        file_name="DDR_Report.html",
        mime="text/html"
    )

    with st.expander("Preview report structure (JSON)"):
        st.json(ddr)