# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** [Nguyễn Thế Khiêm]
**Nhóm:** [AETAODONG]
**Ngày:** [03/08/2026]

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Hai vector nhúng (embedding) chỉ gần như cùng một hướng trong không gian nhiều chiều, nghĩa là hai đoạn văn bản có ý nghĩa/ngữ cảnh gần nhau. Điểm càng gần 1.0 thì hai câu càng "nói về cùng một thứ".

**Ví dụ có độ tương tự CAO:**
- Câu A: "Chính sách đổi trả cho phép hoàn tiền trong vòng 7 ngày."
- Câu B: "Khách hàng được hoàn tiền nếu trả hàng trong 7 ngày."
- Tại sao tương đồng: Cùng chủ đề (đổi trả/hoàn tiền), cùng mốc thời gian 7 ngày; chỉ khác cách diễn đạt nên hướng vector gần trùng nhau.

**Ví dụ có độ tương tự THẤP:**
- Câu A: "Phí giao hàng được tính theo khối lượng đơn hàng."
- Câu B: "Người bán phải cung cấp giấy phép kinh doanh khi đăng ký."
- Tại sao khác: Hai chủ đề khác hẳn nhau (phí giao hàng vs. điều kiện đăng ký người bán), không chia sẻ khái niệm nào nên hướng vector lệch nhau nhiều.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine chỉ quan tâm đến **hướng** của vector chứ không phải độ dài, nên nó bỏ qua khác biệt về độ dài văn bản (một câu ngắn và một đoạn dài cùng chủ đề vẫn được coi là gần nhau). Khoảng cách Euclid bị ảnh hưởng bởi độ lớn (magnitude), nên với embedding nhiều chiều, cosine phản ánh mức tương đồng ngữ nghĩa ổn định hơn.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> *Trình bày phép tính:* số_chunk = ceil((10000 − 50) / (500 − 50)) = ceil(9950 / 450) = ceil(22.11) = **23**.
> *Đáp án:* **23 chunks**.

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Với overlap=100: số_chunk = ceil((10000 − 100) / (500 − 100)) = ceil(9900 / 400) = ceil(24.75) = **25 chunks** — tức tăng lên (bước nhảy nhỏ hơn nên cần nhiều chunk hơn). Ta muốn overlap nhiều hơn để giữ ngữ cảnh liền mạch giữa các chunk, tránh cắt câu/ý giữa chừng làm mất thông tin khi truy xuất.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Dùng regex `re.split(r'(?<=[.!?])\s+', text)` để tách câu ở ranh giới dấu `.`, `!`, `?` theo sau là khoảng trắng (bao gồm cả `.\n`). Sau đó gom mỗi `max_sentences_per_chunk` câu thành một chunk, `strip()` khoảng trắng thừa. Edge case: bỏ qua câu rỗng và trả về `[]` khi text rỗng.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> `_split` thử lần lượt từng separator theo thứ tự ưu tiên (`\n\n` → `\n` → `. ` → ` ` → `""`). Với mỗi đoạn: nếu đã ≤ `chunk_size` thì giữ nguyên (base case); nếu vẫn quá dài thì cắt theo separator hiện tại rồi **đệ quy** trên các separator còn lại. Base case cuối: hết separator (`""`) thì cắt cứng theo `chunk_size`.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Backend in-memory: mỗi document được `_make_record` thành dict `{doc_id, content, metadata, embedding}` với embedding = `embedding_fn(content)`, rồi append vào `self._store`. `search` nhúng query một lần, tính điểm bằng tích vô hướng (`_dot`) giữa embedding query và từng record, sắp xếp giảm dần theo `score` và trả về top_k dạng dict có key `content`, `score`, `metadata`.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> `search_with_filter` **lọc trước rồi tìm sau**: lọc `self._store` giữ các record mà mọi cặp key/value trong `metadata_filter` khớp, rồi chạy cùng logic tìm kiếm trên tập đã lọc (filter=None thì dùng toàn bộ). `delete_document` xóa mọi record có `metadata['doc_id']` (hoặc `doc_id`) khớp, trả về `True` nếu có xóa được ít nhất một record, ngược lại `False`.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> `__init__` lưu tham chiếu `self.store` và `self.llm_fn`. `answer` gọi `store.search(question, top_k)` lấy các chunk liên quan, nối phần `content` của chúng thành khối "Context", chèn vào một prompt dạng "Dựa vào ngữ cảnh sau... Câu hỏi:... Trả lời:", rồi truyền prompt cho `llm_fn` và trả về chuỗi kết quả (grounding trên ngữ cảnh truy xuất được).

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
$ LAB_SOLUTION_PACKAGE=src.NguyenTheKhiem_2A202601036 pytest tests/ -v
============================= test session starts =============================
platform win32 -- Python 3.13.5, pytest-9.1.1, pluggy-1.6.0
collected 42 items

tests/test_solution.py ................................................ [100%]
(FixedSizeChunker, SentenceChunker, RecursiveChunker, ChunkingStrategyComparator,
 compute_similarity, EmbeddingStore, search/search_with_filter/delete_document,
 KnowledgeBaseAgent — tất cả PASSED)

============================= 42 passed in 0.06s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | "Đổi trả hàng trong vòng 7 ngày kể từ khi nhận." | "Khách được trả hàng miễn phí trong 7 ngày." | cao | 0.740 | ✔ |
| 2 | "Người bán cần cung cấp giấy phép kinh doanh." | "Người bán phải đăng ký giấy phép trước khi mở gian hàng." | cao | 0.802 | ✔ |
| 3 | "Phí giao hàng tính theo khối lượng đơn." | "Chính sách bảo mật dữ liệu người dùng." | thấp | 0.259 | ✔ |
| 4 | "Thanh toán qua ví điện tử được hỗ trợ." | "Hỗ trợ thanh toán bằng thẻ tín dụng và ví điện tử." | cao | 0.881 | ✔ |
| 5 | "Thời hạn hoàn tiền là 14 ngày làm việc." | "Bảo hành sản phẩm điện tử kéo dài 12 tháng." | thấp | 0.521 | ✘ |

> Đo bằng embedder thật `paraphrase-multilingual-MiniLM-L12-v2` (đặt `EMBEDDING_PROVIDER=local`). Ngưỡng quy ước: score ≥ 0.5 → "cao". Dự đoán đúng **4/5**.

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Bất ngờ nhất là **cặp 5** (0.521): tôi dự đoán "thấp" vì hoàn tiền và bảo hành là hai chính sách khác nhau, nhưng model vẫn cho điểm khá cao. Lý do: cả hai câu cùng "họ" ngữ cảnh dịch vụ sau bán hàng (thời hạn, quyền lợi khách, sản phẩm), nên embedding kéo chúng lại gần nhau dù chi tiết khác. Điều này cho thấy embedding nắm **chủ đề/ngữ cảnh chung** chứ không chỉ so khớp từ khóa — đây cũng là rủi ro khi truy xuất: hai chính sách cùng lĩnh vực dễ bị lẫn, nên cần metadata (`category`) để lọc chính xác hơn.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chạy **5 câu hỏi đánh giá của nhóm** trên mã nguồn cá nhân của bạn trong gói `src`. **5 câu hỏi này phải trùng với các thành viên cùng nhóm** (xem `REPORT_NHOM.md`).

Chiến lược của tôi: **FixedSizeChunker (chunk_size=250, overlap=30)** — 374 chunks, embedder local `paraphrase-multilingual-MiniLM-L12-v2`. Tái lập bằng `python3 scripts/run_benchmark.py`:

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn đổi mới miễn phí điện thoại CellphoneS? | Đoạn về thanh toán thẻ nội địa (`cellphones-thanh-toan-onepay`) | 0.729 | KHÔNG — chunk gold không vào top-3 (bảng đổi trả bị cắt vụn) | Không trả lời được chính xác (context thiếu chunk gold) |
| 2 | Ai được miễn phí vận chuyển tại CellphoneS? | Đoạn về thanh toán thẻ nội địa (`cellphones-thanh-toan-onepay`) | 0.692 | Top-1 chưa đúng — chunk gold ở rank 2 | Thành viên Smem/SVip được miễn phí mọi đơn (chunk gold trong top-3) |
| 3 | CellphoneS dùng loại hóa đơn nào, lưu bao lâu? | Đoạn hỗ trợ chi phí vận chuyển (`cellphones-giao-hang`) | 0.752 | KHÔNG — thông tin hóa đơn nằm rải trên 2 chunk nhỏ | Không trả lời được chính xác (context thiếu chunk gold) |
| 4 | Tiki lưu thông tin cá nhân đến khi nào? | Điều khoản bảo mật thông tin của nhà bán (`tiki-quyen-nghia-vu-nha-ban`) | 0.812 | Top-1 chưa đúng — chunk gold ở rank 2 | Đến khi khách yêu cầu hủy bỏ hoặc tự hủy (chunk gold trong top-3) |
| 5 | Chứng từ cho nhà bán chủ sở hữu nhãn hiệu? (filter `customer_role=seller`) | Đoạn về nhóm thương hiệu Tiki bảo hộ (`tiki-ho-so-phap-ly`) | 0.786 | CÓ (rank 1) | Giấy chứng nhận đăng ký nhãn hiệu hoặc Quyết định chấp nhận đơn hợp lệ |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 3 / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Giả thuyết "chunk nhỏ giúp định vị chính xác hơn" của tôi bị bác bỏ bằng số liệu: 250 ký tự cắt đứt bảng thời gian đổi trả và quy định hóa đơn nên trượt 2/5 câu, trong khi cùng họ chiến lược nhưng 500 ký tự (Hưng) đạt 5/5. Học được từ Cường rằng ranh giới chunk nên bám theo cấu trúc đề mục của tài liệu thay vì đếm ký tự thuần túy — chunk "đúng ranh giới ngữ nghĩa" quan trọng hơn chunk "nhỏ và đậm đặc".

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 9 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 4 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 6 / 10 |
| **Tổng phần cá nhân** | **54 / 60** |
