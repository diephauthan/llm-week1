"""Ngày 9 – Bài luyện: Chunking.

Bước 1: đọc PDF từng trang (read_pdf).
Bước 2: cắt mỗi trang thành đoạn theo số ký tự, có overlap.
Bước 3: làm sạch chữ (clean_text) + cắt ở dấu cách, không cắt giữa từ (chunk_text mới).
Chạy: python day9_chunking.py
"""
import random
import re
import unicodedata
from pathlib import Path

from pypdf import PdfReader

DOCS_DIR = Path("docs")


def read_pdf(path):
    """Đọc 1 file PDF, trả về list: mỗi trang là 1 dict {source, page, text}."""
    reader = PdfReader(path)
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({"source": path.name, "page": i + 1, "text": text})
    return pages


def clean_text(text):
    """Sửa 3 lỗi hay gặp khi đọc PDF."""
    text = unicodedata.normalize("NFKC", text)          # 'ﬂ' (1 ký tự) -> 'fl' (2 ký tự)
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)  # 'train-\ning' -> 'training'
    text = " ".join(text.split())                        # xuống dòng, nhiều dấu cách -> 1 dấu cách
    return text


def chunk_text(text, size, overlap):
    """Cắt chuỗi thành đoạn dài tối đa `size` ký tự, gối đầu khoảng `overlap` ký tự.
    Chỗ cắt được dời về dấu cách gần nhất để không cắt giữa một từ."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))

        # Chưa tới cuối chuỗi -> lùi điểm cắt về dấu cách cuối cùng trong đoạn
        if end < len(text):
            space = text.rfind(" ", start, end)
            if space > start:
                end = space

        chunks.append(text[start:end].strip())
        if end >= len(text):
            break

        # Đoạn sau bắt đầu lùi lại `overlap` ký tự, rồi tiến tới đầu từ kế tiếp
        new_start = end - overlap
        if new_start <= start:                   # overlap quá lớn so với đoạn -> bỏ overlap
            new_start = end
        elif text[new_start - 1] != " ":         # đang đứng giữa một từ -> tiến tới đầu từ kế tiếp
            space = text.find(" ", new_start, end)
            new_start = space + 1 if space != -1 else end
        start = new_start                        # luôn > start cũ, nên vòng lặp chắc chắn dừng
    return chunks


def chunk_pages(pages, size, overlap):
    """Cắt từng trang thành đoạn. Mỗi đoạn mang theo source, page, chunk_id."""
    chunks = []
    for p in pages:
        text = clean_text(p["text"])
        for j, piece in enumerate(chunk_text(text, size, overlap)):
            chunks.append({
                "source": p["source"],
                "page": p["page"],
                "chunk_id": f"{p['source']}_p{p['page']}_c{j}",
                "text": piece,
            })
    return chunks


if __name__ == "__main__":
    # 1) Thử nhỏ trước
    print(clean_text("The ﬂank wear was mea-\nsured  after\n\n10 min"))
    print(chunk_text("mon mat sau vuot nguong thi thay dao", size=15, overlap=5))

    # 2) Đọc tất cả PDF một lần
    pdf_paths = sorted(DOCS_DIR.glob("*.pdf"))
    all_pages = []
    for path in pdf_paths:
        all_pages.extend(read_pdf(path))

    # 3) So 2 cỡ đoạn
    for size, overlap in [(500, 100), (1000, 200)]:
        chunks = chunk_pages(all_pages, size, overlap)
        print(f"\n##### size={size}, overlap={overlap}: tổng {len(chunks)} đoạn")
        for path in pdf_paths:
            n = sum(1 for c in chunks if c["source"] == path.name)
            print(f"  {n:4d} đoạn  {path.name}")
        empty = [c["chunk_id"] for c in chunks if not c["text"].strip()]
        print(f"  Số đoạn rỗng: {len(empty)}")

    # 4) Đọc thử 3 đoạn ngẫu nhiên (cỡ 500)
    chunks = chunk_pages(all_pages, 500, 100)
    random.seed(9)
    for c in random.sample(chunks, 3):
        print(f"\n--- {c['chunk_id']} ({len(c['text'])} ký tự)")
        print(c["text"])