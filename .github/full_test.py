"""Send a voice note through the running backend and check the filled PDF."""
import os
import platform
import sys
import time

import requests
from pypdf import PdfReader

API = "http://127.0.0.1:8000/api/v1"
rows = []


def step(name, call):
    start = time.time()
    result = call()
    rows.append((name, f"{time.time() - start:.1f} s"))
    print(f"{name}: {rows[-1][1]}")
    return result


def ok(response):
    assert response.ok, f"{response.status_code} {response.text[:800]}"
    return response


health = step("Health check", lambda: ok(requests.get(f"{API}/health", timeout=60)).json())
print(health)
assert health["status"] == "healthy", health

with open("work/note.wav", "rb") as audio:
    text = step("Speech to text", lambda: ok(requests.post(
        f"{API}/forms/transcribe?language=en",
        files={"audio": ("note.wav", audio, "audio/wav")}, timeout=600)).json()["text"])
print("Heard:", text)
assert "captain" in text.lower(), text

with open("benchmark/data/pdfs/ics_213.pdf", "rb") as pdf:
    upload = step("Read a new PDF form", lambda: ok(requests.post(
        f"{API}/templates/upload", files={"file": ("ics_213.pdf", pdf, "application/pdf")}, timeout=120)).json())
print("Fields found:", upload["field_count"])
assert upload["field_count"], upload

template = ok(requests.get(f"{API}/templates", timeout=60)).json()[0]
print("Template:", template)
filled = step("Fill the PDF with local AI", lambda: ok(requests.post(
    f"{API}/forms/fill", json={"template_id": template["id"], "input_text": text}, timeout=900)).json())
pdf = ok(requests.get(f"{API}/templates/preview", params={"path": filled["output_pdf_path"]}, timeout=60)).content
open("filled.pdf", "wb").write(pdf)
values = {k: str(v.get("/V", "")) for k, v in (PdfReader("filled.pdf").get_fields() or {}).items()}
print("Filled PDF:", values)
assert "captain" in " ".join(values.values()).lower(), values

with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
    out.write(f"### {sys.argv[1]} ({platform.machine()})\n\n| Step | Time |\n|---|---|\n")
    out.writelines(f"| {name} | {took} |\n" for name, took in rows)
    out.write(f"\nHeard: {text}\n\n| PDF field | Filled value |\n|---|---|\n")
    out.writelines(f"| {k} | {v} |\n" for k, v in values.items())
