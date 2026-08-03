# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Võ Quốc Huy
**Nhóm:** AETAODONG
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Là khi góc giữa hai vector embedding rất nhỏ (giá trị cosine tiến về 1), cho biết hai đoạn văn bản diễn đạt nội dung/chủ đề gần giống nhau về mặt ngữ nghĩa, kể cả khi từ vựng khác nhau.

**Ví dụ có độ tương tự CAO:**
- Câu A: "Nhà bán phải xuất hóa đơn cho đơn hàng."
- Câu B: "Người bán có nghĩa vụ cung cấp hóa đơn khi bán hàng."
- Tại sao tương đồng: Cùng nói về nghĩa vụ xuất hóa đơn của người bán, chỉ đổi cách dùng từ ("nhà bán"/"người bán", "xuất"/"cung cấp"). Đo thực tế bằng embedder local: **0.873**.

**Ví dụ có độ tương tự THẤP:**
- Câu A: "Tiki bảo hộ thương hiệu cho nhà bán chính hãng."
- Câu B: "Hôm nay chứng khoán tăng điểm mạnh."
- Tại sao khác: Một câu về chính sách sàn TMĐT, một câu về thị trường tài chính — không chung thực thể hay ngữ cảnh. Đo thực tế: **0.118**.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Vì cosine bất biến với độ lớn vector: hai văn bản dài ngắn khác nhau nhưng cùng chủ đề vẫn cho điểm cao, trong khi khoảng cách Euclid bị phóng đại bởi chênh lệch magnitude vốn không mang thông tin ngữ nghĩa.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> Phép tính: bước nhảy = 500 − 50 = 450; số chunk = ⌈(10000 − 50) / 450⌉ = ⌈22.11⌉
> Đáp án: **23 chunks**

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Bước nhảy giảm còn 400 nên số chunk tăng lên ⌈9900/400⌉ = **25 chunks**. Overlap lớn hơn giúp ý nằm ở ranh giới hai chunk vẫn xuất hiện trọn vẹn trong ít nhất một chunk, giảm nguy cơ câu trả lời bị cắt đôi khi truy xuất.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Tách câu bằng regex lookbehind `(?<=[.!?])(?: |\n)`: giữ dấu câu ở cuối câu, tách tại khoảng trắng hoặc xuống dòng theo sau `.`, `!`, `?`. Sau đó strip từng câu, loại câu rỗng, và gom mỗi nhóm `max_sentences_per_chunk` câu thành một chunk. Edge case: text rỗng trả về danh sách rỗng; giá trị `max_sentences_per_chunk` nhỏ hơn 1 bị chặn về 1.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> Đệ quy theo danh sách separator ưu tiên `\n\n` → `\n` → `". "` → `" "` → `""`. Base case: đoạn hiện tại đã ≤ `chunk_size` thì trả về nguyên đoạn. Nếu còn dài, tách theo separator hiện tại rồi đệ quy tiếp với các separator còn lại; hết separator thì cắt cứng theo `chunk_size`. Sau khi tách có bước gộp các mảnh nhỏ liền kề để tránh sinh chunk vụn.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Mỗi document được đóng gói thành record `{id, content, embedding, metadata}` (embedding tính bằng `embedding_fn(content)`) và append vào list in-memory. `search` embed câu hỏi một lần rồi tính dot product với từng record (embedding đã chuẩn hóa nên tương đương cosine), sort giảm dần và trả về top-k.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> Lọc **trước** khi tìm: giữ lại các record mà mọi cặp key-value trong `metadata_filter` đều khớp, rồi mới chạy similarity search trên tập con đó. `delete_document` loại mọi record có `metadata["doc_id"]` trùng và trả về True nếu store thực sự giảm kích thước.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Lấy top-k chunk từ `store.search`, ghép thành khối context đánh số `[1] (score=...)` để truy vết nguồn, kèm chỉ thị "Answer using ONLY the context below; if the context does not contain the answer, say you don't know" nhằm ép grounding, rồi gọi `llm_fn(prompt)`. LLM được inject từ ngoài nên dễ thay demo bằng LLM thật.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
$ pytest tests/ -v
============================= test session starts ==============================
platform darwin -- Python 3.11.4, pytest-9.1.1, pluggy-1.6.0
collected 42 items

tests/test_solution.py::TestProjectStructure (2 tests) ................ PASSED
tests/test_solution.py::TestClassBasedInterfaces (2 tests) ............ PASSED
tests/test_solution.py::TestFixedSizeChunker (7 tests) ................ PASSED
tests/test_solution.py::TestSentenceChunker (4 tests) ................. PASSED
tests/test_solution.py::TestRecursiveChunker (4 tests) ................ PASSED
tests/test_solution.py::TestEmbeddingStore (8 tests) .................. PASSED
tests/test_solution.py::TestKnowledgeBaseAgent (2 tests) .............. PASSED
tests/test_solution.py::TestComputeSimilarity (4 tests) ............... PASSED
tests/test_solution.py::TestCompareChunkingStrategies (3 tests) ....... PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter (3 tests) .. PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument (3 tests) .... PASSED

============================== 42 passed in 0.03s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

Đo bằng `compute_similarity()` với embedder local `paraphrase-multilingual-MiniLM-L12-v2`:

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Sản phẩm lỗi được đổi mới trong 30 ngày. | Trong vòng 30 ngày, máy lỗi sẽ được đổi sang máy mới. | cao | 0.780 | Đúng |
| 2 | Nhà bán phải xuất hóa đơn cho đơn hàng. | Người bán có nghĩa vụ cung cấp hóa đơn khi bán hàng. | cao | 0.873 | Đúng |
| 3 | Phí vận chuyển phụ thuộc khoảng cách giao hàng. | Mật khẩu nên được thay đổi định kỳ ba tháng. | thấp | 0.074 | Đúng |
| 4 | Tôi muốn hủy đơn hàng vừa đặt. | Làm sao để hủy giao dịch mua hàng? | cao | 0.650 | Đúng |
| 5 | Tiki bảo hộ thương hiệu cho nhà bán chính hãng. | Hôm nay chứng khoán tăng điểm mạnh. | thấp | 0.118 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Cặp 4 thú vị nhất: một câu là lời khẳng định ("Tôi muốn hủy đơn"), một câu là câu hỏi ("Làm sao để hủy giao dịch?") nhưng vẫn đạt 0.650 — embedding bắt được *ý định* (hủy đơn hàng) bất chấp dạng câu khác nhau. Đây chính là lý do truy xuất ngữ nghĩa hoạt động với câu hỏi người dùng: query dạng câu hỏi vẫn khớp được với tài liệu viết dạng mô tả.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chiến lược của tôi: **SentenceChunker (4 câu/chunk)** — 145 chunks, embedder local. Chạy 5 câu hỏi chung của nhóm (xem `REPORT_NHOM.md`), tái lập bằng `python3 scripts/run_benchmark.py`:

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn đổi mới miễn phí điện thoại CellphoneS? | Đoạn lưu ý hoàn tiền trong chính sách giao hàng (`cellphones-giao-hang`) | 0.691 | KHÔNG — cả top-3 đều trượt tài liệu đổi trả | Không trả lời được chính xác (context thiếu chunk gold) |
| 2 | Ai được miễn phí vận chuyển tại CellphoneS? | Mục thông tin thanh toán và giao hàng (`cellphones-giao-hang`) | 0.680 | CÓ (rank 1) | Thành viên Smem/SVip được miễn phí mọi đơn hàng |
| 3 | CellphoneS dùng loại hóa đơn nào, lưu bao lâu? | Đoạn mở đầu quy định hóa đơn (`cellphones-quy-dinh-hoa-don`) | 0.742 | CÓ (rank 1) | Hóa đơn VAT điện tử 100% hàng hóa, lưu trữ 10 năm |
| 4 | Tiki lưu thông tin cá nhân đến khi nào? | Mục "Thời gian lưu trữ" (`tiki-bao-ve-thong-tin-ca-nhan`) | 0.812 | CÓ (rank 1) | Đến khi khách hàng yêu cầu hủy bỏ hoặc tự hủy qua tài khoản |
| 5 | Chứng từ cho nhà bán chủ sở hữu nhãn hiệu? (filter `customer_role=seller`) | Bảng hồ sơ pháp lý theo nhóm nhà bán (`tiki-ho-so-phap-ly`) | 0.780 | CÓ (rank 1) | Giấy chứng nhận đăng ký nhãn hiệu hoặc Quyết định chấp nhận đơn hợp lệ |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 4 / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Câu 1 của tôi trượt vì bảng thời gian đổi trả trong tài liệu gốc gần như không có dấu chấm câu — SentenceChunker gộp các dòng bảng thành chunk lộn xộn. Chiến lược Heading của Cường giữ nguyên bảng trong một chunk nên trả lời được; bài học là chia theo câu chỉ hợp với văn xuôi, còn dữ liệu dạng bảng/danh sách cần chiến lược nhận biết cấu trúc.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 9 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 8 / 10 |
| **Tổng phần cá nhân** | **57 / 60** |
