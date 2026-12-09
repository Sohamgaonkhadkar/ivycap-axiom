"""Extract bounded text from a public PDF in a short-lived worker."""
import io
import json
import resource
import sys


def main():
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (3, 4))
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(sys.stdin.buffer.read(3_000_001)))
    if reader.is_encrypted:
        return
    pages = []
    for number, page in enumerate(reader.pages, 1):
        if number > 40:
            break
        text = (page.extract_text() or "")[:8000]
        if text.strip():
            pages.append((number, text))
    print(json.dumps(pages))


if __name__ == "__main__":
    main()
