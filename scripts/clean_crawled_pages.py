#!/usr/bin/env python3
"""Làm sạch các file .md đã crawl: bỏ menu/sidebar/footer lặp lại, giữ front matter + nội dung chính.

Heuristic theo từng nguồn:
- hocvien.tiki.vn: bỏ khối menu bắt đầu từ "Chương trình Freeship Xtra" đến hết
  danh sách sidebar "● ..." cuối cùng ở đầu trang; bỏ footer từ "Về Tiki" trở đi.
- cellphones.com.vn: bỏ khối header đăng nhập Smember; bỏ footer từ "Lên đầu" trở đi.

Chạy: python3 scripts/clean_crawled_pages.py data/chinh-sach-tmdt
"""
from __future__ import annotations

import sys
from pathlib import Path

TIKI_MENU_START = "Chương trình Freeship Xtra"
TIKI_FOOTER_MARKERS = ("Về Tiki", "Bài viết liên quan")
CELLPHONES_HEADER_LINES = {
    "Smember",
    "Vui lòng đăng nhập tài khoản Smember để .",
    "Đăng ký",
    "Đăng nhập",
    "Trang chủ",
    "/",
}
CELLPHONES_FOOTER_MARKER = "Lên đầu"


def split_front_matter(lines: list[str]) -> tuple[list[str], list[str]]:
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return lines[: index + 1], lines[index + 1 :]
    return [], lines


def clean_tiki(body: list[str]) -> list[str]:
    # Cắt footer
    for index, line in enumerate(body):
        if line.strip() in TIKI_FOOTER_MARKERS:
            body = body[:index]
            break
    # Cắt khối menu + sidebar: từ dòng menu đầu tiên đến dòng "●" cuối cùng
    start = end = None
    for index, line in enumerate(body):
        if start is None and line.strip().startswith(TIKI_MENU_START):
            start = index
        if start is not None and line.strip().startswith("●"):
            end = index
    if start is not None and end is not None:
        body = body[:start] + body[end + 1 :]
    return body


def clean_cellphones(body: list[str]) -> list[str]:
    for index, line in enumerate(body):
        if line.strip() == CELLPHONES_FOOTER_MARKER:
            body = body[:index]
            break
    return [line for line in body if line.strip() not in CELLPHONES_HEADER_LINES]


def normalize(body: list[str]) -> str:
    text = "\n".join(line.rstrip() for line in body)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.strip() + "\n"


def main(data_dir: str) -> int:
    for path in sorted(Path(data_dir).glob("*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        front_matter, body = split_front_matter(lines)
        source = "\n".join(front_matter)
        if "hocvien.tiki.vn" in source:
            body = clean_tiki(body)
        elif "cellphones.com.vn" in source:
            body = clean_cellphones(body)
        else:
            continue
        path.write_text("\n".join(front_matter) + "\n\n" + normalize(body), encoding="utf-8")
        print(f"Cleaned {path} -> {len(normalize(body))} chars")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "data/chinh-sach-tmdt"))
