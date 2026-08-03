# Báo Cáo Cá Nhân — Lab 7: Embedding & Vector Store

**Họ tên:** Trương Công Cường
**Nhóm:** AETAODONG
**Ngày:** 2026-08-03

> **Nộp 1 bản / sinh viên.** Phần nhóm (lựa chọn tài liệu, thiết kế chiến lược, bộ câu hỏi đánh giá, demo) nộp chung 1 bản trong `REPORT_NHOM.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần cá nhân: 60** = Khởi động (5) + Hướng tiếp cận (10) + Hoàn thiện code (30) + Dự đoán độ tương tự (5) + Kết quả truy xuất của tôi (10).

---

## 1. Khởi động (Warm-up) — Cá nhân (5 điểm)

### Độ tương tự Cosine (Cosine Similarity) (Bài tập 1.1)

**Độ tương tự cosine cao (High cosine similarity) nghĩa là gì?**
> Hai vector embedding chỉ gần như cùng hướng trong không gian ngữ nghĩa, tức hai đoạn văn bản nói về cùng một ý/chủ đề — dù có thể dùng từ ngữ khác nhau.

**Ví dụ có độ tương tự CAO:**
- Câu A: "Miễn phí giao hàng cho thành viên Smember."
- Câu B: "Thành viên Smember không mất phí vận chuyển."
- Tại sao tương đồng: Cùng diễn đạt một sự thật (thành viên Smember được free ship) bằng hai cách nói khác nhau — embedding bắt được ngữ nghĩa chứ không chỉ từ khóa. (Đo thực tế bằng embedder local: **0.701**.)

**Ví dụ có độ tương tự THẤP:**
- Câu A: "Nhà bán phải cung cấp giấy chứng nhận đăng ký nhãn hiệu."
- Câu B: "Hôm nay trời mưa rất to ở Hà Nội."
- Tại sao khác: Hai câu không chia sẻ chủ đề, thực thể hay ngữ cảnh nào — vector gần như vuông góc. (Đo thực tế: **-0.081**.)

**Tại sao độ tương tự cosine (cosine similarity) được ưu tiên hơn khoảng cách Euclid (Euclidean distance) cho text embeddings?**
> Cosine chỉ so sánh *hướng* của vector, bỏ qua độ lớn — mà độ lớn của embedding thường phản ánh độ dài/tần suất từ chứ không phản ánh ý nghĩa. Nhờ vậy một câu ngắn và một đoạn dài cùng chủ đề vẫn được chấm là tương đồng, điều Euclid làm sai vì bị chi phối bởi khoảng cách tuyệt đối giữa hai vector.

### Bài toán tính toán Chunking (Bài tập 1.2)

**Tài liệu 10,000 ký tự, chunk_size=500, overlap=50. Bao nhiêu chunks?**
> Phép tính: số chunk = ⌈(10000 − 50) / (500 − 50)⌉ = ⌈9950 / 450⌉ = ⌈22.11⌉
> Đáp án: **23 chunks**

**Nếu độ chồng chéo (overlap) tăng lên 100, số lượng chunk thay đổi thế nào? Tại sao muốn độ chồng chéo nhiều hơn?**
> Số chunk tăng lên ⌈(10000 − 100)/(500 − 100)⌉ = ⌈9900/400⌉ = **25 chunks** (bước nhảy nhỏ hơn nên cần nhiều chunk hơn). Tăng overlap để một ý nằm vắt qua ranh giới chunk vẫn xuất hiện trọn vẹn trong ít nhất một chunk — giảm rủi ro câu trả lời bị "cắt đôi" khiến truy xuất trượt.

---

## 2. Hướng tiếp cận của tôi (My Approach) — Cá nhân (10 điểm)

### Các hàm chia nhỏ (Chunking Functions)

**`SentenceChunker.chunk`** — hướng tiếp cận:
> Dùng regex `(?<=[.!?])(?: |\n)` — lookbehind giữ nguyên dấu câu ở cuối mỗi câu, tách tại khoảng trắng/xuống dòng sau `.` `!` `?` (đúng spec: `". "`, `"! "`, `"? "`, `".\n"`). Sau khi tách, strip từng câu, bỏ chuỗi rỗng, rồi gộp mỗi `max_sentences_per_chunk` câu thành một chunk. Edge case: text rỗng/chỉ toàn khoảng trắng trả về `[]`; `max_sentences_per_chunk` được chặn dưới bằng 1 ngay trong `__init__`.

**`RecursiveChunker.chunk` / `_split`** — hướng tiếp cận:
> `_split` đệ quy: **base case** là `len(text) <= chunk_size` → trả về nguyên đoạn. Ngược lại thử dấu phân cách đầu tiên trong danh sách ưu tiên (`"\n\n"` → `"\n"` → `". "` → `" "` → `""`); nếu dấu không xuất hiện thì thử dấu tiếp theo; nếu hết dấu (hoặc gặp `""`) thì cắt cứng theo `chunk_size`. Điểm quan trọng: sau khi tách, các mảnh nhỏ liền kề được **gộp lại** (nối bằng đúng dấu phân cách đó) miễn không vượt `chunk_size` — tránh sinh chunk vụn từng từ khi rơi xuống separator `" "`.

### Lớp EmbeddingStore

**`add_documents` + `search`** — hướng tiếp cận:
> Mỗi document được chuẩn hóa thành record `{id, content, embedding, metadata}` qua `_make_record` (tự gắn `doc_id` vào metadata nếu thiếu) rồi append vào list in-memory; nếu môi trường có ChromaDB thì mirror thêm vào collection với id duy nhất. `search` embed câu hỏi rồi tính **dot product** với từng embedding đã lưu (vector đã chuẩn hóa nên dot = cosine), sort giảm dần theo score, trả về top-k dict có `content`, `metadata`, `score`.

**`search_with_filter` + `delete_document`** — hướng tiếp cận:
> **Lọc trước, tìm sau**: lọc record theo điều kiện "khớp tất cả cặp key-value" của `metadata_filter`, rồi mới chạy similarity search trên tập đã lọc — nhờ vậy top-k không bị chiếm chỗ bởi chunk sai vai trò. `delete_document` lọc bỏ mọi record có `metadata["doc_id"]` khớp và trả về True/False dựa trên việc kích thước store có giảm hay không.

### Tác tử KnowledgeBaseAgent

**`answer`** — hướng tiếp cận:
> Retrieve top-k chunk bằng `store.search`, ghép thành khối context đánh số `[1] (score=...) nội_dung` để truy vết được chunk nào đóng góp; prompt có chỉ thị "Answer the question using ONLY the context below. If the context does not contain the answer, say you don't know" nhằm ép grounding và giảm bịa đặt; cuối cùng gọi `llm_fn(prompt)` — LLM được inject từ ngoài nên test dùng stub, production cắm LLM thật đều được.

---

## 3. Hoàn thiện code (Core Implementation) — Cá nhân (30 điểm)

Vượt qua bộ kiểm thử là điều kiện tính điểm phần này.

### Kết Quả Kiểm Thử (Test Results)

```
$ pytest tests/ -v
============================= test session starts ==============================
platform darwin -- Python 3.11.4, pytest-9.1.1, pluggy-1.6.0
rootdir: /Users/truongcongcuong/Desktop/garage/AI_in_action/K4-Day07-AETAODONG
collected 42 items

tests/test_solution.py::TestProjectStructure::test_root_main_entrypoint_exists PASSED
tests/test_solution.py::TestProjectStructure::test_src_package_exists PASSED
tests/test_solution.py::TestClassBasedInterfaces::test_chunker_classes_exist PASSED
tests/test_solution.py::TestClassBasedInterfaces::test_mock_embedder_exists PASSED
tests/test_solution.py::TestFixedSizeChunker::test_chunks_respect_size PASSED
tests/test_solution.py::TestFixedSizeChunker::test_correct_number_of_chunks_no_overlap PASSED
tests/test_solution.py::TestFixedSizeChunker::test_empty_text_returns_empty_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_no_overlap_no_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_overlap_creates_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_returns_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_single_chunk_if_text_shorter PASSED
tests/test_solution.py::TestSentenceChunker::test_chunks_are_strings PASSED
tests/test_solution.py::TestSentenceChunker::test_respects_max_sentences PASSED
tests/test_solution.py::TestSentenceChunker::test_returns_list PASSED
tests/test_solution.py::TestSentenceChunker::test_single_sentence_max_gives_many_chunks PASSED
tests/test_solution.py::TestRecursiveChunker::test_chunks_within_size_when_possible PASSED
tests/test_solution.py::TestRecursiveChunker::test_empty_separators_falls_back_gracefully PASSED
tests/test_solution.py::TestRecursiveChunker::test_handles_double_newline_separator PASSED
tests/test_solution.py::TestRecursiveChunker::test_returns_list PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_documents_increases_size PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_more_increases_further PASSED
tests/test_solution.py::TestEmbeddingStore::test_initial_size_is_zero PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_content_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_score_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_sorted_by_score_descending PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_list PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_non_empty PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_returns_string PASSED
tests/test_solution.py::TestComputeSimilarity::test_identical_vectors_return_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_opposite_vectors_return_minus_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_orthogonal_vectors_return_0 PASSED
tests/test_solution.py::TestComputeSimilarity::test_zero_vector_returns_0 PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_counts_are_positive PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_each_strategy_has_count_and_avg_length PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_returns_three_strategies PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_filter_by_department PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_no_filter_returns_all_candidates PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_reduces_collection_size PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_false_for_nonexistent_doc PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_true_for_existing_doc PASSED

============================== 42 passed in 0.03s ==============================
```

**Số lượng bài test vượt qua (pass):** 42 / 42

---

## 4. Dự đoán độ tương tự (Similarity Predictions) — Cá nhân (5 điểm)

Đo bằng `compute_similarity()` với embedder local `paraphrase-multilingual-MiniLM-L12-v2`:

| Cặp | Câu A | Câu B | Dự đoán | Điểm thực tế | Đúng? |
|------|-----------|-----------|---------|--------------|-------|
| 1 | Khách hàng được đổi trả hàng trong 30 ngày. | Người mua có thể trả lại sản phẩm trong vòng một tháng. | cao | 0.537 | Một phần |
| 2 | Miễn phí giao hàng cho thành viên Smember. | Thành viên Smember không mất phí vận chuyển. | cao | 0.701 | Đúng |
| 3 | Nhà bán phải cung cấp giấy chứng nhận đăng ký nhãn hiệu. | Hôm nay trời mưa rất to ở Hà Nội. | thấp | -0.081 | Đúng |
| 4 | Tiki bảo mật thông tin cá nhân của khách hàng. | CellphoneS xuất hóa đơn VAT điện tử cho mọi đơn hàng. | thấp | 0.166 | Đúng |
| 5 | Thanh toán qua cổng OnePay hỗ trợ thẻ Visa và MasterCard. | Cổng OnePay chấp nhận thanh toán bằng thẻ quốc tế. | cao | 0.789 | Đúng |

**Kết quả nào bất ngờ nhất? Điều này nói gì về cách embeddings biểu diễn ý nghĩa?**
> Bất ngờ nhất là cặp 1 chỉ đạt 0.537 dù hai câu là paraphrase gần như hoàn hảo — thấp hơn cả cặp 2 (0.701) vốn cũng là paraphrase. Lý do khả dĩ: "30 ngày" và "một tháng" là hai cách biểu diễn số liệu khác nhau về mặt token, và model đa ngữ cỡ nhỏ không quy đổi được đơn vị thời gian. Bài học: embedding nắm tốt chủ đề/ngữ cảnh nhưng yếu với suy luận số học-đơn vị; khi thiết kế câu hỏi benchmark nên giữ nguyên cách diễn đạt số liệu của tài liệu gốc.

---

## 5. Kết quả truy xuất của tôi (Competition Results) — Cá nhân (10 điểm)

Chiến lược của tôi: **HeadingChunker (custom, chia theo đề mục, max 800 ký tự)** — 135 chunks, embedder local. Chạy 5 câu hỏi chung của nhóm (xem `REPORT_NHOM.md`), tái lập bằng `python3 scripts/run_benchmark.py`:

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời hạn đổi mới miễn phí điện thoại CellphoneS? | Mục thời gian & điều kiện đổi trả (`cellphones-huy-giao-dich-doi-tra`) | 0.709 | CÓ (rank 1) | Đổi mới miễn phí trong 30 ngày theo bảng thời gian đổi trả (demo LLM — prompt chứa đúng chunk gold) |
| 2 | Ai được miễn phí vận chuyển tại CellphoneS? | Mục thanh toán OnePay (`cellphones-thanh-toan-onepay`) | 0.660 | KHÔNG ở top-1 — chunk đúng ở rank 3 | Thành viên Smem/SVip được miễn phí mọi đơn (chunk gold vẫn trong context top-3) |
| 3 | CellphoneS dùng loại hóa đơn nào, lưu bao lâu? | Đoạn mở đầu quy định hóa đơn (`cellphones-quy-dinh-hoa-don`) | 0.742 | CÓ (rank 1) | Hóa đơn VAT điện tử 100% hàng hóa, lưu trữ 10 năm |
| 4 | Tiki lưu thông tin cá nhân đến khi nào? | Chính sách bảo vệ TTCN, mục thời gian lưu trữ (`tiki-bao-ve-thong-tin-ca-nhan`) | 0.746 | CÓ (rank 1) | Đến khi khách hàng yêu cầu hủy bỏ hoặc tự hủy qua tài khoản |
| 5 | Chứng từ cho nhà bán chủ sở hữu nhãn hiệu? (filter `customer_role=seller`) | Bảng hồ sơ pháp lý theo nhóm nhà bán (`tiki-ho-so-phap-ly`) | 0.780 | CÓ (rank 1) | Giấy chứng nhận đăng ký nhãn hiệu hoặc Quyết định chấp nhận đơn hợp lệ |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** 5 / 5

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Từ kết quả của Khiêm (FixedSize 250): chunk nhỏ không đồng nghĩa truy xuất chính xác hơn — ngược lại mất 2/5 câu vì bảng biểu bị cắt đứt. Từ Hưng (FixedSize 500 baseline): chiến lược "ngây thơ" nhưng ổn định vẫn đạt 5/5 hit, nhắc tôi rằng phải luôn đo baseline trước khi kết luận chiến lược phức tạp hơn là tốt hơn.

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
