"""Phan ra loi the cua khung gio va kiem tra do on dinh giua hai nua giai doan."""
import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .phan_tich import THU_TRONG_TUAN, ChiSoVuotTroi, _chuan_bi, _kiem_tra_cot, _nguong_ty_le

COT_NHOM_CO_CAU = "loai_mang"
CHI_SO_PHAN_RA = "diem_imdb"


def phan_ra_theo_khung(series: pd.DataFrame, khung: pd.DataFrame, cot_gia_tri: str,
                       so_show_toi_thieu: int, cot_nhom: str = COT_NHOM_CO_CAU,
                       nguong_chenh_lech: float = 0.0) -> pd.DataFrame:
    """Tach chenh lech trung binh cua tung khung so voi toan bo thanh hai phan.

    Chenh lech = hieu ung co cau (khung co nhieu series thuoc nhom co diem cao hon)
    + hieu ung trong nhom (cung nhom nhung o khung nay diem khac). Hai phan cong lai
    dung bang chenh lech trung binh. Bang nay dung trung binh (khac bang vuot_troi_theo_khung
    dung trung vi) vi chi trung binh moi tach cong duoc thanh hai phan nhu tren.

    Tham so:
        series: moi dong mot series (ma_tvmaze duy nhat), co cot_nhom va cot_gia_tri.
        khung: moi dong mot (series, thu, nhom_gio).
        cot_gia_tri: cot gia tri can phan ra, vd "diem_imdb".
        so_show_toi_thieu: khung it series hon thi bo.
        cot_nhom: cot dung de chia co cau, mac dinh loai_mang.
        nguong_chenh_lech: chenh lech trung binh nho hon nguong nay thi de trong ty le.

    Tra ve:
        Bang: thu, nhom_gio, so_series, chenh_lech_tb, hieu_ung_co_cau,
        hieu_ung_trong_nhom, ty_le_co_cau_pct (de trong khi chenh lech nho hon nguong).

    Ngoai le:
        ThieuCotError: khi thieu cot can thiet.
    """
    _kiem_tra_cot(series, ["ma_tvmaze", cot_nhom, cot_gia_tri])
    _kiem_tra_cot(khung, ["ma_tvmaze", "thu", "nhom_gio"])
    gia_tri = series.set_index("ma_tvmaze")[cot_gia_tri]
    nhom = series.set_index("ma_tvmaze")[cot_nhom]
    ty_trong_chung = nhom.value_counts(normalize=True)
    tb_chung_nhom = gia_tri.groupby(nhom).mean()
    tb_chung = gia_tri.mean()
    dong = []
    for (thu, gio), phan in khung.groupby(["thu", "nhom_gio"]):
        if len(phan) < so_show_toi_thieu:
            continue
        ma = phan["ma_tvmaze"]
        ty_trong_khung = nhom[ma].value_counts(normalize=True).reindex(
            ty_trong_chung.index, fill_value=0.0)
        tb_khung_nhom = gia_tri[ma].groupby(nhom[ma]).mean().reindex(ty_trong_chung.index)
        co_cau = float(((ty_trong_khung - ty_trong_chung) * tb_chung_nhom).sum())
        trong_nhom = float((ty_trong_khung * (tb_khung_nhom - tb_chung_nhom)).fillna(0).sum())
        chenh_lech = float(gia_tri[ma].mean() - tb_chung)
        du_lon = chenh_lech != 0 and abs(chenh_lech) >= nguong_chenh_lech
        dong.append({"thu": thu, "nhom_gio": int(gio), "so_series": int(len(ma)),
                     "chenh_lech_tb": chenh_lech, "hieu_ung_co_cau": co_cau,
                     "hieu_ung_trong_nhom": trong_nhom,
                     "ty_le_co_cau_pct": co_cau / chenh_lech * 100 if du_lon else np.nan})
    cot = ["thu", "nhom_gio", "so_series", "chenh_lech_tb", "hieu_ung_co_cau",
           "hieu_ung_trong_nhom", "ty_le_co_cau_pct"]
    bang = pd.DataFrame(dong, columns=cot)
    bang["_thu"] = bang["thu"].map(THU_TRONG_TUAN.index)
    return bang.sort_values(["_thu", "nhom_gio"]).drop(columns="_thu").reset_index(drop=True)


def do_on_dinh_hai_nua(series: pd.DataFrame, khung: pd.DataFrame, tham_so: dict,
                       chi_so: str = CHI_SO_PHAN_RA) -> dict:
    """So sanh xep hang khung giua nua dau va nua sau cua giai doan phan tich.

    Tham so:
        series: moi dong mot series, co cot ngay_cong_chieu.
        khung: moi dong mot (series, thu, nhom_gio).
        tham_so: tu CauHinh.cau_hinh_phan_tich (pham_vi_nam, so_show_toi_thieu, ...).
        chi_so: chi so can so sanh, mac dinh diem_imdb.

    Tra ve:
        Tu dien: nam_chia, so_khung_chung, tuong_quan_hang (Spearman, None neu khong
        du 3 khung chung), so_khung_top3_trung (so khung nam trong top 3 o ca hai nua).

    Ngoai le:
        ThieuCotError: khi thieu cot ngay_cong_chieu.
    """
    _kiem_tra_cot(series, ["ma_tvmaze", "ngay_cong_chieu"])
    nho, lon = tham_so["pham_vi_nam"]
    nam_chia = (nho + lon) // 2
    nam = pd.to_datetime(series["ngay_cong_chieu"], errors="coerce").dt.year
    ket_qua = []
    for nua in (nam <= nam_chia, nam > nam_chia):
        series_nua = series[nua]
        khung_nua = khung[khung["ma_tvmaze"].isin(series_nua["ma_tvmaze"])]
        if series_nua.empty or khung_nua.empty:
            ket_qua.append(pd.Series(dtype=float))
            continue
        tinh = ChiSoVuotTroi(tham_so["nguong_nhom_nho"])
        bang = tinh.bang_khung(series_nua, khung_nua, tham_so)
        bang = bang[(bang["chi_so"] == chi_so) & bang["du_mau"]]
        ket_qua.append(bang.set_index(["thu", "nhom_gio"])["vuot_troi_dieu_chinh"])
    chung = ket_qua[0].index.intersection(ket_qua[1].index)
    tuong_quan = None
    if len(chung) >= 3:
        gia_tri = ket_qua[0][chung].rank().corr(ket_qua[1][chung].rank())
        tuong_quan = None if pd.isna(gia_tri) else float(gia_tri)
    top3 = [set(k.sort_values(ascending=False).head(3).index) for k in ket_qua]
    return {"nam_chia": int(nam_chia), "so_khung_chung": int(len(chung)),
            "tuong_quan_hang": tuong_quan, "so_khung_top3_trung": len(top3[0] & top3[1])}


def tao_cac_bang(df: pd.DataFrame, cau_hinh: CauHinh | None = None) -> dict[str, pd.DataFrame]:
    """Tao bang phan ra va bang do on dinh de chay.py ghi vao ket_qua/bang.

    Tham so:
        df: bang da lam sach.
        cau_hinh: CauHinh; neu None thi doc cau_hinh.yaml mac dinh.

    Tra ve:
        Tu dien: phan_ra_theo_khung, on_dinh_hai_nua.

    Ngoai le:
        ThieuCotError: khi bang thieu cot can thiet.
    """
    series, khung, tham_so, _ = _chuan_bi(df, cau_hinh)
    on_dinh = do_on_dinh_hai_nua(series, khung, tham_so)
    return {
        "phan_ra_theo_khung": phan_ra_theo_khung(
            series, khung, CHI_SO_PHAN_RA, tham_so["so_show_toi_thieu"],
            nguong_chenh_lech=_nguong_ty_le(tham_so, CHI_SO_PHAN_RA)).round(4),
        "on_dinh_hai_nua": pd.DataFrame([on_dinh]).round(4),
    }
