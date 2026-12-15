from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
import yaml

from khung_gio_tv.bieu_do import BoVeBieuDo, ve_bieu_do
from khung_gio_tv.cau_hinh import TEP_CAU_HINH_MAC_DINH, CauHinh
from khung_gio_tv.lop_co_so import LoiDuLieu

TEN_HINH = ["h1_nhiet_khung_gio.png", "h2_tho_va_dieu_chinh.png", "h3_co_cau_mang.png",
            "h4_diem_theo_gio.png", "h5_diem_va_so_phieu.png"]


def tao_cau_hinh(so_show_toi_thieu: int = 2) -> CauHinh:
    """Tao CauHinh mac dinh, chi doi so show toi thieu va nguong nhom nho."""
    du_lieu = yaml.safe_load(TEP_CAU_HINH_MAC_DINH.read_text(encoding="utf-8"))
    du_lieu["phan_tich"]["so_show_toi_thieu"] = so_show_toi_thieu
    du_lieu["phan_tich"]["nguong_nhom_nho"] = 2
    return CauHinh(du_lieu)


@pytest.fixture
def bang() -> pd.DataFrame:
    """Bang mau 40 series cho cac test ve bieu do."""
    so_dong = 40
    ngay = [["Monday"], ["Tuesday"], ["Saturday"], ["Sunday"]]
    return pd.DataFrame({
        "ma_tvmaze": range(so_dong),
        "quoc_gia_mang": "United States",
        "loai_show": "Scripted",
        "ngay_cong_chieu": pd.Timestamp("2015-01-01"),
        "diem_imdb": np.linspace(5, 9, so_dong),
        "so_phieu": np.arange(so_dong) * 100 + 500,
        "gio_phat": ["20:00", "21:30"] * (so_dong // 2),
        "cac_ngay_phat": [ngay[(i // 2) % 4] for i in range(so_dong)],
        "loai_mang": ["Cable", "Broadcast", "Broadcast", "Cable", "Cable"] * (so_dong // 5),
        "the_loai_tvmaze": [["Drama"], ["Comedy"], ["Crime", "Drama"], []] * (so_dong // 4),
        "the_loai_imdb": "Drama",
    })


def ve_thu(df: pd.DataFrame, thu_muc: Path, so_show_toi_thieu: int = 2) -> list[Path]:
    """Ve du cac bieu do bang BoVeBieuDo voi cau hinh thu nghiem."""
    return BoVeBieuDo(tao_cau_hinh(so_show_toi_thieu)).ve_tat_ca(df, thu_muc)


def test_ve_bieu_do_tra_ve_dung_danh_sach_tep(
        bang: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ve_bieu_do tra ve dung danh sach tep da luu."""
    monkeypatch.setattr(CauHinh, "mac_dinh", lambda: tao_cau_hinh())
    cac_hinh = ve_bieu_do(bang, tmp_path / "hinh")
    assert [p.name for p in cac_hinh] == TEN_HINH
    assert all(p.is_file() and p.stat().st_size > 0 for p in cac_hinh)


def test_ve_bieu_do_khong_ghi_ra_ngoai_thu_muc(
        bang: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ve_bieu_do chi ghi tep vao thu muc dau ra duoc chi dinh."""
    monkeypatch.chdir(tmp_path)
    ve_thu(bang, tmp_path / "hinh")
    assert [p.name for p in tmp_path.iterdir()] == ["hinh"]
    assert sorted(p.name for p in (tmp_path / "hinh").iterdir()) == TEN_HINH


def test_ve_bieu_do_dong_het_hinh_sau_khi_luu(bang: pd.DataFrame, tmp_path: Path) -> None:
    """Moi hinh matplotlib deu duoc dong sau khi luu."""
    ve_thu(bang, tmp_path)
    assert plt.get_fignums() == []


def test_ve_bieu_do_bang_rong_bao_loi(bang: pd.DataFrame, tmp_path: Path) -> None:
    """Bang rong thi bao loi."""
    with pytest.raises(LoiDuLieu, match="rong"):
        ve_thu(bang.iloc[0:0], tmp_path)


def test_ve_bieu_do_loc_het_series_bao_loi(bang: pd.DataFrame, tmp_path: Path) -> None:
    """Loc het series thi bao loi."""
    with pytest.raises(LoiDuLieu, match="loc pham vi"):
        ve_thu(bang.assign(loai_show="Reality"), tmp_path)


def test_ve_bieu_do_khong_khung_nao_du_series_bao_loi(bang: pd.DataFrame, tmp_path: Path) -> None:
    """Khong khung nao du series thi bao loi."""
    with pytest.raises(LoiDuLieu, match="khong khung nao"):
        ve_thu(bang, tmp_path, so_show_toi_thieu=1000)


def test_bo_ve_bieu_do_chua_du_nam_bieu_do(bang: pd.DataFrame, tmp_path: Path) -> None:
    """BoVeBieuDo chua du nam bieu do."""
    bo_ve = BoVeBieuDo(tao_cau_hinh())
    assert len(bo_ve) == 0
    bo_ve.ve_tat_ca(bang, tmp_path)
    assert len(bo_ve) == 5
