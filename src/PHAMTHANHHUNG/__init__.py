"""Gói `src` dùng chung của nhóm AETAODONG.

Code của từng thành viên nằm trong thư mục riêng (TRUONGCONGCUONG-2A202601584,
PHAMTHANHHUNG, NguyenTheKhiem_2A202601036, VOQUOCHUY-2A202601110,
DODUCTIEN-2A202601130). File này nạp bản implementation chung của nhóm để
`pytest tests/`, `main.py`, `ingest.py` và `scripts/run_benchmark.py` vẫn chạy
như trước khi tách thư mục.

Chạy tests trên gói của một thành viên cụ thể (chỉ áp dụng cho thư mục đặt tên
kiểu snake_case, vì tên chứa dấu gạch ngang không import trực tiếp được):
    LAB_SOLUTION_PACKAGE=src.NguyenTheKhiem_2A202601036 pytest tests/ -v
"""
import importlib.util as _importlib_util
import sys as _sys
from pathlib import Path as _Path

_impl_dir = _Path(__file__).parent / "TRUONGCONGCUONG-2A202601584"
_spec = _importlib_util.spec_from_file_location(
    "src._team_impl",
    _impl_dir / "__init__.py",
    submodule_search_locations=[str(_impl_dir)],
)
_team_impl = _importlib_util.module_from_spec(_spec)
_sys.modules["src._team_impl"] = _team_impl
_spec.loader.exec_module(_team_impl)

_current = _sys.modules[__name__]
for _name in dir(_team_impl):
    if not _name.startswith("__"):
        setattr(_current, _name, getattr(_team_impl, _name))

# Cho phép import kiểu `from src.chunking import ...` (dùng trong ingest.py)
for _submodule in ("agent", "chunking", "embeddings", "models", "store"):
    _sys.modules[f"src.{_submodule}"] = _sys.modules[f"src._team_impl.{_submodule}"]

__all__ = list(_team_impl.__all__)
