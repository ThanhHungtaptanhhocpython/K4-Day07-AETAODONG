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

**Chiến lược Giai đoạn 2 (nhóm phân công — Thành viên 5)** — hướng tiếp cận:
> Dùng `FixedSizeChunker(chunk_size=250, overlap=30)` (đã có sẵn) làm chiến lược **chunk cỡ nhỏ** để thí nghiệm trade-off. Không viết chunker mới; chỉ truyền tham số nhỏ vào `build_knowledge_base(chunker=...)`. Giả thuyết: chunk nhỏ làm embedding "đậm đặc" một ý → định vị tốt câu hỏi tập trung; đánh đổi là mất ngữ cảnh khi câu trả lời trải dài (xác nhận ở Phần 5: câu 1 và câu 5 bị chunk gần đúng chiếm top-1).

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
$ LAB_SOLUTION_PACKAGE=src.NguyenTheKhiem_2A202601036 pytest tests/ -q
..........................................                               [100%]
42 passed in 0.04s
```

(Đủ 42 hạng mục: FixedSizeChunker, SentenceChunker, RecursiveChunker,
ChunkingStrategyComparator, compute_similarity, EmbeddingStore —
add/search/search_with_filter/delete_document, KnowledgeBaseAgent.)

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

> **Chiến lược của tôi (nhóm phân công — Thành viên 5):** `FixedSizeChunker(chunk_size=250, overlap=30)` — chunk cỡ nhỏ. Giả thuyết: chunk nhỏ giúp embedding "đậm đặc" chủ đề, tăng độ chính xác định vị; đánh đổi là dễ mất ngữ cảnh khi câu trả lời trải dài. Embedder: `paraphrase-multilingual-MiniLM-L12-v2` (`EMBEDDING_PROVIDER=local`). Bộ tài liệu `data/chinh-sach-tmdt/` (10 tài liệu CellphoneS + Tiki), tổng **374 chunk**. Câu 5 dùng `search_with_filter(metadata_filter={"customer_role":"seller"})`. Chạy lại: `EMBEDDING_PROVIDER=local python -m src.NguyenTheKhiem_2A202601036.benchmark`.

| # | Câu hỏi (Query) | Top-1 Chunk truy xuất được (tóm tắt) | Điểm Score | Có liên quan không? (Relevant) | Câu trả lời của Agent (tóm tắt) |
|---|-------|--------------------------------|-------|-----------|------------------------|
| 1 | Thời gian đổi trả điện thoại tại CellphoneS là bao nhiêu ngày? | `cellphones-giao-hang` — hỗ trợ phí vận chuyển/lỗi | 0.688 | ⚠️ Top-1 lệch; doc đổi trả (`cellphones-huy-giao-dich-doi-tra`) ở top-2 | Nhắc hỗ trợ lỗi 15 ngày, chưa trúng bảng "35 ngày" |
| 2 | Làm sao để hủy đơn hàng đã đặt ở CellphoneS? | `cellphones-giao-hang` — kiểm tra/niêm phong hộp hàng | 0.755 | ⚠️ Liên quan gián tiếp (nhận hàng); mục "hủy giao dịch" ở top-3 | Hướng dẫn kiểm tra/từ chối nhận hàng + hotline |
| 3 | CellphoneS hỗ trợ thanh toán qua cổng nào? | `cellphones-thanh-toan-onepay` — tích hợp cổng OnePay | 0.755 | ✅ Chính xác | Nêu đúng CellphoneS tích hợp cổng OnePay |
| 4 | Tiki bảo vệ thông tin cá nhân của người tiêu dùng như thế nào? | `tiki-bao-ve-thong-tin-ca-nhan` — mở đầu chính sách bảo mật | 0.871 | ✅ Chính xác | Trích đúng chính sách bảo vệ thông tin cá nhân |
| 5 | Người bán cần chuẩn bị hồ sơ pháp lý gì để đăng bán trên Tiki? *(lọc seller)* | `tiki-quyen-nghia-vu-nha-ban` — gian lận/xác minh Nhà Bán | 0.802 | ⚠️ Đúng nhóm seller nhưng top-1 lệch; doc `tiki-ho-so-phap-ly` ở top-2 | Trả về điều khoản Nhà Bán, chưa trúng hồ sơ pháp lý ở top-1 |

**Bao nhiêu câu hỏi trả về chunk có liên quan trong top-3?** **5 / 5** (câu 3, 4 đúng ngay top-1; câu 1, 2, 5 có chunk đúng nằm ở top-2/top-3 nhưng top-1 bị chunk "gần đúng" chiếm chỗ).

**Nhận xét retrieval (chiến lược chunk nhỏ 250/30):**
- **Điểm mạnh:** câu 3 (OnePay) và câu 4 (bảo mật Tiki) trúng top-1 với score cao (0.76–0.87) — chunk nhỏ giúp định vị tốt câu hỏi tập trung một ý.
- **Điểm yếu (đánh đổi của chunk nhỏ):** câu 1 và câu 5, chunk đúng bị **chunk "gần đúng" cùng chủ đề chiếm mất top-1** — vì 250 ký tự quá ngắn, một chunk không chứa đủ ngữ cảnh (số ngày đổi trả, danh mục hồ sơ) nên điểm tương đồng bị san đều. Đây đúng là trade-off "độ chính xác định vị vs. độ đầy đủ ngữ cảnh" mà chiến lược chunk nhỏ đặt ra.
- **Câu 5 — lọc metadata:** `customer_role=seller` giúp thu hẹp về đúng 5 tài liệu người bán; nhưng trong nhóm đó, chunk nhỏ vẫn để điều khoản "quyền/nghĩa vụ Nhà Bán" vượt lên trên "hồ sơ pháp lý". Cho thấy lọc metadata cần đi kèm chunk đủ ngữ cảnh mới trúng top-1.

**Điều hay nhất tôi học được từ thành viên khác / nhóm khác (qua demo):**
> Điều rõ nhất khi so cùng bộ tài liệu và cùng embedder: **ranh giới chunk trùng ranh giới ngữ nghĩa quan trọng hơn kích thước chunk**. Chiến lược `HeadingChunker` của Trương Công Cường (135 chunk) đạt 10/10 với 4/5 rank-1, trong khi chiến lược chunk nhỏ 250/30 của tôi (374 chunk) chỉ 2/5 trúng top-1 — vì cắt 250 ký tự làm đứt bảng thời hạn đổi trả (câu 1) và tách danh mục hồ sơ pháp lý (câu 5), khiến chunk "gần đúng" chiếm mất top-1. Bài học cho bản thân: chunk nhỏ chỉ lợi khi câu trả lời gói gọn trong một ý; với văn bản chính sách có bảng/điều khoản dài, nên ưu tiên chiến lược khai thác cấu trúc (heading/recursive) để giữ trọn ngữ cảnh. Tôi cũng học được từ nhóm rằng **không có chiến lược thắng tuyệt đối** — Heading mạnh ở câu 1/3/4/5 nhưng lại yếu ở câu 2 (chỉ rank-3), nơi FixedSize-500 đều đặn hơn.

---

## Tự Đánh Giá (Phần Cá Nhân)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Khởi động (Warm-up) | 5 / 5 |
| Hướng tiếp cận của tôi (My Approach) | 10 / 10 |
| Hoàn thiện code (Core Implementation — tests) | 30 / 30 (42/42 test pass) |
| Dự đoán độ tương tự (Similarity Predictions) | 5 / 5 (4/5 dự đoán đúng) |
| Kết quả truy xuất của tôi (Competition Results) | 7 / 10 (5/5 câu có chunk liên quan top-3; chỉ 2/5 đúng top-1 — trade-off của chunk nhỏ) |
| **Tổng phần cá nhân** | **57 / 60** |
