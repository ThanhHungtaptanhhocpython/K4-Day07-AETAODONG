# Báo Cáo Nhóm — Lab 7: Embedding & Vector Store

**Nhóm:** AETAODONG
**Thành viên:** Trương Công Cường, Phạm Thanh Hưng, Võ Quốc Huy, Đỗ Đức Tiến, Nguyễn Thế Khiêm
**Ngày:** 2026-08-03

> **Nộp 1 bản / nhóm.** Phần cá nhân (hướng tiếp cận, kết quả riêng, dự đoán…) mỗi thành viên nộp riêng trong `REPORT_CANHAN.md`. Chi tiết thang điểm: `docs/SCORING.md`.

**Tổng điểm phần nhóm: 40** = Lựa chọn tài liệu (10) + Thiết kế chiến lược (15) + Chất lượng truy xuất (10) + Thuyết trình (5).

---

## 1. Lựa chọn tài liệu (Document Set Quality) — Nhóm (10 điểm)

### Phạm vi bộ tài liệu (Scope)

**Chủ đề (cố định theo lớp K4):** Chính sách thương mại điện tử / hỗ trợ khách hàng (thanh toán, đổi trả, giao hàng, quyền riêng tư, điều kiện người bán…).

**Phạm vi cụ thể nhóm tập trung:**
> Chính sách người mua của CellphoneS (đổi trả, giao hàng, thanh toán, hóa đơn) + điều kiện người bán và bảo mật của sàn Tiki — cho phép so sánh truy xuất giữa hai vai trò buyer/seller trên cùng corpus.

### Danh sách tài liệu (Data Inventory)

| # | Tên tài liệu | Nguồn (Source URL) | Ngày lấy / Phiên bản | Số ký tự | Metadata đã gán |
|---|--------------|------------|--------------------|----------|-----------------|
| 1 | Chính sách giao hàng CellphoneS | https://cellphones.com.vn/chinh-sach-giao-hang | 2026-08-03 / not-stated | 11.624 | buyer / shipping / vi |
| 2 | Huỷ giao dịch & đổi trả CellphoneS | https://cellphones.com.vn/quy-che-hoat-dong-ung-dung-cellphones/chinh-sach-doi-tra | 2026-08-03 / not-stated | 4.016 | buyer / returns / vi |
| 3 | Quy định hóa đơn CellphoneS | https://cellphones.com.vn/quy-dinh-ve-hoa-don-khi-mua-hang-cellphones | 2026-08-03 / not-stated | 1.212 | buyer / payment / vi |
| 4 | Thanh toán qua cổng OnePay | https://cellphones.com.vn/huong-dan-mua-hang-va-thanh-toan-qua-cong-onepay | 2026-08-03 / not-stated | 3.653 | buyer / payment / vi |
| 5 | Bảo vệ thông tin cá nhân Tiki (PDF chính thức) | https://tiki.vn/_mobile-next/static/docs/TIKI_Chinh_sach_bao_ve_thong_tin_ca_nhan_nguoi_tieu_dung_VN_23082024.pdf | 2026-08-03 / 2022-02-14 | 6.944 | buyer / privacy / vi |
| 6 | Bảo vệ an toàn tài khoản Nhà Bán Tiki | https://hocvien.tiki.vn/faq/huong-dan-bao-ve-an-toan-cho-tai-khoan-nha-ban/ | 2026-08-03 / not-stated | 1.767 | seller / privacy / vi |
| 7 | Hướng dẫn đăng bán sản phẩm trên Tiki | https://hocvien.tiki.vn/faq/tao-moi-1-san-pham/ | 2026-08-03 / not-stated | 13.246 | seller / seller-listing / vi |
| 8 | Quy định hồ sơ pháp lý khi đăng bán trên Tiki | https://hocvien.tiki.vn/faq/danh-muc-yeu-cau-ve-ho-so-phap-ly-nha-ban-hang-va-hang-hoa/ | 2026-08-03 / not-stated | 27.755 | seller / seller-listing / vi |
| 9 | Quyền và nghĩa vụ của Nhà Bán và Tiki | https://hocvien.tiki.vn/faq/quyen-va-nghia-vu-cua-nha-ban-va-tiki/ | 2026-08-03 / not-stated | 5.598 | seller / seller-terms / vi |
| 10 | Tiêu chuẩn sản phẩm kinh doanh trên Tiki | https://hocvien.tiki.vn/faq/quy-dinh-ve-tieu-chuan-san-pham-kinh-doanh-tren-tiki/ | 2026-08-03 / not-stated | 5.431 | seller / seller-listing / vi |

**Danh sách kiểm tra quản trị dữ liệu (Data governance checklist):**
- [x] Tập tài liệu (Corpus) chỉ chứa nguồn công khai/được phép dùng và không chứa dữ liệu cá nhân, thông tin đăng nhập hoặc tài liệu nội bộ. *(Crawl bằng `scripts/fetch_public_pages.py` có kiểm tra robots.txt; TGDĐ/FPT Shop chặn crawl nên nhóm đổi nguồn. Trang JS động không lấy được nội dung đã bị loại.)*
- [x] Mỗi tài liệu có `source_url`, `retrieved_at`, `document_version` (hoặc ngày hiệu lực) trong metadata. *(Xem front matter từng file + `data/chinh-sach-tmdt/sources.csv`.)*

### Cấu trúc Metadata (Metadata Schema)

| Trường metadata | Kiểu | Ví dụ giá trị | Tại sao hữu ích cho truy xuất (retrieval)? |
|----------------|------|---------------|-------------------------------|
| `customer_role` | str | `buyer` / `seller` / `both` | Bắt buộc theo K4; lọc câu hỏi theo vai trò, tránh chunk của người mua lẫn vào câu hỏi cho người bán |
| `category` | str | `returns`, `shipping`, `payment`, `privacy`, `seller-listing`, `seller-terms` | Thu hẹp không gian tìm kiếm theo chủ đề chính sách |
| `language` | str | `vi` | Sẵn sàng lọc khi corpus mở rộng đa ngữ |
| `source_url` | str | URL trang gốc | Truy vết câu trả lời về nguồn — kiểm chứng gold answer |
| `retrieved_at` | date | `2026-08-03` | Kiểm tra độ mới của dữ liệu |
| `document_version` | str | `2022-02-14` / `not-stated` | Biết phiên bản/ngày hiệu lực của chính sách |
| `doc_id`, `chunk_index` | str, int | `tiki-ho-so-phap-ly`, `3` | Gắn tự động bởi `ingest.py`; phục vụ `delete_document()` và định vị chunk |

---

## 2. Thiết kế chiến lược (Strategy Design) — Nhóm (15 điểm)

> Mỗi thành viên thử **một chiến lược khác nhau** trên cùng bộ tài liệu; nhóm tổng hợp và so sánh ở đây. Toàn bộ thí nghiệm chạy bằng embedder local `paraphrase-multilingual-MiniLM-L12-v2` (không dùng mock), script tái lập: `scripts/run_benchmark.py`.

### Phân tích đường cơ sở (Baseline Analysis)

Chạy `ChunkingStrategyComparator().compare()` (chunk_size=500) trên 3 tài liệu:

| Tài liệu | Chiến lược (Strategy) | Số lượng Chunk | Độ dài trung bình | Giữ được ngữ cảnh không? |
|-----------|----------|-------------|------------|-------------------|
| cellphones-giao-hang | FixedSizeChunker (`fixed_size`) | 24 | 484.3 | Một phần — cắt giữa mục Hỏi-Đáp |
| cellphones-giao-hang | SentenceChunker (`by_sentences`) | 30 | 384.7 | Tốt với đoạn văn, kém với bảng/danh sách |
| cellphones-giao-hang | RecursiveChunker (`recursive`) | 28 | 413.2 | Tốt — ưu tiên ngắt theo đoạn |
| cellphones-huy-giao-dich-doi-tra | FixedSizeChunker | 9 | 446.2 | Một phần — cắt ngang bảng thời gian đổi trả |
| cellphones-huy-giao-dich-doi-tra | SentenceChunker | 8 | 499.8 | Kém — bảng ít dấu chấm câu nên chunk gộp lộn xộn |
| cellphones-huy-giao-dich-doi-tra | RecursiveChunker | 10 | 399.8 | Tốt |
| tiki-quyen-nghia-vu-nha-ban | FixedSizeChunker | 12 | 466.5 | Một phần |
| tiki-quyen-nghia-vu-nha-ban | SentenceChunker | 16 | 346.4 | Tốt — văn bản dạng liệt kê câu ngắn |
| tiki-quyen-nghia-vu-nha-ban | RecursiveChunker | 13 | 428.8 | Tốt |

### Chiến lược của từng thành viên

**Thành viên 1 — Trương Công Cường**
- **Loại chiến lược:** Custom — `HeadingChunker` (chia theo đề mục, max 800 ký tự) *(đáp ứng quy tắc K4: ít nhất một thành viên chia theo điều/khoản/heading)*
- **Mô tả & lý do chọn cho chủ đề này:** Tài liệu chính sách TMĐT có cấu trúc đề mục rất rõ (`##`, `I.`, `1.`, `2.1`, `a)`...), mỗi đề mục thường là một điều khoản trọn vẹn gồm điều kiện + ngoại lệ. Chia theo đề mục rồi gộp các mục nhỏ liền kề (≤800 ký tự) giữ nguyên ngữ cảnh điều khoản; mục quá dài fallback về FixedSize.
- **Code snippet:**
```python
class HeadingChunker:
    HEADING = re.compile(r"^(#{1,4} |[IVX]+\. |\d+(\.\d+)*[\.\)] |[a-e][\.\)] )", re.MULTILINE)

    def __init__(self, max_chars: int = 800) -> None:
        self.max_chars = max_chars
        self._fallback = FixedSizeChunker(chunk_size=max_chars, overlap=50)

    def chunk(self, text: str) -> list[str]:
        positions = [m.start() for m in self.HEADING.finditer(text)]
        if not positions:
            return self._fallback.chunk(text.strip())
        if positions[0] != 0:
            positions.insert(0, 0)
        sections = [text[s:e].strip() for s, e in zip(positions, positions[1:] + [len(text)]) if text[s:e].strip()]
        chunks, current = [], ""
        for section in sections:
            if len(section) > self.max_chars:
                if current:
                    chunks.append(current); current = ""
                chunks.extend(self._fallback.chunk(section)); continue
            candidate = f"{current}\n\n{section}" if current else section
            if len(candidate) <= self.max_chars:
                current = candidate
            else:
                chunks.append(current); current = section
        if current:
            chunks.append(current)
        return chunks
```

**Thành viên 2 — Phạm Thanh Hưng**
- **Loại chiến lược:** `FixedSizeChunker(chunk_size=500, overlap=50)` — baseline chuẩn của lab
- **Mô tả & lý do chọn:** Làm mốc so sánh (baseline). Kích thước 500 đủ chứa trọn một mục chính sách trung bình; overlap 50 giảm rủi ro cắt đứt câu ở ranh giới chunk.

**Thành viên 3 — Võ Quốc Huy**
- **Loại chiến lược:** `SentenceChunker(max_sentences_per_chunk=4)`
- **Mô tả & lý do chọn:** Giả thuyết: chia theo ranh giới câu giữ trọn ý, phù hợp văn bản pháp lý viết thành câu hoàn chỉnh. Chọn 4 câu/chunk để độ dài chunk gần với baseline 500 ký tự.

**Thành viên 4 — Đỗ Đức Tiến**
- **Loại chiến lược:** `RecursiveChunker(chunk_size=500)`
- **Mô tả & lý do chọn:** Ưu tiên ngắt theo cấu trúc tự nhiên (`\n\n` → `\n` → `. ` → khoảng trắng), kỳ vọng cân bằng giữa giữ ngữ cảnh đoạn và kiểm soát kích thước chunk.

**Thành viên 5 — Nguyễn Thế Khiêm**
- **Loại chiến lược:** `FixedSizeChunker(chunk_size=250, overlap=30)` — chunk cỡ nhỏ
- **Mô tả & lý do chọn:** Giả thuyết: chunk nhỏ giúp embedding "đậm đặc" chủ đề hơn, tăng độ chính xác định vị. Thí nghiệm để kiểm tra trade-off giữa độ chính xác và độ đầy đủ ngữ cảnh.

### So Sánh Giữa Các Thành Viên

Kết quả 5 câu hỏi benchmark (hit = chunk của tài liệu chứa gold answer nằm trong top-3):

| Thành viên | Chiến lược (Strategy) | Điểm truy xuất (/10) | Điểm mạnh | Điểm yếu |
|-----------|----------|----------------------|-----------|----------|
| Cường | Heading custom (800) | 10 (5/5 hit, 4/5 rank-1) | Chunk trùng ranh giới điều khoản → top-1 chính xác nhất; ít chunk nhất (135) | Phụ thuộc tài liệu có đề mục; câu hỏi giao hàng chỉ đạt rank 3 |
| Hưng | FixedSize 500/50 | 10 (5/5 hit) | Ổn định trên mọi loại văn bản, không cần giả định cấu trúc | Top-1 đôi khi là chunk "gần đúng" của tài liệu khác cùng chủ đề |
| Huy | Sentence 4 câu | 8 (4/5 hit) | Chunk dễ đọc, mạch lạc với văn bản dạng câu | Trượt câu 1: bảng thời gian đổi trả ít dấu câu → bị gộp sai |
| Tiến | Recursive 500 | 10 (5/5 hit) | Ngắt theo đoạn tự nhiên, kết quả đều | Nhiều chunk hơn (193); rank-1 ít hơn Heading |
| Khiêm | FixedSize 250/30 | 6 (3/5 hit) | Định vị tốt câu hỏi tập trung 1 ý (câu 5) | Chunk quá nhỏ mất ngữ cảnh: trượt câu 1 và câu 3; số chunk gấp đôi (374) |

**Chiến lược nào tốt nhất cho chủ đề này? Tại sao?**
> HeadingChunker (chia theo đề mục) tốt nhất: 5/5 hit và 4/5 câu đạt rank-1, với số chunk ít nhất (135 so với 145–374). Văn bản chính sách được soạn theo điều khoản có đánh số, nên ranh giới đề mục trùng với ranh giới ngữ nghĩa — chunk chứa trọn "điều kiện + ngoại lệ" của một điều khoản, giúp embedding phân biệt rõ giữa các chủ đề. Ngược lại, chunk quá nhỏ (250) cắt đứt bảng biểu và điều khoản, mất 2/5 câu.

---

## 3. Câu hỏi đánh giá & Chất lượng truy xuất (Retrieval Quality) — Nhóm (10 điểm)

### Câu hỏi đánh giá & Câu trả lời chuẩn (nhóm thống nhất)

| # | Câu hỏi (Query) | Câu trả lời chuẩn (Gold Answer) | Chunk nào chứa thông tin? |
|---|-------|-------------------------------|--------------------------|
| 1 | Điện thoại mua tại CellphoneS được đổi mới miễn phí trong bao nhiêu ngày? | 30 ngày (bảng thời gian đổi trả theo loại sản phẩm) | `cellphones-huy-giao-dich-doi-tra`, mục "2.1 Thời gian đổi trả" |
| 2 | Ai được miễn phí vận chuyển khi mua hàng online tại CellphoneS? | Thành viên Smem và SVip được miễn phí vận chuyển mọi đơn hàng | `cellphones-giao-hang`, mục "e. Chi phí vận chuyển" |
| 3 | CellphoneS áp dụng loại hóa đơn nào và lưu trữ trong bao lâu? | Hóa đơn VAT điện tử cho 100% hàng hóa bán ra, lưu trữ 10 năm theo quy định pháp luật | `cellphones-quy-dinh-hoa-don`, đoạn mở đầu |
| 4 | Tiki lưu trữ thông tin cá nhân của khách hàng đến khi nào? | Đến khi khách hàng yêu cầu hủy bỏ hoặc tự đăng nhập và thực hiện hủy bỏ; luôn được bảo mật trên máy chủ Tiki | `tiki-bao-ve-thong-tin-ca-nhan`, mục "4. Thời gian lưu trữ" |
| 5 | Nhà bán là chủ sở hữu nhãn hiệu cần nộp chứng từ gì khi đăng bán trên Tiki? **(dùng `metadata_filter={"customer_role": "seller"}`)** | Giấy chứng nhận đăng ký nhãn hiệu hoặc Giấy quyết định chấp nhận đơn hợp lệ | `tiki-ho-so-phap-ly`, bảng "Nhóm Nhà Bán — Chứng từ cần cung cấp" |

### Tổng hợp chất lượng truy xuất của nhóm

> Cách chấm (theo `docs/SCORING.md`): **2 điểm/câu** — top-3 chứa chunk liên quan + agent trả lời đúng (2), có liên quan nhưng thiếu/không ở top-1 (1), không có trong top-3 (0).

| # | Câu hỏi | Chiến lược tốt nhất cho câu này | Có chunk liên quan trong top-3? | Ghi chú |
|---|---------|-------------------------------|-------------------------------|---------|
| 1 | Thời hạn đổi mới CellphoneS | Heading (rank 1, score 0.709) | CÓ (3/5 chiến lược) | Sentence và FixedSize-250 trượt do bảng bị cắt |
| 2 | Miễn phí vận chuyển | FixedSize-500 / Sentence / Recursive (rank 1) | CÓ (5/5 chiến lược) | Heading chỉ đạt rank 3 — mục phí vận chuyển bị gộp cùng mục khác |
| 3 | Loại hóa đơn & thời gian lưu | Heading / Sentence (rank 1, 0.742) | CÓ (4/5) | FixedSize-250 trượt — thông tin nằm rải 2 chunk |
| 4 | Thời gian lưu thông tin cá nhân | FixedSize-500 (rank 1, 0.818 — score cao nhất benchmark) | CÓ (5/5) | Chunk chứa nguyên mục "4. Thời gian lưu trữ" |
| 5 | Chứng từ chủ sở hữu nhãn hiệu (filter seller) | Mọi chiến lược đều rank 1 (0.78) | CÓ (5/5) | Câu hỏi từ vựng đặc thù → dễ cho embedding |

**Lọc bằng metadata có giúp ích không? Ở câu hỏi nào?**
> Ở câu 5, kết quả có/không filter giống hệt nhau vì các tài liệu seller vốn đã áp đảo về ngữ nghĩa cho câu hỏi này — filter không đổi thứ hạng nhưng đóng vai trò **bảo hiểm**: nó loại hẳn khả năng chunk buyer (ví dụ chính sách đổi trả người mua) lọt vào top-3. Filter sẽ phát huy rõ hơn khi corpus có tài liệu cùng chủ đề cho cả hai vai trò (ví dụ "đổi trả" cho buyer lẫn quy trình RMA cho seller); bài học là filter nên bật mặc định cho câu hỏi có vai trò xác định.

---

## 4. Thuyết trình (Demo) & Bài học nhóm — Nhóm (5 điểm)

**Những phân tích (insights) hay nhất nhóm sẽ trình bày:**
> 1. Ranh giới chunk trùng ranh giới ngữ nghĩa (đề mục/điều khoản) quan trọng hơn kích thước chunk: Heading 135 chunk thắng FixedSize-250 374 chunk cả về hit lẫn rank.
> 2. Cùng một chiến lược có thể thắng câu này thua câu khác: Heading rank-1 ở câu 1/3/4/5 nhưng chỉ rank-3 ở câu 2, trong khi FixedSize-500 đều đặn rank 1-2 ở mọi câu — không có chiến lược "thắng tuyệt đối".
> 3. Chunk quá nhỏ là con dao hai lưỡi: FixedSize-250 trượt 2/5 câu vì bảng biểu và điều khoản bị cắt đứt ngữ cảnh.

**Bài học rút ra khi so sánh trong nhóm:**
> Cùng bộ tài liệu, cùng embedder, chỉ khác cách chia chunk mà tỉ lệ hit dao động từ 3/5 đến 5/5 — chunking là biến số lớn nhất của chất lượng truy xuất trong bài này. Văn bản chính sách tiếng Việt có cấu trúc đề mục rõ nên chiến lược khai thác cấu trúc (Heading, Recursive) ổn định hơn chiến lược "mù cấu trúc" (FixedSize nhỏ, Sentence với bảng biểu).

**Nếu làm lại, nhóm sẽ thay đổi gì trong chiến lược dữ liệu (data strategy)?**
> (1) Làm sạch bảng biểu HTML kỹ hơn ngay từ khâu crawl (bảng đổi trả của CellphoneS bị bung thành dòng rời khiến Sentence chunker trượt). (2) Bổ sung tài liệu cùng chủ đề cho cả hai vai trò buyer/seller để câu hỏi metadata-filter thể hiện rõ giá trị. (3) Gắn thêm metadata `section_title` cho từng chunk khi ingest để trích nguồn chi tiết hơn trong câu trả lời của agent.

---

## Tự Đánh Giá (Phần Nhóm)

| Tiêu chí | Điểm tự đánh giá |
|----------|-------------------|
| Lựa chọn tài liệu (Document Set Quality) | 9 / 10 |
| Thiết kế chiến lược (Strategy Design) | 13 / 15 |
| Chất lượng truy xuất (Retrieval Quality) | 9 / 10 |
| Thuyết trình (Demo) | 4 / 5 |
| **Tổng phần nhóm** | **35 / 40** |
