import pandas as pd
from khung_gio_tv.phan_tich import _chuan_bi, ChiSoVuotTroi
from khung_gio_tv.phan_ra import do_on_dinh_hai_nua

df = pd.read_pickle("data/processed/bang_sach.pkl")
series, khung, ts, _ = _chuan_bi(df, None)
for cs in ["diem_imdb", "log_so_phieu"]:
    print(cs, do_on_dinh_hai_nua(series, khung, ts, chi_so=cs))

nam = pd.to_datetime(series["ngay_cong_chieu"], errors="coerce").dt.year
for ten, mat in [("2000-2012", nam <= 2012), ("2013-2025", nam > 2012)]:
    s = series[mat]
    k = khung[khung["ma_tvmaze"].isin(s["ma_tvmaze"])]
    b = ChiSoVuotTroi(ts["nguong_nhom_nho"]).bang_khung(s, k, ts)
    b = b[(b["chi_so"] == "log_so_phieu") & b["du_mau"]].sort_values(["trung_vi_khung", "so_series"], ascending=False)
    print(ten)
    print(b[["thu", "nhom_gio", "so_series", "trung_vi_khung", "vuot_troi_dieu_chinh"]].head(5).to_string(index=False))
