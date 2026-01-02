#!/usr/bin/env python3
"""
grok_file_uploader_streamlit.py
Streamlit UI for the Grok file uploader.
Run with: streamlit run grok_file_uploader_streamlit.py
"""

import os
import sys
import base64
import mimetypes
import tempfile
import streamlit as st

# Import the core logic from the main script
from grok_file_uploader import (
    read_text_file,
    extract_pdf_text,
    extract_docx_text,
    process_csv,
    encode_image_base64,
    scan_for_banned_content,
    call_grok_api,
    DEFAULT_API_BASE,
    DEFAULT_MODEL,
    MAX_INLINE_BYTES,
)

# --- Streamlit UI ---

st.set_page_config(
    page_title="Grok File Analyzer",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 Grok File Analyzer")
st.markdown(
    """
    Upload a file (image, PDF, text, CSV, DOCX) and let Grok analyze it.
    """
)

# Sidebar for API key and settings
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input("Grok API Key", type="password", key="api_key")
    api_base = st.text_input("API Base URL", value=DEFAULT_API_BASE)
    model = st.text_input("Model", value=DEFAULT_MODEL)
    st.markdown("--- ")
    st.markdown(
        """
        **Instructions:**
        1. Enter your Grok API key (get it from [console.grok.com](https://console.grok.com))
        2. Upload a file
        3. Add an optional prompt
        4. Click "Analyze with Grok"
        """
    )

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("Upload File")
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["txt", "md", "json", "log", "pdf", "docx", "csv", "jpg", "jpeg", "png", "gif", "webp"],
        help="Supported formats: TXT, PDF, DOCX, CSV, JPG, PNG, etc.",
    )

with col2:
    st.subheader("Prompt")
    prompt = st.text_area(
        "Optional instruction",
        placeholder="e.g., Summarize this document and extract key actions",
        height=150,
    )

# S3 options (collapsible)
with st.expander("Advanced: S3 Upload for Large Files"):
    use_s3 = st.checkbox("Upload large files to S3 first")
    if use_s3:
        s3_bucket = st.text_input("S3 Bucket Name")
        s3_region = st.text_input("AWS Region", value="us-east-1")
    else:
        s3_bucket = None
        s3_region = None

# Analyze button
if st.button("Analyze with Grok", type="primary", disabled=not api_key or not uploaded_file):
    if not api_key:
        st.error("Please enter your Grok API key")
        st.stop()
    if not uploaded_file:
        st.error("Please upload a file")
        st.stop()

    # Save uploaded file to temp location
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    try:
        with st.spinner("Processing file and sending to Grok..."):
            # Prepare messages
            s3_opts = None
            if use_s3 and s3_bucket:
                s3_opts = {"bucket": s3_bucket, "region": s3_region}

            messages = prepare_messages_for_file(tmp_path, prompt=prompt, s3_opts=s3_opts)

            # Safety scan
            combined_text = " ".join(extract_texts(messages))
            bad = scan_for_banned_content(combined_text)
            if bad:
                st.error(f"Refusing to process: content contains banned keyword: {bad}")
                st.stop()

            # Call API
            resp = call_grok_api(api_key, api_base, model, messages)

            # Display response
            st.success("Analysis complete!")
            st.subheader("Grok Response")
            st.markdown(resp)

    except Exception as e:
        st.error(f"Error: {e}")
    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except Exception:
            pass

# Helper function to extract text from messages (same as in main script)
def extract_texts(obj):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(extract_texts(v))
    elif isinstance(obj, list):
        for i in obj:
            out.extend(extract_texts(i))
    elif isinstance(obj, str):
        out.append(obj)
    return out

# Helper function to prepare messages (same as in main script)
def prepare_messages_for_file(path, prompt=None, s3_opts=None):
    ext = os.path.splitext(path)[1].lower()
    size = os.path.getsize(path)

    if ext in {".txt", ".md", ".json", ".log"}:
        text = read_text_file(path)
        return [{"role": "user", "content": f"{prompt or 'Analyze this text:'}\n\n{text}"}]
    elif ext in {".pdf"}:
        text = extract_pdf_text(path)
        return [{"role": "user", "content": f"{prompt or 'Summarize this PDF:'}\n\n{text}"}]
    elif ext in {".docx"}:
        text = extract_docx_text(path)
        return [{"role": "user", "content": f"{prompt or 'Summarize this DOCX:'}\n\n{text}"}]
    elif ext in {".csv"}:
        text = process_csv(path)
        return [{"role": "user", "content": f"{prompt or 'Analyze this CSV data:'}\n\n{text}"}]
    elif ext in {".jpg", ".jpeg", ".png", ".gif", ".webp"}:
        if size <= MAX_INLINE_BYTES:
            data_url = encode_image_base64(path)
            return [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt or "Describe this image and give ideas"},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                }
            ]
        else:
            if s3_opts and s3_opts.get("bucket"):
                url = upload_to_s3(path, s3_opts["bucket"], s3_opts.get("object_name"), s3_opts.get("region"))
                return [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt or "Describe this image and give ideas"},
                            {"type": "image_url", "image_url": {"url": url}},
                        ],
                    }
                ]
            else:
                raise RuntimeError("Image is too large for inline upload and no S3 options provided.")
    else:
        raise RuntimeError(f"Unsupported file type: {ext}")

# Helper function to upload to S3 (same as in main script)
def upload_to_s3(path, bucket_name, object_name=None, region=None):
    try:
        import boto3
        from botocore.exceptions import BotoCoreError, NoCredentialsError
    except Exception:
        raise RuntimeError("boto3 required for S3 uploads. pip install boto3")

    s3 = boto3.client("s3", region_name=region)
    if object_name is None:
        object_name = os.path.basename(path)
    try:
        s3.upload_file(path, bucket_name, object_name)
        url = f"https://{bucket_name}.s3.amazonaws.com/{object_name}"
        return url
    except (BotoCoreError, NoCredentialsError) as e:
        raise RuntimeError(f"S3 upload failed: {e}")

# Run the Streamlit app
if __name__ == "__main__":
    st.write("Ready to analyze files with Grok!")