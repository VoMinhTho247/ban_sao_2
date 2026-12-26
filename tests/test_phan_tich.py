"""Kiem thu phan_tich.py: loc pham vi, tong hop, vuot troi theo khung, do vung, tra loi cau hoi.

Du lieu mau tao ngay trong tep, dap so tinh tay ghi trong docstring tung ham.
"""
import numpy as np
import pandas as pd
import pytest

from khung_gio_tv.cau_hinh import CauHinh
from khung_gio_tv.lop_co_so import LoiDuLieu, ThieuCotError
from khung_gio_tv.phan_tich import (BoLocPhamVi, BoTongHop, ChiSoVuotTroi, KiemTraDoVung,
                                    _them_khung_gio, loc_pham_vi, tao_cac_bang, tong_hop,
                                    tra_loi_cau_hoi)

THAM_SO = {"so_show_toi_thieu": 2, "nguong_vuot_troi_tho": 0.05}


def _tao_bang_mau() -> pd.DataFrame:
    """30 series: 15 Drama/Cable diem 8.0 phat Chu nhat 22h, 15 Comedy/Broadcast diem 6.0
    phat thu Hai 20h. Them 3 dong phai bi loc (sai nuoc, sai loai, thieu diem)."""
    dong = []
    for i in range(30):
        a = i < 15
        dong.append({
            "ma_tvmaze": i, "quoc_gia_mang": "United States", "loai_show": "Scripted",
            "ngay_cong_chieu": pd.Timestamp("2010-05-01"), "diem_imdb": 8.0 if a else 6.0,
            "so_phieu": 1000, "gio_phat": "22:00" if a else "20:00",
            "cac_ngay_phat": ["Sunday"] if a else ["Monday"],
            "loai_mang": "Cable" if a else "Broadcast", "ten_mang": "HBO" if a else "CBS",
            "the_loai_tvmaze": ["Drama"] if a else ["Comedy"], "the_loai_imdb": None})
    bang = pd.DataFrame(dong)
    sai = bang.iloc[:3].copy()
    sai["ma_tvmaze"] = [100, 101, 102]
    sai["quoc_gia_mang"] = ["Canada", "United States", "United States"]
    sai["loai_show"] = ["Scripted", "Reality", "Scripted"]
    sai["diem_imdb"] = [8.0, 8.0, None]
    return pd.concat([bang, sai], ignore_index=True)


def test_trung_vi_co_trong_so_tinh_tay():
    assert ChiSoVuotTroi.trung_vi_co_trong_so([7, 8, 9], [1, 0.5, 0.5]) == pytest.approx(7.5)
    assert ChiSoVuotTroi.trung_vi_co_trong_so([7, 8, 9], [0.5, 1 / 3, 1 / 3]) == pytest.approx(8.0)


def test_trung_vi_co_trong_so_bien():
    assert pd.isna(ChiSoVuotTroi.trung_vi_co_trong_so([], []))
    with pytest.raises(LoiDuLieu):
        ChiSoVuotTroi.trung_vi_co_trong_so([1, 2], [1])


def test_loc_pham_vi_nhat_ky_tinh_tay():
    da_loc, nhat_ky = loc_pham_vi(_tao_bang_mau(), CauHinh.mac_dinh())
    assert len(da_loc) == 30
    assert nhat_ky["ban_dau"] == 33 and nhat_ky["mang_dung_quoc_gia"] == 32
    assert nhat_ky["dung_loai_show"] == 31 and nhat_ky["co_diem_imdb"] == 30


def test_loc_pham_vi_thieu_cot():
    with pytest.raises(ThieuCotError):
        loc_pham_vi(_tao_bang_mau().drop(columns="loai_mang"), CauHinh.mac_dinh())


def test_tong_hop_tinh_tay():
    df = pd.DataFrame({"loai_mang": ["A", "A", "B"], "diem_imdb": [6.0, 8.0, 7.0],
                       "so_phieu": [100, 300, 50]})
    bang = tong_hop(df, ["loai_mang"]).set_index("loai_mang")
    assert bang.loc["A", "so_series"] == 2 and bang.loc["A", "diem_trung_vi"] == 7.0
    assert bang.loc["A", "so_phieu_trung_vi"] == 200


def test_tong_hop_bien():
    df = pd.DataFrame({"loai_mang": ["A"], "diem_imdb": [None], "so_phieu": [None]})
    assert pd.isna(tong_hop(df, ["loai_mang"]).loc[0, "diem_trung_vi"])
    assert tong_hop(df.iloc[0:0], ["loai_mang"]).empty
    with pytest.raises(ThieuCotError):
        tong_hop(df, ["khong_co"])


def test_tao_cac_bang_vuot_troi_tinh_tay():
    bang = tao_cac_bang(_tao_bang_mau(), CauHinh.mac_dinh())
    vt = bang["vuot_troi_theo_khung"]
    diem = vt[vt["chi_so"] == "diem_imdb"].set_index("thu")
    assert diem.loc["Sunday", "vuot_troi_tho"] == pytest.approx(1.0)
    assert diem.loc["Sunday", "vuot_troi_dieu_chinh"] == pytest.approx(0.0)
    assert diem.loc["Sunday", "ty_le_con_lai_pct"] == pytest.approx(0.0)
    assert diem.loc["Monday", "vuot_troi_tho"] == pytest.approx(-1.0)
    assert pd.isna(diem.loc["Monday", "ty_le_con_lai_pct"])
    assert diem["du_mau"].all()
    assert set(bang) >= {"thong_ke_theo_khung", "thong_ke_theo_loai_mang",
                         "thong_ke_theo_the_loai", "vuot_troi_theo_khung",
                         "vuot_troi_theo_khung_va_loai_mang", "ty_trong_loai_mang_theo_khung",
                         "nhom_the_loai_loai_mang", "do_vung_doi_nguong_mau",
                         "do_vung_bo_tung_mang"}


def test_bang_nhom_the_loai_tinh_tay():
    """Nguong 5: Drama/Cable 3 series (lui ve loai mang), Comedy/Broadcast 6 series (dung nhom).

    Series 0 co hai the loai nen moi the loai nhan trong so 0.5.
    """
    series = pd.DataFrame({
        "ma_tvmaze": list(range(9)),
        "loai_mang": ["Cable"] * 3 + ["Broadcast"] * 6,
        "the_loai_tvmaze": [["Drama", "Crime"], ["Drama"], ["Drama"]] + [["Comedy"]] * 6,
        "the_loai_imdb": [None] * 9})
    bang = ChiSoVuotTroi(5).bang_nhom_the_loai(series).set_index(["the_loai", "loai_mang"])
    assert bang.loc[("Comedy", "Broadcast"), "so_series"] == 6
    assert bool(bang.loc[("Comedy", "Broadcast"), "dung_trung_vi_nhom"])
    assert bang.loc[("Drama", "Cable"), "so_series"] == 3
    assert bang.loc[("Drama", "Cable"), "tong_trong_so"] == pytest.approx(2.5)
    assert not bang.loc[("Drama", "Cable"), "dung_trung_vi_nhom"]
    assert bang.loc[("Crime", "Cable"), "tong_trong_so"] == pytest.approx(0.5)


def test_bang_nhom_the_loai_bien():
    rong = pd.DataFrame({"ma_tvmaze": [], "loai_mang": [], "the_loai_tvmaze": [],
                         "the_loai_imdb": []})
    assert ChiSoVuotTroi(5).bang_nhom_the_loai(rong).empty
    with pytest.raises(ThieuCotError):
        ChiSoVuotTroi(5).bang_nhom_the_loai(rong.drop(columns="loai_mang"))


def _bang_mau_hai_khung_chenh_lech() -> pd.DataFrame:
    """30 series cung Drama/Cable: 15 diem 9.0 phat Chu nhat 22h, 15 diem 7.0 phat thu Hai 20h."""
    df = _tao_bang_mau().iloc[:30].copy()
    df["loai_mang"] = "Cable"
    df["the_loai_tvmaze"] = [["Drama"] for _ in range(30)]
    df["diem_imdb"] = [9.0] * 15 + [7.0] * 15
    return df


def test_tra_loi_cau_hoi_chon_dung_khung_cao_nhat():
    """Cung the loai va loai mang: dieu chinh khong doi gi, nen con lai 100%."""
    ket_qua = tra_loi_cau_hoi(_bang_mau_hai_khung_chenh_lech())
    assert ket_qua["khung_diem_cao_nhat"] == "Sunday 22h-23h"
    assert ket_qua["trung_vi_diem_khung_cao_nhat"] == pytest.approx(9.0)
    assert ket_qua["vuot_troi_tho_diem"] == pytest.approx(1.0)
    assert ket_qua["vuot_troi_dieu_chinh_diem"] == pytest.approx(1.0)
    assert ket_qua["ty_le_con_lai_diem_pct"] == pytest.approx(100.0)
    assert ket_qua["so_series_khung_diem_cao_nhat"] == 15
    assert ket_qua["moc_chung_diem"] == pytest.approx(8.0)


@pytest.mark.parametrize("phieu_chu_nhat, phieu_thu_hai, khung_phieu, cung_khung", [
    (1000, 5000, "Monday 20h-21h", False),
    (5000, 1000, "Sunday 22h-23h", True),
])
def test_tra_loi_cau_hoi_diem_va_so_phieu_dan_dau(phieu_chu_nhat, phieu_thu_hai,
                                                  khung_phieu, cung_khung):
    """Chu nhat 22h luon dan dau ve diem; khung dan dau ve so phieu doi theo du lieu."""
    df = _bang_mau_hai_khung_chenh_lech()
    df["so_phieu"] = [phieu_chu_nhat] * 15 + [phieu_thu_hai] * 15
    ket_qua = tra_loi_cau_hoi(df)
    assert ket_qua["khung_diem_cao_nhat"] == "Sunday 22h-23h"
    assert ket_qua["khung_so_phieu_cao_nhat"] == khung_phieu
    assert ket_qua["trung_vi_so_phieu_khung_cao_nhat"] == pytest.approx(5000)
    assert ket_qua["so_series_khung_so_phieu_cao_nhat"] == 15
    assert ket_qua["cung_mot_khung_dan_dau"] is cung_khung


def test_tra_loi_cau_hoi_khong_sua_bang_dau_vao():
    df = _tao_bang_mau()
    truoc = df.copy(deep=True)
    ket_qua = tra_loi_cau_hoi(df)
    assert ket_qua["so_series_phan_tich"] == 30 and ket_qua["so_khung_du_mau"] == 2
    assert ket_qua["moc_chung_diem"] == pytest.approx(7.0)
    pd.testing.assert_frame_equal(df, truoc)


def test_tra_loi_cau_hoi_khong_khung_nao_du_series():
    """2 khung, moi khung 2 series < 15: van dem la khung nhung khong khung nao du mau."""
    ket_qua = tra_loi_cau_hoi(_tao_bang_mau().iloc[[0, 1, 20, 21]])
    assert ket_qua["khung_diem_cao_nhat"] is None and ket_qua["ty_le_con_lai_diem_pct"] is None
    assert ket_qua["so_khung"] == 2 and ket_qua["so_khung_du_mau"] == 0


def test_them_khung_gio_tinh_tay():
    """Series 1 phat 21:30 Chu nhat va thu Hai, series 2 phat 22:00 Chu nhat."""
    df = pd.DataFrame({"ma_tvmaze": [1, 2], "gio_phat": ["21:30", "22:00"],
                       "cac_ngay_phat": [["Sunday", "Monday"], ["Sunday"]]})
    khung = _them_khung_gio(df, do_rong=1)
    cap = set(zip(khung["ma_tvmaze"], khung["thu"], khung["nhom_gio"]))
    assert cap == {(1, "Sunday", 21), (1, "Monday", 21), (2, "Sunday", 22)}


def test_them_khung_gio_nhom_hai_gio_va_bo_trung():
    """Nhom rong 2 gio: 21:30 vao nhom 20, 22:00 vao nhom 22; ngay lap chi tinh mot lan."""
    df = pd.DataFrame({"ma_tvmaze": [1, 2], "gio_phat": ["21:30", "22:00"],
                       "cac_ngay_phat": [["Sunday", "Sunday"], ["Sunday"]]})
    khung = _them_khung_gio(df, do_rong=2)
    assert len(khung) == 2
    assert dict(zip(khung["ma_tvmaze"], khung["nhom_gio"])) == {1: 20, 2: 22}


def _series_mau(loai_mang: list[str], the_loai: list[list[str]],
                diem: list[float]) -> pd.DataFrame:
    """Bang series nho cho tinh_phan_du."""
    return pd.DataFrame({"ma_tvmaze": range(1, len(diem) + 1), "loai_mang": loai_mang,
                         "the_loai_tvmaze": the_loai, "the_loai_imdb": None,
                         "diem_imdb": diem})


def test_tinh_phan_du_nhom_du_lon_tinh_tay():
    """4 series Drama/Cable diem 7, 8, 9, 10: trung vi nhom 8.5, phan du -1.5, -0.5, 0.5, 1.5."""
    series = _series_mau(["Cable"] * 4, [["Drama"]] * 4, [7.0, 8.0, 9.0, 10.0])
    phan_du = ChiSoVuotTroi(2).tinh_phan_du(series, "diem_imdb")
    assert list(phan_du) == pytest.approx([-1.5, -0.5, 0.5, 1.5])
    assert list(phan_du.index) == [1, 2, 3, 4]


def test_tinh_phan_du_nhom_nho_lui_ve_loai_mang():
    """Drama/Cable co 2 series (7, 9) -> trung vi 8. Comedy/Cable chi co 1 series (5) < nguong 2
    nen lui ve trung vi loai mang Cable = trung vi(7, 9, 5) = 7, phan du = 5 - 7 = -2."""
    series = _series_mau(["Cable"] * 3, [["Drama"], ["Drama"], ["Comedy"]], [7.0, 9.0, 5.0])
    phan_du = ChiSoVuotTroi(2).tinh_phan_du(series, "diem_imdb")
    assert list(phan_du) == pytest.approx([-1.0, 1.0, -2.0])


def test_tong_hop_tham_so_theo_sai():
    df = pd.DataFrame({"loai_mang": ["A"], "diem_imdb": [7.0], "so_phieu": [100],
                       "cac_ngay_phat": [["Sunday"]]})
    for theo in ([], "loai_mang", ["cac_ngay_phat"]):
        with pytest.raises(LoiDuLieu):
            tong_hop(df, theo)


def test_bo_loc_pham_vi_loc_giu_dung_series():
    bang = pd.DataFrame({
        "ma_tvmaze": [1, 2],
        "quoc_gia_mang": ["United States", "United Kingdom"],
        "loai_show": "Scripted",
        "ngay_cong_chieu": pd.Timestamp("2015-01-01"),
        "diem_imdb": 8.0,
        "so_phieu": 1000,
        "gio_phat": "21:00",
        "cac_ngay_phat": [["Sunday"], ["Sunday"]],
        "loai_mang": "Cable",
    })
    da_loc, nhat_ky = BoLocPhamVi().loc(bang)
    assert da_loc["ma_tvmaze"].tolist() == [1]
    assert nhat_ky["ban_dau"] == 2
    assert nhat_ky["mang_dung_quoc_gia"] == 1


def test_tra_loi_cau_hoi_thieu_cot_bao_loi():
    with pytest.raises(ThieuCotError):
        tra_loi_cau_hoi(_tao_bang_mau().drop(columns="diem_imdb"))


def test_tra_loi_cau_hoi_bang_rong_khong_co_khung_cao_nhat():
    ket_qua = tra_loi_cau_hoi(_tao_bang_mau().iloc[0:0])
    assert ket_qua["so_series_phan_tich"] == 0
    assert ket_qua["khung_diem_cao_nhat"] is None


# ---------------------------------------------------------------- bang vuot troi va do vung
def _bang_khung_mau(gia_tri: list[float], loai_mang: list[str], thu: list[str],
                    mang: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tao (series, khung) nho: moi series mot khung 21h, cung the loai Drama."""
    series = pd.DataFrame({
        "ma_tvmaze": range(len(gia_tri)), "loai_mang": loai_mang,
        "ten_mang": mang or ["X"] * len(gia_tri),
        "the_loai_tvmaze": [["Drama"]] * len(gia_tri), "the_loai_imdb": [None] * len(gia_tri),
        "diem_imdb": gia_tri, "so_phieu": np.exp(gia_tri), "log_so_phieu": gia_tri,
    })
    return series, series.assign(thu=thu, nhom_gio=21)


def _dong_diem(bang: pd.DataFrame, thu: str) -> pd.Series:
    """Dong diem_imdb cua mot thu trong bang vuot troi."""
    return bang[(bang["chi_so"] == "diem_imdb") & (bang["thu"] == thu)].iloc[0]


def test_bang_khung_mot_nhom_con_lai_100_phan_tram():
    """Chi mot nhom the loai x loai mang: dieu chinh khong doi gi, con lai 100%."""
    series, khung = _bang_khung_mau([6.0, 6.5, 8.0, 8.5], ["cap"] * 4,
                                    ["Monday", "Monday", "Friday", "Friday"])
    dong = _dong_diem(ChiSoVuotTroi(1).bang_khung(series, khung, THAM_SO), "Friday")
    assert dong["vuot_troi_tho"] == pytest.approx(1.0)
    assert dong["vuot_troi_dieu_chinh"] == pytest.approx(1.0)
    assert dong["ty_le_con_lai_pct"] == pytest.approx(100.0)


def test_bang_khung_loi_the_do_loai_mang_con_lai_0_phan_tram():
    """Friday cao chi vi toan mang quang ba; trong cung loai mang thi bang nhau: con 0%."""
    series, khung = _bang_khung_mau([6.0, 6.0, 8.0, 8.0],
                                    ["cap", "cap", "quang_ba", "quang_ba"],
                                    ["Monday", "Monday", "Friday", "Friday"])
    dong = _dong_diem(ChiSoVuotTroi(1).bang_khung(series, khung, THAM_SO), "Friday")
    assert dong["vuot_troi_tho"] == pytest.approx(1.0)
    assert dong["ty_le_con_lai_pct"] == pytest.approx(0.0)


def test_bang_khung_khung_it_mau_van_co_trong_bang():
    """Khung 1 series van co trong bang, du_mau = False, khong co ty le."""
    series, khung = _bang_khung_mau([6.0, 6.5, 9.0], ["cap"] * 3,
                                    ["Monday", "Monday", "Sunday"])
    dong = _dong_diem(ChiSoVuotTroi(1).bang_khung(series, khung, THAM_SO), "Sunday")
    assert not dong["du_mau"]
    assert np.isnan(dong["ty_le_con_lai_pct"])


def test_bang_khung_thieu_nguong_cho_mot_chi_so():
    """Nguong la tu dien nhung thieu log_so_phieu thi bao LoiDuLieu."""
    series, khung = _bang_khung_mau([6.0, 6.5, 8.0, 8.5], ["cap"] * 4,
                                    ["Monday", "Monday", "Friday", "Friday"])
    with pytest.raises(LoiDuLieu):
        ChiSoVuotTroi(1).bang_khung(series, khung, {"so_show_toi_thieu": 2,
                                                    "nguong_vuot_troi_tho": {"diem_imdb": 0.2}})


def test_bang_khung_theo_loai_mang_moc_rieng():
    """Trong tung loai mang, moi khung so voi trung vi cua chinh loai mang do."""
    series, khung = _bang_khung_mau([6.0, 6.0, 8.0, 8.0],
                                    ["cap", "cap", "quang_ba", "quang_ba"],
                                    ["Monday", "Monday", "Friday", "Friday"])
    bang = ChiSoVuotTroi(1).bang_khung_theo_loai_mang(series, khung, THAM_SO)
    assert bang["vuot_troi_trong_loai_mang"].abs().max() == pytest.approx(0.0)


def test_bo_tung_mang_doi_khung_dan_dau():
    """Sunday thang chi nho hai series HBO; bo HBO thi Monday dan dau."""
    series, khung = _bang_khung_mau([9.0, 9.0, 6.0, 6.0, 7.0, 7.0], ["cap"] * 6,
                                    ["Sunday"] * 4 + ["Monday"] * 2,
                                    ["HBO", "HBO", "AMC", "AMC", "AMC", "AMC"])
    bang = KiemTraDoVung(ChiSoVuotTroi(1), THAM_SO).bo_tung_mang(series, khung, "ten_mang", 1)
    assert list(bang["truong_hop"]) == ["day_du", "bo_HBO"]
    assert bang.loc[0, "khung_dan_dau_diem_imdb"] == "Sunday 21h"
    assert bang.loc[1, "khung_dan_dau_diem_imdb"] == "Monday 21h"


def test_doi_nguong_mau_nguong_cao_khong_con_khung():
    """Nguong 2 thi co khung dan dau; nguong 10 thi khong khung nao du mau."""
    series, khung = _bang_khung_mau([9.0, 9.0, 6.0, 6.0], ["cap"] * 4,
                                    ["Sunday", "Sunday", "Monday", "Monday"])
    bang = KiemTraDoVung(ChiSoVuotTroi(1), THAM_SO).doi_nguong_mau(series, khung, [2, 10])
    assert bang.loc[0, "khung_dan_dau_diem_imdb"] == "Sunday 21h"
    assert pd.isna(bang.loc[1, "khung_dan_dau_diem_imdb"])


def test_ty_trong_tinh_dung_phan_tram():
    """Hai series cap, mot series quang ba trong cung khung: 66,67% va 33,33%."""
    khung = pd.DataFrame({"thu": ["Monday"] * 3, "nhom_gio": [21] * 3,
                          "loai_mang": ["cap", "cap", "quang_ba"]})
    bang = BoTongHop(["thu", "nhom_gio"]).ty_trong(khung, "loai_mang")
    assert bang.loc[0, "so_series"] == 3
    assert bang.loc[0, "pct_cap"] == pytest.approx(66.67)


def test_ty_trong_bang_rong():
    """Bang rong tra ve bang rong, khong bao loi."""
    khung = pd.DataFrame(columns=["thu", "nhom_gio", "loai_mang"])
    assert BoTongHop(["thu", "nhom_gio"]).ty_trong(khung, "loai_mang").empty


def test_doi_log_sang_phan_tram_gia_tri_quen():
    """log(2) tuong ung gap doi, tuc +100%."""
    assert ChiSoVuotTroi.doi_log_sang_phan_tram(float(np.log(2))) == pytest.approx(100.0)
    assert np.isnan(ChiSoVuotTroi.doi_log_sang_phan_tram(float("nan")))
