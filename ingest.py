"""CNC Assistant – Nạp tài liệu (ingest).

Đọc mọi file .pdf và .md trong docs/, làm sạch chữ, cắt thành đoạn.
Mỗi đoạn là 1 dict: {chunk_id, source, page, text}.
"""

import re
import unicodedata
from pathlib import Path
from pypdf import PdfReader

DOCS_DIR = Path("docs")
CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

def read_pdf(path):
    reader = PdfReader(path)
    pages=[]
    for i , page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({"source": path.name, "page": i+1, "text": text})
    return pages

def read_md(path):
    text = path.read_text(encoding = "utf-8")
    return [{"source": path.name, "page": 1, "text":text}]

def clean_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    text = " ".join(text.split())
    return text

def chunk_text(text, size, overlap):
    """Cắt chuỗi thành đoạn dài tối đa `size` ký tự, gối đầu khoảng `overlap` ký tự.
    Chỗ cắt được dời về dấu cách gần nhất để không cắt giữa một từ."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))

        if end < len(text):
            space = text.rfind(" ", start, end)
            if space > start:
                end = space

        chunks.append(text[start:end].strip())
        if end >= len(text):
            break

        new_start = end - overlap
        if new_start <= start:
            new_start = end
        elif text[new_start - 1] != " ":
            space = text.find(" ", new_start, end)
            new_start = space + 1 if space != -1 else end
        start = new_start
    return chunks


def chunk_pages(pages, size, overlap):
    """Cắt từng trang thành đoạn. Mỗi đoạn mang theo source, page, chunk_id."""
    chunks = []
    for p in pages:
        text = clean_text(p["text"])
        for j, piece in enumerate(chunk_text(text, size, overlap)):
            chunks.append({
                "chunk_id": f"{p['source']}_p{p['page']}_c{j}",
                "source": p["source"],
                "page": p["page"],
                "text": piece,
            })
    return chunks


# ---------- 3. Hàm chính, file khác sẽ import ----------

def load_chunks(docs_dir=DOCS_DIR, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Đọc mọi .pdf và .md trong docs_dir, trả về list các đoạn."""
    pages = []
    for path in sorted(docs_dir.iterdir()):
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            pages.extend(read_pdf(path))
        elif suffix == ".md":
            pages.extend(read_md(path))
    return chunk_pages(pages, size, overlap)


if __name__ == "__main__":
    chunks = load_chunks()

    # Đếm số đoạn mỗi file
    counts = {}
    for c in chunks:
        counts[c["source"]] = counts.get(c["source"], 0) + 1
    for source, n in counts.items():
        print(f"{n:4d} đoạn  {source}")
    print(f"Tổng: {len(chunks)} đoạn")

    # 3 phép kiểm tra
    ids = [c["chunk_id"] for c in chunks]
    print(f"Đoạn rỗng: {sum(1 for c in chunks if not c['text'])}")
    print(f"chunk_id trùng nhau: {len(ids) - len(set(ids))}")
    print(f"Đoạn dài nhất: {max(len(c['text']) for c in chunks)} ký tự (phải <= {CHUNK_SIZE})")

    # Xem 1 đoạn đầy đủ để biết 1 đoạn trông thế nào
    print("\nĐoạn đầu tiên:")
    print(chunks[0])
