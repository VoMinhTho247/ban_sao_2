# Từ điển dữ liệu sau làm sạch

Tài liệu mô tả bảng sạch `data/processed/bang_sach.pkl`. Đây là tài liệu bàn giao cho TV3, làm cơ sở triển khai `BoLocPhamVi`, `ChiSoVuotTroi` và unit test.

Mỗi dòng của bảng là một series truyền hình trong TVMaze. Bảng được tạo từ bốn nguồn:

| Nguồn | Tệp | Quy mô |
|---|---|---|
| TVMaze (API `shows`, có phân trang) | `data/raw/tvmaze/shows_page_*.json` | 385 trang, 91.616 series |
| IMDb `title.basics` | `data/raw/title.basics.tsv.gz` | Chỉ giữ `tvSeries` và `tvMiniSeries` |
| IMDb `title.ratings` | `data/raw/title.ratings.tsv.gz` | Điểm và số phiếu của từng tiêu đề |
| Bảng loại mạng tự lập | `data/external/loai_mang.csv` | Tên mạng truyền hình Mỹ và loại mạng: `Broadcast`, `Basic cable`, `Premium cable` |

Giai đoạn nạp ghép trái bảng TVMaze với IMDb theo `ma_imdb`, nên mọi series TVMaze đều có mặt; series không có mã IMDb hoặc không khớp thì các cột IMDb để trống. Trước khi ghép, mã IMDb của TVMaze thừa một số 0 ở đầu (`tt0` + 7 chữ số) được sửa thành mã thật nếu mã sau sửa có trong IMDb (`BoGhepBang`, số mã sửa ghi ở `thong_ke["ma_imdb_da_sua"]`). Cột `loai_mang` ghép theo tên mạng, không phân biệt hoa thường.

## 1. Lược đồ bảng sạch (24 cột + 2 cột cờ)

Bảng đầu ra gồm *24 cột dữ liệu* và *2 cột cờ* (`dang_phat`, `co_lich_phat`). Kiểu dữ liệu dưới đây là kiểu sau làm sạch, theo mục `lam_sach` trong `cau_hinh.yaml`; khoảng năm phân tích lấy từ `phan_tich.pham_vi_nam`.

### 1.1. Cột từ TVMaze

| Tên cột | Trường gốc | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ô trống nghĩa là |
| :--- | :--- | :--- | :--- | :--- |
| `ma_tvmaze` | `id` | `Int64` | Mã định danh, từ 1 trở lên, duy nhất | Không xảy ra |
| `ten_tvmaze` | `name` | `string` | Tên series | Hiếm khi thiếu |
| `trang_thai` | `status` | `string` | `Running`, `Ended`, `To Be Determined`, `In Development` | Thiếu thật |
| `loai_show` | `type` | `string` | `Scripted`, `Reality`, `Documentary`, `Animation`, `Talk Show`, `News`, `Variety`, `Game Show`, `Panel Show`, `Sports`, `Award Show` | Thiếu thật |
| `ngon_ngu` | `language` | `string` | Tên ngôn ngữ, ví dụ `English` | Thiếu thật |
| `the_loai_tvmaze` | `genres` | `list` | Danh sách thể loại đã chuẩn hóa nhãn | Danh sách rỗng: TVMaze chưa gán thể loại |
| `ngay_cong_chieu` | `premiered` | `datetime64` | Ngày `YYYY-MM-DD`; làm sạch không cắt theo năm, bước phân tích mới lọc theo `pham_vi_nam` | Series chưa công chiếu hoặc chưa có lịch |
| `ngay_ket_thuc` | `ended` | `datetime64` | Ngày `YYYY-MM-DD` | Series còn đang chiếu, hoặc thiếu thật nếu đã kết thúc |
| `thoi_luong_tvmaze` | `runtime` | `Int64` | Phút mỗi tập | Không khai báo, hoặc không phải số nguyên |
| `gio_phat` | `schedule.time` | `string` (`HH:MM`) | Giờ theo múi giờ của mạng (mạng Mỹ trên TVmaze ghi `America/New_York`, tức giờ miền Đông), `00:00` đến `23:59` | Series không có lịch cố định, hoặc sai định dạng `HH:MM` |
| `cac_ngay_phat` | `schedule.days` | `list` | Thứ trong tuần (`Monday` đến `Sunday`) | Danh sách rỗng: không có lịch cố định |
| `diem_tvmaze` | `rating.average` | `float64` | Điểm thang 0–10 | Chưa có đánh giá |
| `ten_mang` | `network.name` | `string` | Tên mạng, ví dụ `ABC`, `NBC`, `HBO` | Kênh web/streaming hoặc không khai báo mạng |
| `quoc_gia_mang` | `network.country.name` | `string` | Tên nước, ví dụ `United States` | Như `ten_mang` |
| `ma_imdb` | `externals.imdb` | `string` | `tt` kèm số; khóa ghép với IMDb. Mã thừa một số 0 ở đầu đã được sửa khi ghép | Series không có liên kết IMDb |

### 1.2. Cột từ IMDb

| Tên cột | Trường gốc | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ô trống nghĩa là |
| :--- | :--- | :--- | :--- | :--- |
| `loai_tieu_de` | `titleType` (basics) | `string` | `tvSeries`, `tvMiniSeries` | Không ghép được với IMDb |
| `ten_imdb` | `primaryTitle` (basics) | `string` | Tên phổ biến nhất | Không ghép được với IMDb |
| `nam_bat_dau` | `startYear` (basics) | `Int64` | Năm `YYYY` | `\N` ở nguồn, hoặc không ghép được |
| `nam_ket_thuc` | `endYear` (basics) | `Int64` | Năm `YYYY` | `\N`: thường là series chưa kết thúc, không phải lỗi |
| `thoi_luong_imdb` | `runtimeMinutes` (basics) | `Int64` | Phút | `\N` ở nguồn |
| `the_loai_imdb` | `genres` (basics) | `string` | Tối đa ba thể loại cách nhau dấu phẩy, ví dụ `Drama,Science-Fiction`; `Sci-Fi` đã đổi thành `Science-Fiction` cho khớp TVmaze; phân tích tách theo dấu phẩy | `\N` ở nguồn |
| `diem_imdb` | `averageRating` (ratings) | `float64` | Điểm thang 1–10, một chữ số thập phân | Chưa có điểm hoặc không ghép được |
| `so_phieu` | `numVotes` (ratings) | `float64` | Số lượt bình chọn (phiếu), số nguyên lưu dạng số thực; phân bố rất lệch | Như `diem_imdb` |

### 1.3. Cột từ bảng tự lập và cột cờ

| Tên cột | Nguồn | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ý nghĩa |
| :--- | :--- | :--- | :--- | :--- |
| `loai_mang` | `data/external/loai_mang.csv` | `string` | `Broadcast` (quảng bá, ví dụ ABC, CBS, NBC, FOX, The CW), `Basic cable` (cáp thường), `Premium cable` (cáp trả phí, ví dụ HBO, Starz) | Trống: tên mạng chưa có trong bảng tự lập, hoặc series không thuộc mạng nào |
| `dang_phat` | Cờ do làm sạch thêm | `bool` | `True` khi `ngay_ket_thuc` trống và `trang_thai` là `Running` | Phân biệt series còn đang chiếu với series thiếu ngày kết thúc |
| `co_lich_phat` | Cờ do làm sạch thêm | `bool` | `True` khi có `gio_phat` và `cac_ngay_phat` không rỗng | Lọc series có khung ngày–giờ cố định ở bước phân tích |

### 1.4. Quy tắc ép kiểu chung

Theo `BuocEpKieu` và mục `lam_sach.ep_kieu` trong `cau_hinh.yaml`:

- Cột số nguyên (`nam_bat_dau`, `nam_ket_thuc`, `thoi_luong_tvmaze`, `thoi_luong_imdb`) ép sang `Int64`; ô không đọc được thành số, hoặc là số lẻ như `45.5`, thì đặt thành thiếu.
- Cột số thực (`diem_tvmaze`, `diem_imdb`, `so_phieu`) ép sang `float64`; ô không đọc được thành số thì đặt thành thiếu.
- Cột ngày (`ngay_cong_chieu`, `ngay_ket_thuc`) ép theo định dạng `%Y-%m-%d`; ô sai định dạng thì đặt thành thiếu.
- `gio_phat` sai định dạng `HH:MM` (khớp `^([01]\d|2[0-3]):[0-5]\d$`) thì đặt thành thiếu.
- Làm sạch **không** kiểm tra khoảng giá trị (năm ngoài phạm vi, điểm ngoài 0–10, thời lượng không dương, `ngay_ket_thuc` sớm hơn `ngay_cong_chieu`). Phạm vi năm do bước phân tích lọc.

## 2. Chuẩn hóa thể loại

- Bảng đổi nhãn nằm ở `lam_sach.chuan_hoa_danh_muc.tu_dien_thay_the` trong `cau_hinh.yaml` (không viết cứng trong mã). Hiện có một cặp: `the_loai_imdb: {Sci-Fi: Science-Fiction}`, vì IMDb gọi là `Sci-Fi` còn TVmaze gọi là `Science-Fiction`.
- Ngoài bảng đổi nhãn, `BuocChuanHoaDanhMuc` còn cắt khoảng trắng và gộp các cách viết chỉ khác hoa/thường hoặc dấu câu (`gop_bien_the: true`), ví dụ `STARZ` và `Starz`. Thao tác này áp cho `ten_mang`, `loai_mang`, `the_loai_tvmaze`, `the_loai_imdb`.
- **Thứ tự thể loại không có nghĩa chính/phụ.** Trong dữ liệu thật, thể loại của IMDb luôn xếp theo bảng chữ cái (100% tiêu đề có từ hai thể loại), còn thứ tự của TVMaze không được tài liệu nào nói là chính/phụ (khoảng 55% danh sách xếp theo bảng chữ cái). Vì vậy **không lấy phần tử đầu làm thể loại chính**.
- Phân tích dùng tất cả thể loại với trọng số `1/k` cho series có `k` thể loại (đã chuẩn hóa nhãn). Nguồn chính là `the_loai_tvmaze`; series có danh sách rỗng thì lấy `the_loai_imdb` bù vào.

## 3. Ý nghĩa ô trống và giá trị đặc biệt

- **Thiếu ngầm:** chuỗi rỗng, `\N`, danh sách rỗng `[]` được coi là thiếu và đổi thành giá trị thiếu thật (`NaN`/`NA`/`NaT`).
- **Làm sạch chỉ loại hai loại dòng:** dòng trùng `ma_tvmaze` (giữ dòng đầu), và dòng thiếu `ma_tvmaze` hoặc `ten_tvmaze` (`xu_ly_thieu.cot_bat_buoc`, cách xử lý `loai_bo`). Ô trống ở các cột khác được giữ. Việc lọc theo phạm vi đề tài thuộc giai đoạn phân tích (`BoLocPhamVi`), để mỗi lần loại dòng đều ghi được số lượng và lý do.
- **Ô trống không phải lúc nào cũng là lỗi:**
  - `ngay_ket_thuc` trống thường là series còn đang chiếu (xem cờ `dang_phat`).
  - `nam_ket_thuc` trống (`\N` ở IMDb) thường là series chưa kết thúc.
  - `gio_phat` hoặc `cac_ngay_phat` trống là series không có lịch cố định (xem cờ `co_lich_phat`).
  - `ten_mang` trống thường là kênh web/streaming; khi đó `loai_mang` cũng trống.
  - `diem_imdb` và `so_phieu` trống là series chưa có điểm hoặc không ghép được với IMDb.
- **Bốn số của `thong_ke_lam_sach`** (mỗi khóa là một số nguyên):

| Khóa | Khuyết tật | Cách đếm |
|---|---|---|
| `gia_tri_thieu` | Thiếu ngầm (chuỗi rỗng, `\N`) và ô thiếu ở cột bắt buộc | Số ô thiếu ở `ma_tvmaze`, `ten_tvmaze` cộng số ô chuỗi thiếu ngầm ở các cột khác đã đổi thành thiếu thật |
| `ban_ghi_trung` | Trùng `ma_tvmaze` | Số dòng bị bỏ |
| `kieu_sai` | Kiểu sai (ngày, giờ, số, điểm đang là chuỗi) | Số ô có giá trị đã ép về đúng kiểu hoặc đặt thành thiếu vì không hợp lệ |
| `danh_muc_chuan_hoa` | Nhãn không thống nhất (`Science-Fiction` và `Sci-Fi`, `STARZ` và `Starz`) | Số ô danh mục có giá trị bị đổi khi chuẩn hóa |

- **Lưu ý khi phân tích:** giờ phát là giờ địa phương của mạng và TVMaze chỉ lưu một lịch cho mỗi series (không có lịch sử đổi khung giờ); điểm IMDb là điểm của cả series, không phải của một khung giờ; `so_phieu` phân bố rất lệch nên dùng logarit hoặc trung vị thay vì trung bình.

## 4. Dữ liệu kiểm thử mẫu và số liệu phễu

- **Bảng sạch mẫu:** một bảng nhỏ (khoảng 20–50 dòng, dưới 100 KB) đặt trong `tests/du_lieu_mau/`, dùng cho test thay vì đọc thư mục `data/`.
- **Phễu phạm vi phân tích:** mỗi bước đếm số series (mỗi series một lần) còn lại sau khi áp dụng liên tiếp các điều kiện sau:

Thứ tự và tên bước khớp `BoLocPhamVi.loc` và bảng `ket_qua/bang/loc_pham_vi.csv`. Số series là của lần chạy ngày 22/12 (trước khi áp các sửa mới); cập nhật sau khi chạy lại.

| Bước | Tên trong `loc_pham_vi` | Điều kiện | Số series còn lại |
|---|---|---|---|
| 1 | `ban_dau` | Tất cả series trong bảng sạch | 91.616 |
| 2 | `mang_dung_quoc_gia` | `quoc_gia_mang` là `United States` | 18.495 |
| 3 | `dung_loai_show` | `loai_show` là `Scripted` | 5.387 |
| 4 | `trong_pham_vi_nam` | Năm của `ngay_cong_chieu` trong 2000–2025 | 2.522 |
| 5 | `co_diem_imdb` | Có `diem_imdb` | 2.276 |
| 6 | `du_so_phieu` | `so_phieu` từ `nguong_so_phieu` (100) trở lên | 2.150 |
| 7 | `co_lich_phat` | `gio_phat` đúng `HH:MM` và `cac_ngay_phat` có ít nhất một ngày | 1.883 |
| 8 | `co_loai_mang` | Có `loai_mang` | 1.883 |

  Số liệu từng bước tính bằng `groupby`/mặt nạ logic trên bảng sạch; số dòng trước và sau làm sạch được ghi trong `ket_qua/tom_tat.json` (`so_dong_tho`, `so_dong_sach`).

## 5. Cột phát sinh ở bước phân tích

Các cột này không nằm trong bảng sạch; `phan_tich.py` tạo ra khi tính toán và một số xuất hiện trong `ket_qua/bang/`.

| Tên cột | Tạo ở | Kiểu | Đơn vị / miền giá trị | Ý nghĩa |
| :--- | :--- | :--- | :--- | :--- |
| `log_so_phieu` | `_them_chi_so` | `float64` | Logarit tự nhiên của `so_phieu` | Dùng thay số phiếu khi so chênh lệch, vì số phiếu rất lệch; chênh 0,69 trên thang log nghĩa là gấp đôi số phiếu |
| `thu` | `_them_khung_gio` | `string` | `Monday` đến `Sunday` | Một dòng cho mỗi ngày phát; series phát nhiều ngày có nhiều dòng |
| `nhom_gio` | `_them_khung_gio` | `int` | Giờ bắt đầu nhóm, 0–23, bước `do_rong_nhom_gio` | Ví dụ 21:30 với độ rộng 1 thuộc nhóm 21 |
| `the_loai`, `trong_so` | `_tach_the_loai` | `string`, `float64` | Mỗi (series, thể loại) một dòng, trọng số `1/k` | Series có `k` thể loại góp `1/k` vào mỗi nhóm thể loại |
| `du_mau` | `ChiSoVuotTroi.bang_khung` | `bool` | `True` khi khung có từ `so_show_toi_thieu` (15) series | Khung `False` vẫn có trong bảng nhưng không được xếp hạng, không có tỷ lệ còn lại |
| `vuot_troi_tho` | `ChiSoVuotTroi.bang_khung` | `float64` | Điểm (với `diem_imdb`) hoặc đơn vị log (với `log_so_phieu`) | Trung vị của khung trừ trung vị của mọi series |
| `vuot_troi_dieu_chinh` | `ChiSoVuotTroi.bang_khung` | `float64` | Như trên | Trung vị phần dư (giá trị trừ trung vị nhóm thể loại × loại mạng) của khung, trừ trung vị phần dư của mọi series |
| `ty_le_con_lai_pct` | `ChiSoVuotTroi.bang_khung` | `float64` | Phần trăm | `vuot_troi_dieu_chinh / vuot_troi_tho × 100`, chỉ có khi khung đủ mẫu và vượt trội thô dương, từ ngưỡng `nguong_vuot_troi_tho` (0,2) trở lên |
