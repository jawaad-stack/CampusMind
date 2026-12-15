"""Module 2: Smart Document Reader using real Tesseract OCR and PyMuPDF."""

from pathlib import Path

import pandas as pd
import streamlit as st

from services.document_service import (
    delete_saved_document,
    get_saved_documents,
    parse_academic_text,
    save_document_and_info,
)
from services.ocr_service import extract_document_content
from services.ui_helpers import render_page_header


SAMPLE_DOCS_DIR = Path(__file__).resolve().parent.parent / "assets" / "sample_documents"
INFO_TYPES = [
    "Assignment",
    "Examination",
    "Attendance",
    "Marks / Grade",
    "University Notice",
    "Announcement",
]


def _get_sample_document_paths():
    """Return sorted sample image and PDF files in assets/sample_documents."""
    if not SAMPLE_DOCS_DIR.exists():
        return []
    return sorted(
        p for p in SAMPLE_DOCS_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf"}
    )


def render_document_reader_page():
    """Render the Smart Document Reader page with upload, OCR, editing, and SQLite saving."""
    render_page_header(
        "Smart Document Reader (OCR)",
        "Upload JPG/PNG images or PDF documents to extract real text using Tesseract OCR and PyMuPDF.",
    )

    tab_scan, tab_saved = st.tabs(["Scan & Analyze Document", "Saved Documents"])

    with tab_scan:
        col_src1, col_src2 = st.columns([1.4, 1])
        with col_src1:
            uploaded_file = st.file_uploader(
                "Upload a university notice, assignment sheet, or scanned PDF",
                type=["jpg", "jpeg", "png", "pdf"],
                help="Supported formats: JPG, JPEG, PNG, PDF",
            )
        with col_src2:
            sample_files = _get_sample_document_paths()
            sample_names = ["-- Select a sample document --"] + [p.name for p in sample_files]
            chosen_sample = st.selectbox(
                "Or load a sample document for demo",
                sample_names,
            )

        doc_filename = None
        doc_bytes = None

        if uploaded_file is not None:
            doc_filename = uploaded_file.name
            doc_bytes = uploaded_file.getvalue()
        elif chosen_sample != "-- Select a sample document --":
            sample_path = SAMPLE_DOCS_DIR / chosen_sample
            if sample_path.exists():
                doc_filename = sample_path.name
                doc_bytes = sample_path.read_bytes()

        if doc_filename and doc_bytes is not None:
            file_signature = f"{doc_filename}:{len(doc_bytes)}"
            if st.session_state.get("ocr_doc_signature") != file_signature:
                try:
                    with st.spinner(f"Running text extraction on {doc_filename}..."):
                        ocr_result = extract_document_content(doc_filename, doc_bytes)
                    parsed = parse_academic_text(ocr_result["text"])
                    st.session_state["ocr_doc_signature"] = file_signature
                    st.session_state["ocr_result"] = ocr_result
                    st.session_state["ocr_parsed"] = parsed
                    st.session_state["ocr_error"] = None
                except Exception as exc:
                    st.session_state["ocr_doc_signature"] = file_signature
                    st.session_state["ocr_result"] = None
                    st.session_state["ocr_parsed"] = None
                    st.session_state["ocr_error"] = str(exc)

            if st.session_state.get("ocr_error"):
                st.error(f"Text extraction failed: {st.session_state['ocr_error']}")
            elif st.session_state.get("ocr_result"):
                ocr_result = st.session_state["ocr_result"]
                parsed = st.session_state["ocr_parsed"]

                st.success(f"Extraction succeeded ({ocr_result['method_summary']})")

                # Side-by-side: original document on left, extracted text + parsed info on right
                left_col, right_col = st.columns([1, 1.2])

                with left_col:
                    st.subheader("Document Preview")
                    for idx, img in enumerate(ocr_result["preview_images"], start=1):
                        caption = doc_filename if len(ocr_result["preview_images"]) == 1 else f"{doc_filename} — Page {idx}"
                        st.image(img, caption=caption, width="stretch")

                with right_col:
                    st.subheader("Extracted Text")
                    st.caption("Hover over the box below to copy, or use the download button.")
                    st.code(ocr_result["text"], language="text")
                    st.download_button(
                        "Download Extracted Text (.txt)",
                        data=ocr_result["text"],
                        file_name=f"{Path(doc_filename).stem}_extracted.txt",
                        mime="text/plain",
                    )

                    st.subheader("Detected Academic Information")
                    d1, d2 = st.columns(2)
                    d1.info(f"**Course:** {parsed['course_name']}")
                    d2.info(f"**Type:** {parsed['info_type']}")
                    d3, d4 = st.columns(2)
                    d3.info(f"**Title:** {parsed['title']}")
                    d4.info(f"**Detected Date:** {parsed['detected_date'] or 'None found'}")

                    if parsed["highlights"]:
                        st.caption("Additional detected details: " + " | ".join(parsed["highlights"]))

                    st.warning(
                        "Review before saving: extracted dates are suggestions only and are NOT automatically treated as confirmed deadlines."
                    )

                    st.subheader("Review & Edit Before Saving")
                    with st.form(f"save_ocr_form_{file_signature}"):
                        e_course = st.text_input("Course Name", value=parsed["course_name"])
                        default_type_idx = (
                            INFO_TYPES.index(parsed["info_type"]) if parsed["info_type"] in INFO_TYPES else 0
                        )
                        e_type = st.selectbox("Information Type", INFO_TYPES, index=default_type_idx)
                        e_title = st.text_input("Title / Assignment / Notice", value=parsed["title"])
                        e_date = st.text_input("Detected Date (Optional)", value=parsed["detected_date"])
                        e_summary = st.text_area("Summary / Notes", value=parsed["summary"], height=90)
                        e_confirmed = st.checkbox(
                            "Confirm this date as an official deadline",
                            value=False,
                        )

                        if st.form_submit_button("Save Document & Extracted Info to Database", type="primary"):
                            doc_id = save_document_and_info(
                                filename=doc_filename,
                                file_type=ocr_result["file_type"],
                                raw_text=ocr_result["text"],
                                course_name=e_course,
                                info_type=e_type,
                                title=e_title,
                                detected_date=e_date,
                                summary=e_summary,
                                is_confirmed=e_confirmed,
                            )
                            st.success(f"Saved document #{doc_id} ('{doc_filename}') to SQLite!")
        else:
            st.info("Upload a JPG, PNG, or PDF file—or pick one of the sample notices on the right—to run real OCR.")

    with tab_saved:
        st.subheader("Saved Documents in SQLite")
        saved_docs = get_saved_documents()
        if not saved_docs:
            st.info("No documents have been saved yet.")
        else:
            summary_df = pd.DataFrame(saved_docs)[
                ["document_id", "filename", "file_type", "course_name", "info_type", "title", "detected_date", "is_confirmed", "uploaded_at"]
            ]
            summary_df["is_confirmed"] = summary_df["is_confirmed"].apply(lambda x: "Confirmed" if x == 1 else "Unconfirmed")
            summary_df.columns = ["ID", "File", "Format", "Course", "Type", "Title", "Date", "Deadline Status", "Uploaded At"]
            st.dataframe(summary_df, width="stretch", hide_index=True)

            for doc in saved_docs:
                with st.expander(f"#{doc['document_id']} — {doc['filename']} ({doc['info_type'] or 'Notice'})"):
                    st.markdown(
                        f"**Course:** {doc['course_name']}  |  "
                        f"**Title:** {doc['title']}  |  "
                        f"**Date:** {doc['detected_date'] or 'N/A'}  |  "
                        f"**Confirmed Deadline:** {'Yes' if doc['is_confirmed'] else 'No'}"
                    )
                    st.write(f"**Summary:** {doc['summary']}")
                    st.text(doc["raw_text"])
                    if st.button("Delete Saved Document", key=f"del_doc_{doc['document_id']}"):
                        delete_saved_document(doc["document_id"])
                        st.success(f"Deleted document #{doc['document_id']}.")
                        st.rerun()
