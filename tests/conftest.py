"""Cau hinh chung cho pytest: them thu muc src/ vao duong dan tim mo-dun.

Nho vay moi tep kiem thu deu viet `from khung_gio_tv... import ...` giong nhau, va pytest -q
chay duoc tu thu muc goc kho ma khong can cai goi.
"""
import sys
from pathlib import Path

THU_MUC_SRC = Path(__file__).resolve().parents[1] / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))
