#!/usr/bin/env python3
"""
grok_file_uploader.py
Minimal, modular tool to process files and send them to xAI Grok API
Requirements:
  pip install requests pypdf2 pillow pandas boto3 python-docx
Usage example:
  python grok_file_uploader.py /path/to/file.pdf --prompt "Summarize and highlight actions"
"""

import os
import sys
import argparse
import base64
import json
import mimetypes
import requests

# Optional libs (import lazily to reduce requirements)
try:
    from PyPDF2 import PdfReader
except Exception:
    PdfReader = None

try:
    from PIL import Image
except Exception:
    Image = None

try:
    import pandas as pd
except Exception:
    pd = None

try:
    import docx
except Exception:
    docx = None

try:
    import boto3
    from botocore.exceptions import BotoCoreError, NoCredentialsError
except Exception:
    boto3 = None

# --- Config / defaults ---
DEFAULT_API_BASE = "https://api.x.ai"  # adjust if your Grok docs specify a different base
DEFAULT_MODEL = "grok-beta"
MAX_INLINE_BYTES = 5 * 1024 * 1024  # 5 MB — beyond this, prefer uploading to S3 and sending URL

# Very simple safety / banned keyword check (illustrative, not a substitute for proper content moderation)
BANNED_KEYWORDS = {"bomb", "explosives", "attack", "assassinate", "terrorist", "child sexual"}

# Moderation API configuration
MODERATION_API_URL = "https://api.moderatecontent.com/v1/moderate"
MODERATION_API_KEY = None  # Optional external moderation API key

# --- Utilities ---

def read_text_file(path, encoding="utf-8", max_chars=200_000):
    with open(path, "r", encoding=encoding, errors="replace") as f:
        txt = f.read()
    return txt[:max_chars]

def extract_pdf_text(path, max_chars=200_000):
    if not PdfReader:
        raise RuntimeError("PyPDF2 is required for PDF support. pip install pypdf2")
    reader = PdfReader(path)
    out = []
    for p in reader.pages:
        try:
            out.append(p.extract_text() or "")
        except Exception:
            continue
    return ("\n".join(out))[:max_chars]

def extract_docx_text(path, max_chars=200_000):
    if not docx:
        raise RuntimeError("python-docx is required for DOCX support. pip install python-docx")
    doc = docx.Document(path)
    return ("\n".join(p.text for p in doc.paragraphs))[:max_chars]

def process_csv(path, rows=20):
    if not pd:
        raise RuntimeError("pandas required for CSV support. pip install pandas")
    df = pd.read_csv(path)
    summary = df.describe(include="all").to_string()
    head = df.head(rows).to_string()
    return f"CSV summary:\n{summary}\n\nFirst {rows} rows:\n{head}"

def encode_image_base64(path):
    if not Image:
        raise RuntimeError("Pillow required for image support. pip install pillow")
    with open(path, "rb") as f:
        data = f.read()
    mime, _ = mimetypes.guess_type(path)
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{b64}"

def file_size_bytes(path):
    return os.path.getsize(path)

def scan_for_banned_content(text):
    lower = text.lower()
    for kw in BANNED_KEYWORDS:
        if kw in lower:
            return kw
    return None

def upload_to_s3(path, bucket_name, object_name=None, region=None):
    if not boto3:
        raise RuntimeError("boto3 required for S3 uploads. pip install boto3")
    s3 = boto3.client("s3", region_name=region)
    if object_name is None:
        object_name = os.path.basename(path)
    try:
        s3.upload_file(path, bucket_name, object_name)
        # create a public URL if bucket is public; otherwise user should generate presigned URL
        url = f"https://{bucket_name}.s3.amazonaws.com/{object_name}"
        return url
    except (BotoCoreError, NoCredentialsError) as e:
        raise RuntimeError(f"S3 upload failed: {e}")

def generate_presigned_s3_url(bucket_name, object_name, expiration=3600, region=None):
    """
    Generate a presigned URL for uploading a file to S3.
    Returns the presigned URL and fields for direct upload.
    """
    if not boto3:
        raise RuntimeError("boto3 required for S3 uploads. pip install boto3")
    s3 = boto3.client("s3", region_name=region)
    try:
        response = s3.generate_presigned_post(
            Bucket=bucket_name,
            Key=object_name,
            ExpiresIn=expiration
        )
        return response
    except (BotoCoreError, NoCredentialsError) as e:
        raise RuntimeError(f"Failed to generate presigned S3 URL: {e}")

# --- Moderation ---

def moderate_text_with_api(text, api_key, api_url=MODERATION_API_URL):
    """
    Optional external moderation API call.
    Returns (is_safe: bool, reason: str)
    """
    if not api_key:
        return True, "No moderation API key provided"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"text": text}
    try:
        r = requests.post(api_url, headers=headers, json=payload, timeout=10)
        r.raise_for_status()
        data = r.json()
        # Assume API returns {"safe": bool, "reason": str}
        return data.get("safe", False), data.get("reason", "Unknown")
    except Exception as e:
        # If moderation API fails, fall back to keyword scan
        return True, f"Moderation API error: {e}"

# --- API call ---

def call_grok_api(api_key, api_base, model, messages, timeout=30):
    """
    Simple POST to Grok-compatible chat completions endpoint.
    messages: list of dicts or a single string (we will pack as required)
    """
    url = api_base.rstrip("/") + "/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": messages}
    try:
        r = requests.post(url, headers=headers, json=payload, timeout=timeout)
        r.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"API request failed: {e} - response: {getattr(e, 'response', None)}")
    data = r.json()
    # Try a few response shapes
    try:
        # Typical shape: {'choices': [{'message': {'content': '...'}}]}
        return data["choices"][0]["message"]["content"]
    except Exception:
        # Fallbacks
        if "choices" in data and len(data["choices"]) > 0:
            c = data["choices"][0]
            if isinstance(c, dict) and "text" in c:
                return c["text"]
            return json.dumps(c)
        return json.dumps(data)

# --- Main logic ---

def prepare_messages_for_file(path, prompt=None, s3_opts=None):
    ext = os.path.splitext(path)[1].lower()
    size = file_size_bytes(path)
    # Text / PDF / DOCX / CSV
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
            # Grok vision-style message: a list/object with image_url entry and a text request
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
                # Use presigned URL for secure upload
                object_name = s3_opts.get("object_name") or os.path.basename(path)
                presigned_data = generate_presigned_s3_url(
                    s3_opts["bucket"], 
                    object_name, 
                    region=s3_opts.get("region")
                )
                # Upload the file using the presigned URL
                with open(path, "rb") as f:
                    files = {"file": f}
                    form_data = {
                        "key": presigned_data["fields"]["key"],
                        "AWSAccessKeyId": presigned_data["fields"]["AWSAccessKeyId"],
                        "policy": presigned_data["fields"]["policy"],
                        "signature": presigned_data["fields"]["signature"],
                    }
                    response = requests.post(presigned_data["url"], data=form_data, files=files)
                    if response.status_code != 204:
                        raise RuntimeError(f"Failed to upload file to S3: {response.text}")
                url = f"https://{s3_opts['bucket']}.s3.amazonaws.com/{object_name}"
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

def main():
    parser = argparse.ArgumentParser(description="Send a file to xAI Grok API for analysis.")
    parser.add_argument("file", help="Path to file (image, pdf, txt, csv, docx)")
    parser.add_argument("--prompt", "-p", help="Optional instruction/prompt to send with the file", default=None)
    parser.add_argument("--api-key", "-k", help="Grok API key (or set GROK_API_KEY env var)", default=None)
    parser.add_argument("--api-base", help="API base URL (default https://api.x.ai)", default=DEFAULT_API_BASE)
    parser.add_argument("--model", help="Model (default grok-beta)", default=DEFAULT_MODEL)
    parser.add_argument("--s3-bucket", help="Optional S3 bucket name to upload large files", default=None)
    parser.add_argument("--s3-region", help="AWS region for S3", default=None)
    parser.add_argument("--moderation-key", help="Optional moderation API key", default=None)
    args = parser.parse_args()

    api_key = args.api_key or os.getenv("GROK_API_KEY")
    if not api_key:
        print("Error: API key required. Provide --api-key or set GROK_API_KEY env var.")
        sys.exit(2)

    if not os.path.exists(args.file):
        print("Error: file not found:", args.file)
        sys.exit(2)

    try:
        s3_opts = None
        if args.s3_bucket:
            s3_opts = {"bucket": args.s3_bucket, "region": args.s3_region}
        messages = prepare_messages_for_file(args.file, prompt=args.prompt, s3_opts=s3_opts)
        # Do a simple safety scan when text content is present
        combined_text = ""
        # messages may contain string content or nested objects; extract any text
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

        combined_text = " ".join(extract_texts(messages))
        bad = scan_for_banned_content(combined_text)
        if bad:
            print(f"Refusing to process: content contains banned keyword: {bad}")
            sys.exit(1)

        # Optional external moderation
        if args.moderation_key:
            is_safe, reason = moderate_text_with_api(combined_text, args.moderation_key)
            if not is_safe:
                print(f"Refusing to process: moderation API flagged content: {reason}")
                sys.exit(1)

        print("Sending request to Grok API...")
        resp = call_grok_api(api_key, args.api_base, args.model, messages)
        print("\n=== Grok Response ===\n")
        print(resp)
    except Exception as e:
        print("Error:", str(e))
        sys.exit(1)

if __name__ == "__main__":
    main()