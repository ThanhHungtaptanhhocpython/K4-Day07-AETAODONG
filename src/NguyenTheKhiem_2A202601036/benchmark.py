# -*- coding: utf-8 -*-
"""Chạy 5 câu hỏi benchmark của nhóm trên chiến lược cá nhân -> điền Phần 5 REPORT_CANHAN.

Cách chạy (từ thư mục gốc repo):
    EMBEDDING_PROVIDER=local python -m src.NguyenTheKhiem_2A202601036.benchmark

Cần embedder thật cho kết quả có ý nghĩa; cài: pip install -r requirements-local.txt
"""
from __future__ import annotations

import sys
import io
from pathlib import Path

# In UTF-8 ổn định trên console Windows.
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
except Exception:
    pass

# Cho phép chạy cả kiểu `python src/.../benchmark.py` lẫn `-m`.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ingest import build_knowledge_base
from src.NguyenTheKhiem_2A202601036 import (
    FixedSizeChunker,
    KnowledgeBaseAgent,
    LocalEmbedder,
    _mock_embed,
)

DATA_DIR = ROOT / "data" / "chinh-sach-tmdt"

# --- Chiến lược cá nhân (nhóm phân công — Thành viên 5): chunk cỡ nhỏ ---
# Giả thuyết: chunk nhỏ giúp embedding "đậm đặc" chủ đề, tăng độ chính xác định vị;
# đánh đổi là dễ mất ngữ cảnh khi câu trả lời trải dài nhiều câu.
chunker = FixedSizeChunker(chunk_size=250, overlap=30)

try:
    embedder = LocalEmbedder()
except Exception as exc:  # thiếu sentence-transformers -> fallback mock (chỉ để chạy thử)
    print(f"[cảnh báo] Không dùng được LocalEmbedder ({exc}); tạm dùng mock — "
          f"điểm KHÔNG phản ánh ngữ nghĩa.")
    embedder = _mock_embed

store = build_knowledge_base(str(DATA_DIR), embedding_fn=embedder, chunker=chunker)
print(f"Đã nạp {store.get_collection_size()} chunk từ {DATA_DIR.name}\n")


def llm_fn(prompt: str) -> str:
    """LLM giả lập: trích ngữ cảnh top-1 (grounding rõ ràng, không cần API)."""
    ctx = prompt.split("Ngữ cảnh:", 1)[-1].split("Câu hỏi:", 1)[0].strip()
    first = ctx.replace("\n", " ").strip()
    return (first[:200] + "…") if len(first) > 200 else first


agent = KnowledgeBaseAgent(store, llm_fn)

# --- 5 câu hỏi benchmark (nhóm thống nhất); câu 5 lọc metadata seller ---
QUERIES = [
    dict(q="Thời gian đổi trả điện thoại tại CellphoneS là bao nhiêu ngày?", filt=None),
    dict(q="Làm sao để hủy đơn hàng đã đặt ở CellphoneS?", filt=None),
    dict(q="CellphoneS hỗ trợ thanh toán qua cổng nào?", filt=None),
    dict(q="Tiki bảo vệ thông tin cá nhân của người tiêu dùng như thế nào?", filt=None),
    dict(q="Người bán cần chuẩn bị hồ sơ pháp lý gì để đăng bán trên Tiki?",
         filt={"customer_role": "seller"}),
]

for i, item in enumerate(QUERIES, 1):
    q, filt = item["q"], item["filt"]
    results = (store.search_with_filter(q, top_k=3, metadata_filter=filt)
               if filt else store.search(q, top_k=3))
    print("=" * 70)
    print(f"Câu {i}: {q}")
    if filt:
        print(f"  (metadata_filter={filt})")
    for rank, r in enumerate(results, 1):
        snippet = r["content"].replace("\n", " ").strip()[:90]
        print(f"  #{rank} [{r['score']:.3f}] doc={r['metadata'].get('doc_id')} :: {snippet}")
    ans = agent.answer(q, top_k=3)
    print(f"  → Agent: {ans[:150]}")
    print()
