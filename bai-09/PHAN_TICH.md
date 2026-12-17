# Phân tích và Thiết kế: Sổ tài xế Xanh SM trên bảng băm tự cài

## 1. Phân tích Input / Output

| Hàm / Phương thức | Đầu vào (kiểu dữ liệu) | Trường hợp thường | Trường hợp bẫy (Edge Cases) |
| :--- | :--- | :--- | :--- |
| `is_valid_code(code)` | `code`: `str` | `"TX1001"`, `"tx54321"` → `True` | `""`, `"TX"`, `"TX123"`, `"TX123456"`, `"TX12a4"`, `"AB1234"` → `False` |
| `register(code, name)` | `code`: `str`, `name`: `str` | Trả về `"Đã đăng ký <MÃ>: <name>"`, trạng thái mặc định `"Nghỉ"` | • Mã viết khác kiểu (`" tx1002 "`) được chuẩn hóa trước khi lưu.<br>• Mã đã tồn tại (kể cả khác kiểu): `"Mã đã tồn tại: <MÃ>"`, giữ nguyên tên cũ.<br>• Mã sai dạng: `"Mã không hợp lệ: <MÃ>"`. |
| `set_status(code, status)` | `code`: `str`, `status`: `str` | Trả về `"<MÃ>: <status>"`, cập nhật trạng thái và `_available_count` | • Trạng thái sai (vd `"Bay"`): `"Trạng thái không hợp lệ: Bay"` (không đổi bộ đếm).<br>• Mã không tồn tại: `"Không có tài xế <MÃ>"` (không đổi bộ đếm).<br>• Đặt `"Sẵn sàng"` 2 lần liên tiếp: bộ đếm chỉ tăng 1 lần.<br>• Đổi từ `"Sẵn sàng"` sang trạng thái khác: bộ đếm giảm 1. |
| `lookup(code)` | `code`: `str` | `"<MÃ> \| <Tên> \| <Trạng thái>"` | • Mã không tồn tại: `"Không có tài xế <MÃ>"`.<br>• Mã có khoảng trắng/chữ thường vẫn tìm đúng và in mã đã chuẩn hóa. |
| `count_available()` | Không có tham số | `int`: số tài xế đang `"Sẵn sàng"` | Luôn trả về đúng sau 100.000 lần đăng ký/cập nhật trong `O(1)`. |

## 2. Thiết kế giải pháp

- **Giá trị lưu cho mỗi mã trong `HashTable`:** Lưu một **danh sách 2 phần tử (`list`)** có dạng `[name, status]`, ví dụ `["Nguyễn Văn An", "Nghỉ"]`.
  - Vì `list` là kiểu dữ liệu *mutable* (có thể thay đổi tại chỗ), `set_status` chỉ cần gọi `record = self._table.get(norm_code)` rồi gán trực tiếp `record[1] = status`. Thay đổi này phản ánh ngay trong bảng băm mà không cần gọi `put()` lại.
- **Sơ đồ một ô (bucket) của bảng băm sau khi đăng ký `TX1001` và `TX1002`:**
  Giả sử `hash("TX1001") % capacity == i` và `hash("TX1002") % capacity == j`:
  - Nếu rơi vào 2 bucket khác nhau:
    ```text
    _buckets[i] -> [ ("TX1001", ["Nguyễn Văn An", "Nghỉ"]) ]
    _buckets[j] -> [ ("TX1002", ["Trần Thị Bình", "Nghỉ"]) ]
    ```
  - Nếu xảy ra đụng độ (cùng bucket `k`):
    ```text
    _buckets[k] -> [ ("TX1001", ["Nguyễn Văn An", "Nghỉ"]), ("TX1002", ["Trần Thị Bình", "Nghỉ"]) ]
    ```

## 3. Chạy tay sáu lệnh `set_status` của kịch bản

Trạng thái ban đầu trước 6 lệnh: `TX1001 = "Nghỉ"`, `TX1002 = "Nghỉ"`, `_available_count = 0`.

| Lần | Lệnh gọi | Kết quả trả về | Trạng thái `TX1001` | Trạng thái `TX1002` | `_available_count` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `set_status("TX1001", "Sẵn sàng")` | `TX1001: Sẵn sàng` | `Sẵn sàng` | `Nghỉ` | `1` |
| 2 | `set_status("tx1002", "Sẵn sàng")` | `TX1002: Sẵn sàng` | `Sẵn sàng` | `Sẵn sàng` | `2` |
| 3 | `set_status("TX1002", "Đang chở khách")` | `TX1002: Đang chở khách` | `Sẵn sàng` | `Đang chở khách` | `1` |
| 4 | `set_status("TX1001", "Sẵn sàng")` | `TX1001: Sẵn sàng` | `Sẵn sàng` | `Đang chở khách` | `1` (không tăng đôi) |
| 5 | `set_status("tx9999", "Nghỉ")` | `Không có tài xế TX9999` | `Sẵn sàng` | `Đang chở khách` | `1` |
| 6 | `set_status("TX1001", "Bay")` | `Trạng thái không hợp lệ: Bay` | `Sẵn sàng` | `Đang chở khách` | `1` |

## 4. Vì sao `count_available()` không được duyệt cả bảng?

- Duyệt cả bảng có độ phức tạp $O(N)$ cho mỗi lần gọi. Màn hình điều phối gọi hàm này liên tục; khi số lượng tài xế lớn, việc quét toàn bộ bảng băm sẽ gây chậm và lãng phí tài nguyên.
- Với **100.000 tài xế** và **100.000 lần gọi** `count_available()`, nếu duyệt cả bảng sẽ tốn khoảng:
  $$100.000 \times 100.000 = 10^{10} \text{ (10 tỷ) phép so sánh}$$
  Con số này chắc chắn vượt quá giới hạn 3 giây trong Python. Nhờ duy trì biến `_available_count`, mỗi lần gọi chỉ tốn $O(1)$ (1 phép trả về giá trị).

## 5. Kiểm tra mã đã tồn tại trong `register` và lý do phải chuẩn hóa trước

- **Cách kiểm tra đạt trung bình $O(1)$:** Gọi trực tiếp `self._table.get(norm_code) is not None`. Bảng băm tính chỉ số bucket bằng hàm băm và chỉ duyệt danh sách rất ngắn trong bucket đó (trung bình $O(1)$ nhờ tự mở rộng khi vượt `load_factor`).
- **Vì sao phải chuẩn hóa trước khi kiểm tra:** Nếu không chuẩn hóa bằng `normalize(code)` trước, chuỗi `"tx1001"` và `"TX1001"` sẽ cho ra hai giá trị băm khác nhau, khiến kiểm tra trùng bị lọt (một tài xế bị đăng ký nhiều lần) và tra cứu thất bại.

## 6. Bộ dữ liệu thử nghiệm (phủ đủ 5 bẫy)

| STT | Bẫy | Đầu vào | Kết quả mong đợi (tính tay) | Kết quả chạy thật |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Bẫy 1 (Mã khác kiểu) | `register(" tx1002 ", "Trần Thị Bình")` | `"Đã đăng ký TX1002: Trần Thị Bình"` | `"Đã đăng ký TX1002: Trần Thị Bình"` |
| 2 | Bẫy 2 (Đăng ký trùng) | `register("Tx1002", "Người Khác")` | `"Mã đã tồn tại: TX1002"` (giữ tên cũ) | `"Mã đã tồn tại: TX1002"` |
| 3 | Bẫy 3 (Mã sai dạng) | `register("TX12a4", "A")`, `register("TX123", "B")`, `register("TX123456", "C")`, `register("", "D")` | Đều trả `"Mã không hợp lệ: ..."` | Đều trả `"Mã không hợp lệ: ..."` |
| 4 | Bẫy 4 (Bộ đếm trùng) | `set_status("TX1002", "Sẵn sàng")` gọi 2 lần | `count_available() == 1` | `count_available() == 1` |
| 5 | Bẫy 4 (Đổi trạng thái / Lệnh lỗi) | `set_status("TX1002", "Đang chở khách")`, `set_status("TX1002", "Bay")` | `count_available() == 0`, trả lỗi `"Trạng thái không hợp lệ: Bay"` | `count_available() == 0`, trả lỗi `"Trạng thái không hợp lệ: Bay"` |
| 6 | Bẫy 5 (Hiệu năng) | Đăng ký 100.000 tài xế, đổi trạng thái 50.000, gọi `count_available()` 100.000 lần | Chạy xong `< 3` giây | Chạy xong `< 3` giây |

## 7. Phân tích độ phức tạp (Big-O)

Gọi $N$ là số tài xế hiện có trong sổ:

| Hàm / Phương thức | Thời gian | Bộ nhớ phụ | Lý do |
| :--- | :--- | :--- | :--- |
| `is_valid_code(code)` | $O(1)$ | $O(1)$ | Chuẩn hóa và khớp regex trên chuỗi có độ dài cố định (tối đa 7 ký tự hợp lệ). |
| `register(code, name)` | $O(1)$ trung bình *(khấu hao)*<br>$O(N)$ trường hợp xấu nhất khi `resize` | $O(1)$ *(hoặc $O(N)$ khi `resize`)* | Tra cứu `get` và chèn `put` trên `HashTable` tốn trung bình $O(1)$. |
| `set_status(code, status)` | $O(1)$ trung bình | $O(1)$ | Kiểm tra `status` trong tuple 3 phần tử tốn $O(1)$, `get` trung bình $O(1)$, sửa trực tiếp `record[1]` và `_available_count` tốn $O(1)$. |
| `lookup(code)` | $O(1)$ trung bình | $O(1)$ | Gọi `get` trên `HashTable` và ghép chuỗi kết quả. |
| `count_available()` | $O(1)$ | $O(1)$ | Chỉ trả về trực tiếp giá trị biến nguyên `_available_count`. |