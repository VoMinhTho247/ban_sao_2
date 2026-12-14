# Từ điển dữ liệu sau làm sạch

Tài liệu mô tả bảng sạch `data/processed/bang_sach.pkl`. Đây là tài liệu bàn giao cho TV3, làm cơ sở triển khai `BoLocPhamVi`, `ChiSoVuotTroi` và unit test.

Mỗi dòng của bảng là một series truyền hình trong TVMaze. Bảng được tạo từ bốn nguồn:

| Nguồn | Tệp | Quy mô |
|---|---|---|
| TVMaze (API `shows`, có phân trang) | `data/raw/tvmaze/shows_page_*.json` | 385 trang, 91.616 series |
| IMDb `title.basics` | `data/raw/title.basics.tsv.gz` | Chỉ giữ `tvSeries` và `tvMiniSeries` |
| IMDb `title.ratings` | `data/raw/title.ratings.tsv.gz` | Điểm và số phiếu của từng tiêu đề |
| Bảng loại mạng tự lập | `data/external/loai_mang.csv` | Tên mạng truyền hình Mỹ và loại Broadcast/Cable |

Giai đoạn nạp ghép trái bảng TVMaze với IMDb theo `ma_imdb`, nên mọi series TVMaze đều có mặt; series không có mã IMDb hoặc không khớp thì các cột IMDb để trống. Cột `loai_mang` ghép theo tên mạng, không phân biệt hoa thường.

## 1. Lược đồ bảng sạch (24 cột + 2 cột cờ)

Bảng đầu ra gồm *24 cột dữ liệu* và *2 cột cờ* (`dang_phat`, `co_lich_phat`). Kiểu dữ liệu dưới đây là kiểu sau làm sạch; các quy tắc ngưỡng (khoảng năm, thang điểm) lấy từ mục `lam_sach` và các mục liên quan trong `cau_hinh.yaml`.

### 1.1. Cột từ TVMaze

| Tên cột | Trường gốc | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ô trống nghĩa là |
| :--- | :--- | :--- | :--- | :--- |
| `ma_tvmaze` | `id` | `Int64` | Mã định danh, từ 1 trở lên, duy nhất | Không xảy ra |
| `ten_tvmaze` | `name` | `string` | Tên series | Hiếm khi thiếu |
| `trang_thai` | `status` | `string` | `Running`, `Ended`, `To Be Determined`, `In Development` | Thiếu thật |
| `loai_show` | `type` | `string` | `Scripted`, `Reality`, `Documentary`, `Animation`, `Talk Show`, `News`, `Variety`, `Game Show`, `Panel Show`, `Sports`, `Award Show` | Thiếu thật |
| `ngon_ngu` | `language` | `string` | Tên ngôn ngữ, ví dụ `English` | Thiếu thật |
| `the_loai_tvmaze` | `genres` | `list` | Danh sách thể loại đã chuẩn hóa nhãn | Danh sách rỗng: TVMaze chưa gán thể loại |
| `ngay_cong_chieu` | `premiered` | `datetime64` | Ngày `YYYY-MM-DD`, trong `pham_vi_nam` | Series chưa công chiếu hoặc chưa có lịch |
| `ngay_ket_thuc` | `ended` | `datetime64` | Ngày `YYYY-MM-DD`, không sớm hơn `ngay_cong_chieu` | Series còn đang chiếu, hoặc thiếu thật nếu đã kết thúc |
| `thoi_luong_tvmaze` | `runtime` | `Int64` | Phút mỗi tập, từ 1 trở lên | Không khai báo |
| `gio_phat` | `schedule.time` | `string` (`HH:MM`) | Giờ địa phương của mạng, `00:00` đến `23:59` | Series không có lịch cố định |
| `cac_ngay_phat` | `schedule.days` | `list` | Thứ trong tuần (`Monday` đến `Sunday`) | Danh sách rỗng: không có lịch cố định |
| `diem_tvmaze` | `rating.average` | `float64` | Điểm từ 0 đến 10 | Chưa có đánh giá |
| `ten_mang` | `network.name` | `string` | Tên mạng, ví dụ `ABC`, `NBC`, `HBO` | Kênh web/streaming hoặc không khai báo mạng |
| `quoc_gia_mang` | `network.country.name` | `string` | Tên nước, ví dụ `United States` | Như `ten_mang` |
| `ma_imdb` | `externals.imdb` | `string` | `tt` kèm số; khóa ghép với IMDb | Series không có liên kết IMDb |

### 1.2. Cột từ IMDb

| Tên cột | Trường gốc | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ô trống nghĩa là |
| :--- | :--- | :--- | :--- | :--- |
| `loai_tieu_de` | `titleType` (basics) | `string` | `tvSeries`, `tvMiniSeries` | Không ghép được với IMDb |
| `ten_imdb` | `primaryTitle` (basics) | `string` | Tên phổ biến nhất | Không ghép được với IMDb |
| `nam_bat_dau` | `startYear` (basics) | `Int64` | Năm `YYYY`, trong `pham_vi_nam` | `\N` ở nguồn, hoặc không ghép được |
| `nam_ket_thuc` | `endYear` (basics) | `Int64` | Năm `YYYY`, trong `pham_vi_nam` | `\N`: thường là series chưa kết thúc, không phải lỗi |
| `thoi_luong_imdb` | `runtimeMinutes` (basics) | `Int64` | Phút, từ 1 trở lên | `\N` ở nguồn |
| `the_loai_imdb` | `genres` (basics) | `list` | Tối đa ba thể loại, đã chuẩn hóa nhãn | `\N` ở nguồn |
| `diem_imdb` | `averageRating` (ratings) | `float64` | Điểm từ 0 đến 10, một chữ số thập phân | Chưa có điểm hoặc không ghép được |
| `so_phieu` | `numVotes` (ratings) | `Int64` | Số lượt bình chọn, từ 0 trở lên; phân bố rất lệch | Như `diem_imdb` |

### 1.3. Cột từ bảng tự lập và cột cờ

| Tên cột | Nguồn | Kiểu sau làm sạch | Đơn vị / miền giá trị | Ý nghĩa |
| :--- | :--- | :--- | :--- | :--- |
| `loai_mang` | `data/external/loai_mang.csv` | `string` | `Broadcast` (quảng bá), `Cable` (cáp) | Trống: tên mạng chưa có trong bảng tự lập, hoặc series không thuộc mạng nào |
| `dang_phat` | Cờ do làm sạch thêm | `bool` | `True` khi `ngay_ket_thuc` trống và `trang_thai` là `Running` | Phân biệt series còn đang chiếu với series thiếu ngày kết thúc |
| `co_lich_phat` | Cờ do làm sạch thêm | `bool` | `True` khi có `gio_phat` và `cac_ngay_phat` không rỗng | Lọc series có khung ngày–giờ cố định ở bước phân tích |

### 1.4. Quy tắc ép kiểu chung

- Ngày không hợp lệ hoặc ngoài khoảng năm cho phép thì đặt thành thiếu; `ngay_ket_thuc` sớm hơn `ngay_cong_chieu` cũng đặt thành thiếu.
- Số nguyên không hợp lệ (số lẻ như `45.5`, số không dương ở cột thời lượng, số âm ở `so_phieu`) thì đặt thành thiếu.
- Điểm ngoài thang 0–10 thì đặt thành thiếu.
- `gio_phat` sai định dạng `HH:MM` (khớp `^([01]\d|2[0-3]):[0-5]\d$`) thì đặt thành thiếu.

## 2. Chuẩn hóa thể loại

- Nhãn thể loại được đọc từ mục `chuan_hoa_the_loai` trong `cau_hinh.yaml` qua `CauHinh` (không viết cứng hay chép tay nhãn trong mã).
- TV2 và TV3 dùng chung bảng nhãn này để tránh tách trùng các biến thể cùng nghĩa (ví dụ `Science-Fiction` và `Sci-Fi`).
- **Thứ tự thể loại không có nghĩa chính/phụ.** Trong dữ liệu thật, thể loại của IMDb luôn xếp theo bảng chữ cái (100% tiêu đề có từ hai thể loại), còn thứ tự của TVMaze không được tài liệu nào nói là chính/phụ (khoảng 55% danh sách xếp theo bảng chữ cái). Vì vậy **không lấy phần tử đầu làm thể loại chính**.
- Phân tích dùng tất cả thể loại với trọng số `1/k` cho series có `k` thể loại (đã chuẩn hóa nhãn). Nguồn chính là `the_loai_tvmaze`; series có danh sách rỗng thì lấy `the_loai_imdb` bù vào.

## 3. Ý nghĩa ô trống và giá trị đặc biệt

- **Thiếu ngầm:** chuỗi rỗng, `\N`, danh sách rỗng `[]` được coi là thiếu và đổi thành giá trị thiếu thật (`NaN`/`NA`/`NaT`).
- **Làm sạch không loại dòng vì ô trống.** Chỉ bỏ dòng trùng `ma_tvmaze` (giữ dòng đầu). Việc lọc theo phạm vi đề tài thuộc giai đoạn phân tích (`BoLocPhamVi`), để mỗi lần loại dòng đều ghi được số lượng và lý do.
- **Ô trống không phải lúc nào cũng là lỗi:**
  - `ngay_ket_thuc` trống thường là series còn đang chiếu (xem cờ `dang_phat`).
  - `nam_ket_thuc` trống (`\N` ở IMDb) thường là series chưa kết thúc.
  - `gio_phat` hoặc `cac_ngay_phat` trống là series không có lịch cố định (xem cờ `co_lich_phat`).
  - `ten_mang` trống thường là kênh web/streaming; khi đó `loai_mang` cũng trống.
  - `diem_imdb` và `so_phieu` trống là series chưa có điểm hoặc không ghép được với IMDb.
- **Bốn số của `thong_ke_lam_sach`** (mỗi khóa là một số nguyên):

| Khóa | Khuyết tật | Cách đếm |
|---|---|---|
| `gia_tri_thieu` | Thiếu ngầm (chuỗi rỗng, `\N`, `[]`) | Số ô thiếu ngầm đã đổi thành thiếu thật |
| `ban_ghi_trung` | Trùng `ma_tvmaze` | Số dòng bị bỏ |
| `kieu_sai` | Kiểu sai (ngày, giờ, số, điểm đang là chuỗi) | Số ô có giá trị đã ép về đúng kiểu hoặc đặt thành thiếu vì không hợp lệ |
| `danh_muc_chuan_hoa` | Nhãn không thống nhất (`Science-Fiction` và `Sci-Fi`, `STARZ` và `Starz`) | Số ô danh mục có giá trị bị đổi khi chuẩn hóa |

- **Lưu ý khi phân tích:** giờ phát là giờ địa phương của mạng và TVMaze chỉ lưu một lịch cho mỗi series (không có lịch sử đổi khung giờ); điểm IMDb là điểm của cả series, không phải của một khung giờ; `so_phieu` phân bố rất lệch nên dùng logarit hoặc trung vị thay vì trung bình.

## 4. Dữ liệu kiểm thử mẫu và số liệu phễu

- **Bảng sạch mẫu:** một bảng nhỏ (khoảng 20–50 dòng, dưới 100 KB) đặt trong `tests/du_lieu_mau/`, dùng cho test thay vì đọc thư mục `data/`.
- **Phễu phạm vi phân tích:** mỗi bước đếm số series (mỗi series một lần) còn lại sau khi áp dụng liên tiếp các điều kiện sau:

| Bước | Điều kiện |
|---|---|
| 1 | Tất cả series trong bảng sạch |
| 2 | `quoc_gia_mang` là `United States` |
| 3 | `loai_show` là `Scripted` |
| 4 | `ngay_cong_chieu` trong khoảng 2000–2025 |
| 5 | Có `diem_imdb` |
| 6 | Có lịch phát cố định (`co_lich_phat` là `True`) |
| 7 | Có `loai_mang` |

  Số liệu từng bước tính bằng `groupby`/mặt nạ logic trên bảng sạch; số dòng trước và sau làm sạch được ghi trong `ket_qua/tom_tat.json` (`so_dong_tho`, `so_dong_sach`).
