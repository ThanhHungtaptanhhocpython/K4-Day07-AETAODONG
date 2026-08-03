#!/usr/bin/env python3
"""Benchmark Giai đoạn 2 — so sánh 5 chiến lược chunking trên cùng bộ tài liệu.

Chạy:  python3 scripts/run_benchmark.py
Cần:   pip install -r requirements-local.txt (LocalEmbedder)

In kết quả dạng bảng markdown để dán vào report/REPORT_NHOM.md và REPORT_CANHAN.md.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest import build_knowledge_base, load_documents  # noqa: E402
from src import (  # noqa: E402
    ChunkingStrategyComparator,
    FixedSizeChunker,
    LocalEmbedder,
    RecursiveChunker,
    SentenceChunker,
    compute_similarity,
)

DATA_DIR = "data/chinh-sach-tmdt"


class HeadingChunker:
    """Chia theo đề mục (heading) của tài liệu chính sách, gộp tới max_chars.

    Lý do thiết kế: tài liệu chính sách TMĐT có cấu trúc đề mục rõ ràng
    (##, I., 1., a., 2.1 ...), mỗi đề mục thường là một điều khoản trọn vẹn.
    Chia theo đề mục giữ nguyên ngữ cảnh của từng điều khoản, tránh cắt giữa
    điều kiện và ngoại lệ của nó.
    """

    HEADING = re.compile(
        r"^(#{1,4} |[IVX]+\. |\d+(\.\d+)*[\.\)] |[a-e][\.\)] )", re.MULTILINE
    )

    def __init__(self, max_chars: int = 800) -> None:
        self.max_chars = max_chars
        self._fallback = FixedSizeChunker(chunk_size=max_chars, overlap=50)

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []
        # Cắt tại mỗi vị trí bắt đầu đề mục
        positions = [m.start() for m in self.HEADING.finditer(text)]
        if not positions:
            return self._fallback.chunk(text.strip())
        if positions[0] != 0:
            positions.insert(0, 0)
        sections = [
            text[start:end].strip()
            for start, end in zip(positions, positions[1:] + [len(text)])
            if text[start:end].strip()
        ]
        # Gộp các đề mục nhỏ liền kề, tách đề mục quá dài bằng fallback
        chunks: list[str] = []
        current = ""
        for section in sections:
            if len(section) > self.max_chars:
                if current:
                    chunks.append(current)
                    current = ""
                chunks.extend(self._fallback.chunk(section))
                continue
            candidate = f"{current}\n\n{section}" if current else section
            if len(candidate) <= self.max_chars:
                current = candidate
            else:
                chunks.append(current)
                current = section
        if current:
            chunks.append(current)
        return chunks


STRATEGIES = {
    "Cường — Heading (custom, 800)": HeadingChunker(max_chars=800),
    "Hưng — FixedSize (500/50)": FixedSizeChunker(chunk_size=500, overlap=50),
    "Huy — Sentence (4 câu)": SentenceChunker(max_sentences_per_chunk=4),
    "Tiến — Recursive (500)": RecursiveChunker(chunk_size=500),
    "Khiêm — FixedSize nhỏ (250/30)": FixedSizeChunker(chunk_size=250, overlap=30),
}

# (câu hỏi, doc_id chứa gold answer, metadata_filter nếu cần)
QUERIES = [
    ("Điện thoại mua tại CellphoneS được đổi mới miễn phí trong bao nhiêu ngày?",
     "cellphones-huy-giao-dich-doi-tra", None),
    ("Ai được miễn phí vận chuyển khi mua hàng online tại CellphoneS?",
     "cellphones-giao-hang", None),
    ("CellphoneS áp dụng loại hóa đơn nào và lưu trữ trong bao lâu?",
     "cellphones-quy-dinh-hoa-don", None),
    ("Tiki lưu trữ thông tin cá nhân của khách hàng đến khi nào?",
     "tiki-bao-ve-thong-tin-ca-nhan", None),
    ("Nhà bán là chủ sở hữu nhãn hiệu cần nộp chứng từ gì khi đăng bán trên Tiki?",
     "tiki-ho-so-phap-ly", {"customer_role": "seller"}),
]

SIMILARITY_PAIRS = [
    ("Khách hàng được đổi trả hàng trong 30 ngày.",
     "Người mua có thể trả lại sản phẩm trong vòng một tháng."),
    ("Miễn phí giao hàng cho thành viên Smember.",
     "Thành viên Smember không mất phí vận chuyển."),
    ("Nhà bán phải cung cấp giấy chứng nhận đăng ký nhãn hiệu.",
     "Hôm nay trời mưa rất to ở Hà Nội."),
    ("Tiki bảo mật thông tin cá nhân của khách hàng.",
     "CellphoneS xuất hóa đơn VAT điện tử cho mọi đơn hàng."),
    ("Thanh toán qua cổng OnePay hỗ trợ thẻ Visa và MasterCard.",
     "Cổng OnePay chấp nhận thanh toán bằng thẻ quốc tế."),
]


def shorten(text: str, limit: int = 70) -> str:
    return " ".join(text.split())[:limit]


def main() -> int:
    embedder = LocalEmbedder()
    print(f"Embedder: {embedder._backend_name}\n")

    # ---- Baseline: ChunkingStrategyComparator trên 3 tài liệu ----
    print("## Baseline — ChunkingStrategyComparator (chunk_size=500)\n")
    print("| Tài liệu | Chiến lược | Số chunk | Độ dài TB |")
    print("|---|---|---|---|")
    comparator = ChunkingStrategyComparator()
    for doc in load_documents(DATA_DIR):
        if doc.id not in {"cellphones-huy-giao-dich-doi-tra", "tiki-quyen-nghia-vu-nha-ban", "cellphones-giao-hang"}:
            continue
        for name, stats in comparator.compare(doc.content, chunk_size=500).items():
            print(f"| {doc.id} | {name} | {stats['count']} | {stats['avg_length']} |")
    print()

    # ---- Benchmark 5 chiến lược ----
    summary: dict[str, list[int]] = {}
    for label, chunker in STRATEGIES.items():
        store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=chunker)
        print(f"## {label} — {store.get_collection_size()} chunks\n")
        print("| # | Hit top-3? | Rank | Top-1 doc | Score | Top-1 nội dung |")
        print("|---|---|---|---|---|---|")
        hits = []
        for index, (query, expected_doc, meta_filter) in enumerate(QUERIES, start=1):
            if meta_filter:
                results = store.search_with_filter(query, top_k=3, metadata_filter=meta_filter)
            else:
                results = store.search(query, top_k=3)
            doc_ids = [r["metadata"]["doc_id"] for r in results]
            rank = doc_ids.index(expected_doc) + 1 if expected_doc in doc_ids else 0
            hits.append(1 if rank else 0)
            top = results[0]
            print(
                f"| {index} | {'CÓ' if rank else 'KHÔNG'} | {rank or '-'} "
                f"| {top['metadata']['doc_id']} | {top['score']:.3f} | {shorten(top['content'])}... |"
            )
        summary[label] = hits
        print(f"\nHit top-3: {sum(hits)}/5\n")

    # ---- Câu 5: filter vs không filter (chiến lược Heading) ----
    print("## Câu 5 — có filter vs không filter (Heading chunker)\n")
    store = build_knowledge_base(DATA_DIR, embedding_fn=embedder, chunker=STRATEGIES["Cường — Heading (custom, 800)"])
    query, expected_doc, meta_filter = QUERIES[4]
    for mode, results in [
        ("KHÔNG filter", store.search(query, top_k=3)),
        ("filter seller", store.search_with_filter(query, top_k=3, metadata_filter=meta_filter)),
    ]:
        docs = ", ".join(f"{r['metadata']['doc_id']}({r['score']:.2f})" for r in results)
        print(f"- {mode}: {docs}")
    print()

    # ---- Tổng hợp ----
    print("## Tổng hợp\n")
    print("| Chiến lược | Hit top-3 |")
    print("|---|---|")
    for label, hits in summary.items():
        print(f"| {label} | {sum(hits)}/5 |")
    print()

    # ---- Dự đoán độ tương tự (Bài 3.3) ----
    print("## Similarity — 5 cặp câu (LocalEmbedder)\n")
    for a, b in SIMILARITY_PAIRS:
        score = compute_similarity(embedder(a), embedder(b))
        print(f"- {score:.3f} | {a} <> {b}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
