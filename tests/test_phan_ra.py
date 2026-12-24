"""Kiem thu phan_ra.py: phan ra chenh lech theo khung va do on dinh giua hai nua giai doan."""
import pandas as pd
import pytest

from khung_gio_tv.cau_hinh import CauHinh
from khung_gio_tv.lop_co_so import ThieuCotError
from khung_gio_tv.phan_ra import do_on_dinh_hai_nua, phan_ra_theo_khung, tao_cac_bang
from khung_gio_tv.phan_tich import _chuan_bi


def _tao_series_va_khung():
    """100 series: 10 series dau o khung Sunday 22h (6 Cable diem 8.0, 4 Broadcast diem 7.0);
    90 series con lai o khung Monday 20h (24 Cable diem 7.75, 66 Broadcast diem 7.0).
    Tinh tay: trung binh chung 7.24; khung Sunday 7.6 -> chenh lech 0.36, co cau 0.24,
    trong nhom 0.12."""
    mang = ["Cable"] * 6 + ["Broadcast"] * 4 + ["Cable"] * 24 + ["Broadcast"] * 66
    diem = [8.0] * 6 + [7.0] * 4 + [7.75] * 24 + [7.0] * 66
    series = pd.DataFrame({"ma_tvmaze": range(100), "loai_mang": mang, "diem_imdb": diem})
    khung = pd.DataFrame({"ma_tvmaze": range(100),
                          "thu": ["Sunday"] * 10 + ["Monday"] * 90,
                          "nhom_gio": [22] * 10 + [20] * 90})
    return series, khung


def test_phan_ra_theo_khung_tinh_tay():
    series, khung = _tao_series_va_khung()
    bang = phan_ra_theo_khung(series, khung, "diem_imdb", so_show_toi_thieu=10)
    chu_nhat = bang[bang["thu"] == "Sunday"].iloc[0]
    assert chu_nhat["chenh_lech_tb"] == pytest.approx(0.36)
    assert chu_nhat["hieu_ung_co_cau"] == pytest.approx(0.24)
    assert chu_nhat["hieu_ung_trong_nhom"] == pytest.approx(0.12)
    assert chu_nhat["ty_le_co_cau_pct"] == pytest.approx(200 / 3)


def test_phan_ra_theo_khung_hai_phan_cong_lai_bang_chenh_lech():
    series, khung = _tao_series_va_khung()
    bang = phan_ra_theo_khung(series, khung, "diem_imdb", so_show_toi_thieu=1)
    tong = bang["hieu_ung_co_cau"] + bang["hieu_ung_trong_nhom"]
    assert list(tong) == pytest.approx(list(bang["chenh_lech_tb"]))


def test_phan_ra_theo_khung_bo_khung_it_series():
    series, khung = _tao_series_va_khung()
    bang = phan_ra_theo_khung(series, khung, "diem_imdb", so_show_toi_thieu=11)
    assert list(bang["thu"]) == ["Monday"]


def test_phan_ra_theo_khung_thieu_cot():
    series, khung = _tao_series_va_khung()
    with pytest.raises(ThieuCotError):
        phan_ra_theo_khung(series.drop(columns="loai_mang"), khung, "diem_imdb", 10)


def test_phan_ra_theo_khung_chenh_lech_bang_khong_de_trong_ty_le():
    series = pd.DataFrame({"ma_tvmaze": range(4), "loai_mang": ["A"] * 4,
                           "diem_imdb": [7.0] * 4})
    khung = pd.DataFrame({"ma_tvmaze": range(4), "thu": ["Monday"] * 4, "nhom_gio": [20] * 4})
    bang = phan_ra_theo_khung(series, khung, "diem_imdb", 1)
    assert bang.loc[0, "chenh_lech_tb"] == 0 and pd.isna(bang.loc[0, "ty_le_co_cau_pct"])


def _tao_bang_hai_nua(diem_nua_sau: list[float], so_series_thu_nam: int = 0) -> pd.DataFrame:
    """3 khung (Thu Hai, Ba, Tu 20h) x 2 nua giai doan (2005 va 2020) x 15 series.

    so_series_thu_nam > 0 thi them khung Thu Nam 20h voi so series do o moi nua, diem 10.
    """
    dong = []
    ma = 0
    for nua, nam in enumerate((2005, 2020)):
        cac_khung = [(thu, (9.0 - k) if nua == 0 else diem_nua_sau[k], 15)
                     for k, thu in enumerate(("Monday", "Tuesday", "Wednesday"))]
        if so_series_thu_nam:
            cac_khung.append(("Thursday", 10.0, so_series_thu_nam))
        for thu, diem, so_series in cac_khung:
            for _ in range(so_series):
                dong.append({
                    "ma_tvmaze": ma, "quoc_gia_mang": "United States", "loai_show": "Scripted",
                    "ngay_cong_chieu": pd.Timestamp(f"{nam}-05-01"), "diem_imdb": diem,
                    "so_phieu": 1000, "gio_phat": "20:00", "cac_ngay_phat": [thu],
                    "loai_mang": "Cable", "the_loai_tvmaze": ["Drama"], "the_loai_imdb": None})
                ma += 1
    return pd.DataFrame(dong)


def test_do_on_dinh_hai_nua_cung_xep_hang():
    series, khung, tham_so, _ = _chuan_bi(_tao_bang_hai_nua([9.0, 8.0, 7.0]),
                                          CauHinh.mac_dinh())
    ket_qua = do_on_dinh_hai_nua(series, khung, tham_so)
    assert ket_qua["so_khung_chung"] == 3 and ket_qua["so_khung_top3_trung"] == 3
    assert ket_qua["tuong_quan_hang"] == pytest.approx(1.0)


def test_do_on_dinh_hai_nua_dao_nguoc_xep_hang():
    series, khung, tham_so, _ = _chuan_bi(_tao_bang_hai_nua([7.0, 8.0, 9.0]),
                                          CauHinh.mac_dinh())
    ket_qua = do_on_dinh_hai_nua(series, khung, tham_so)
    assert ket_qua["tuong_quan_hang"] == pytest.approx(-1.0)


def test_do_on_dinh_hai_nua_it_hon_ba_khung_chung():
    series, khung, tham_so, _ = _chuan_bi(_tao_bang_hai_nua([9.0, 8.0, 7.0]),
                                          CauHinh.mac_dinh())
    khung = khung[khung["thu"] == "Monday"]
    ket_qua = do_on_dinh_hai_nua(series, khung, tham_so)
    assert ket_qua["tuong_quan_hang"] is None and ket_qua["so_khung_chung"] == 1


def test_tao_cac_bang_phan_ra():
    bang = tao_cac_bang(_tao_bang_hai_nua([9.0, 8.0, 7.0]), CauHinh.mac_dinh())
    assert set(bang) == {"phan_ra_theo_khung", "on_dinh_hai_nua"}
    assert len(bang["phan_ra_theo_khung"]) == 3


def test_phan_ra_theo_khung_chenh_lech_nho_de_trong_ty_le():
    series = pd.DataFrame({"ma_tvmaze": [1, 2, 3, 4], "loai_mang": ["A", "A", "B", "B"],
                           "diem_imdb": [7.0, 7.0, 7.2, 7.2]})
    khung = pd.DataFrame({"ma_tvmaze": [1, 2, 3, 3, 4],
                          "thu": ["Sunday"] * 3 + ["Monday"] * 2,
                          "nhom_gio": [21, 21, 21, 20, 20]})
    bang = phan_ra_theo_khung(series, khung, "diem_imdb", 1, nguong_chenh_lech=0.05)
    bang = bang.set_index("thu")
    assert pd.isna(bang.loc["Sunday", "ty_le_co_cau_pct"])
    assert bang.loc["Monday", "ty_le_co_cau_pct"] == pytest.approx(100.0)


def test_do_on_dinh_hai_nua_bo_khung_it_mau():
    """Khung Thu Nam chi co 3 series moi nua (< 15) nen khong duoc tinh vao xep hang."""
    series, khung, tham_so, _ = _chuan_bi(_tao_bang_hai_nua([9.0, 8.0, 7.0], 3),
                                          CauHinh.mac_dinh())
    ket_qua = do_on_dinh_hai_nua(series, khung, tham_so)
    assert ket_qua["so_khung_chung"] == 3
    assert ket_qua["tuong_quan_hang"] == pytest.approx(1.0)
