# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Đỗ Đức Tiến
**Nhóm:** AETAODONG
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Nghĩa là hai vector embedding gần như song song cùng chiều — mô hình đánh giá hai văn bản mang nội dung tương đương nhau, dù câu chữ có thể hoàn toàn khác.

**Ví dụ có độ tương tự CAO:**
- Câu A: "Khách được hoàn tiền khi trả hàng hợp lệ."
- Câu B: "Hoàn tiền sẽ được thực hiện nếu hàng trả đúng điều kiện."
- Tại sao tương đồng: Cùng mô tả quy tắc hoàn tiền có điều kiện, chỉ đảo cấu trúc câu. Đo thực tế bằng embedder local: **0.816**.

**Ví dụ có độ tương tự THẤP:**
- Câu A: "Điều kiện đăng ký gian hàng trên sàn TMĐT."
- Câu B: "Cách nấu phở bò truyền thống Hà Nội."
- Tại sao khác: Chủ đề hoàn toàn không liên quan (thương mại điện tử vs. ẩm thực). Đo thực tế: **0.071**.

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine chuẩn hóa theo độ lớn vector nên chỉ đo sự tương đồng về hướng (ngữ nghĩa); Euclid trộn lẫn cả khác biệt về magnitude — vốn phụ thuộc độ dài văn bản chứ không phản ánh nghĩa — nên kém tin cậy khi so câu ngắn với đoạn dài.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> Phép tính: mỗi bước tiến 500 − 50 = 450 ký tự; số chunk = ⌈(10000 − 50)/450⌉ = ⌈22.11⌉
> Đáp án: **23 chunks**

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Bước tiến còn 400 → ⌈(10000 − 100)/400⌉ = **25 chunks**, tức nhiều chunk hơn. Overlap lớn giúp các ý vắt qua ranh giới chunk không bị mất ngữ cảnh — đặc biệt quan trọng với văn bản chính sách nơi điều kiện và ngoại lệ thường nằm sát nhau.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

Giải thích cách tiếp cận của bạn khi lập trình (implement) các phần chính trong gói `src`.

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Regex `(?<=[.!?])(?: |\n)` tách văn bản tại khoảng trắng/xuống dòng đứng sau dấu kết câu, nhờ lookbehind nên dấu câu vẫn nằm lại cuối câu. Các câu được strip, loại rỗng rồi gom theo `max_sentences_per_chunk`. Edge case: text rỗng → `[]`; tham số nhỏ hơn 1 bị ép về 1.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> Thuật toán thử từng separator theo thứ tự ưu tiên (đoạn → dòng → câu → từ → cắt cứng). Base case là đoạn đã ≤ `chunk_size`. Nếu separator hiện tại không có trong text thì chuyển sang separator kế; sau khi tách, các mảnh liền kề được gộp lại (nối bằng chính separator đó) miễn không vượt `chunk_size` để tránh chunk quá vụn.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Lưu in-memory dạng list record `{id, content, embedding, metadata}`; embedding tính một lần lúc thêm tài liệu. Khi search, embed query rồi tính dot product với từng record (vector chuẩn hóa nên tương đương cosine), sắp xếp giảm dần theo score và cắt top-k.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> Lọc metadata **trước** khi tính similarity: chỉ record khớp toàn bộ cặp key-value trong filter mới được đưa vào vòng so khớp, nên top-k không bị chunk sai vai trò chiếm chỗ. `delete_document` lọc bỏ record theo `doc_id` và trả về True/False theo việc store có thay đổi kích thước.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Truy xuất top-k chunk, ghép thành khối context có đánh số và score để truy vết, thêm chỉ thị buộc LLM chỉ dùng context được cung cấp (nếu thiếu thông tin phải nói không biết), rồi gọi `llm_fn(prompt)`. Nhờ inject `llm_fn` từ ngoài, có thể cắm demo LLM khi test và LLM thật khi demo.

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
| 1 | Khách được hoàn tiền khi trả hàng hợp lệ. | Hoàn tiền sẽ được thực hiện nếu hàng trả đúng điều kiện. | cao | 0.816 | Đúng |
| 2 | Giao hàng tiêu chuẩn mất từ 2 đến 4 ngày. | Thời gian vận chuyển thông thường là vài ngày. | cao | 0.749 | Đúng |
| 3 | OTP không được chia sẻ cho bất kỳ ai. | Không cung cấp mã OTP cho người khác. | cao | 0.762 | Đúng |
| 4 | Điều kiện đăng ký gian hàng trên sàn TMĐT. | Cách nấu phở bò truyền thống Hà Nội. | thấp | 0.071 | Đúng |
| 5 | Hóa đơn VAT được gửi qua email. | Sản phẩm cồng kềnh giao bằng xe tải. | thấp | 0.168 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Cặp 2 gây bất ngờ theo hướng tích cực: "từ 2 đến 4 ngày" và "vài ngày" là hai cách diễn đạt lượng rất khác nhau (số cụ thể vs. từ mơ hồ) nhưng vẫn đạt 0.749 — model tổng quát hóa được khái niệm "khoảng thời gian giao hàng ngắn". Kết hợp với cặp 3 (phủ định kép "không được chia sẻ"/"không cung cấp" vẫn khớp 0.762), có thể thấy embedding biểu diễn ý định tổng thể của câu thay vì so khớp từng từ.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chiến lược của tôi: **RecursiveChunker (chunk_size=500)** — 193 chunks, embedder local. Chạy 5 câu hỏi chung của nhóm (xem `REPORT_NHOM.md`), tái lập bằng `python3 scripts/run_benchmark.py`:

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn đổi mới miễn phí điện thoại CellphoneS? | Đoạn hỗ trợ phí vận chuyển 2 đầu khi đổi trả (`cellphones-giao-hang`) | 0.726 | Top-1 gần đúng chủ đề — chunk gold ở rank 2 | Đổi mới miễn phí trong 30 ngày (chunk gold trong top-3) |
| 2 | Ai được miễn phí vận chuyển tại CellphoneS? | Mục giá bán và giao hàng theo khu vực (`cellphones-giao-hang`) | 0.700 | CÓ (rank 1) | Thành viên Smem/SVip được miễn phí mọi đơn hàng |
| 3 | CellphoneS dùng loại hóa đơn nào, lưu bao lâu? | Đoạn lưu ý hoàn tiền (`cellphones-giao-hang`) | 0.730 | Top-1 chưa đúng — chunk gold ở rank 2 | Hóa đơn VAT điện tử, lưu trữ 10 năm (chunk gold trong top-3) |
| 4 | Tiki lưu thông tin cá nhân đến khi nào? | Điều khoản xử lý gian lận nhà bán (`tiki-quyen-nghia-vu-nha-ban`) | 0.767 | Top-1 chưa đúng — chunk gold ở rank 2 | Đến khi khách yêu cầu hủy bỏ hoặc tự hủy (chunk gold trong top-3) |
| 5 | Chứng từ cho nhà bán chủ sở hữu nhãn hiệu? (filter `customer_role=seller`) | Bảng hồ sơ pháp lý theo nhóm nhà bán (`tiki-ho-so-phap-ly`) | 0.780 | CÓ (rank 1) | Giấy chứng nhận đăng ký nhãn hiệu hoặc Quyết định chấp nhận đơn hợp lệ |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 5 / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Recursive của tôi đạt 5/5 hit nhưng chỉ 2/5 câu có chunk gold ở rank 1, trong khi Heading của Cường đạt 4/5 rank-1 — cho thấy "có trong top-3" và "đứng đầu" là hai mức chất lượng khác nhau, và ranh giới chunk theo đề mục giúp embedding phân biệt điều khoản tốt hơn ranh giới theo đoạn văn thuần túy.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 9 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 |
| Kết quả truy xuất của tôi (Competition Results) | 9 / 10 |
| **Tổng phần cá nhân** | **58 / 60** |
