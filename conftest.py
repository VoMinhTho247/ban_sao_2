"""Cau hinh chung cho pytest: dua thu muc src vao duong dan nhap.

Moi tep kiem thu trong tests/ nhap goi bang cung mot cach:
    from khung_gio_tv.lam_sach import BoLamSach

Khong dung `from src.khung_gio_tv...`: hai ten nhap khac nhau se tao hai ban sao cua cung
mot mo-dun, khien pytest.raises khong bat duoc ngoai le (hai lop LoiDuLieu khac nhau).
"""
import sys
from pathlib import Path

import pytest

THU_MUC_SRC = Path(__file__).resolve().parent / "src"
if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))


@pytest.fixture
def cau_hinh_mac_dinh():
    """CauHinh doc tu cau_hinh.yaml mac dinh, dung chung cho cac kiem thu.

    Tham so:
        Khong co.

    Tra ve:
        Doi tuong CauHinh.

    Ngoai le:
        LoiCauHinh: khi cau_hinh.yaml khong hop le.
    """
    from khung_gio_tv.cau_hinh import CauHinh

    return CauHinh.mac_dinh()