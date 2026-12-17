# Phân tích lỗi: Bộ nhớ đệm báo giá cước của Xanh SM

## 1. Chạy tay hàm `quote` của mã hiện tại trên bốn lần hỏi giá đầu tiên

Với mã lỗi hiện tại, `key = int(distance_km)`.

| Lần | Lời gọi | `key` tạo ra | Có gọi dịch vụ không? | Giá trả về | Trạng thái `_cache` sau lời gọi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `quote(5.2, "Bike")` | `5` | Có (`calls = 1`) | `35400` | `{5: 35400}` |
| 2 | `quote(5.2, "Car")` | `5` | Không | `35400` | `{5: 35400}` |
| 3 | `quote(5.8, "Bike")` | `5` | Không | `35400` | `{5: 35400}` |
| 4 | `quote(5.24, "Bike")` | `5` | Không | `35400` | `{5: 35400}` |

## 2. Vì sao `Car 5.2 km` trả giá của `Bike`?

- **Nguyên nhân:** Khóa `key = int(distance_km)` chỉ lấy phần nguyên của quãng đường, **thiếu thông tin loại xe (`vehicle`)**. Do đó `Bike 5.2 km` và `Car 5.2 km` đều tạo ra chung khóa là `5`. Vì `Bike` được gọi trước và lưu vào `_cache[5]`, khi hỏi `Car` hệ thống thấy khóa `5` đã tồn tại nên trả lại giá của `Bike`.
- **Vì sao không dùng `list` `[quãng đường, loại xe]` làm khóa:** Khóa của `dict` trong Python bắt buộc phải là kiểu dữ liệu *hashable* (bất biến - *immutable*). `list` là kiểu có thể thay đổi (*mutable*), nên không thể băm được; nếu dùng sẽ gặp lỗi `TypeError: unhashable type: 'list'`. Do đó cần dùng `tuple`: `(round(distance_km, 1), vehicle)`.

## 3. Phân biệt `int(distance_km)` và `round(distance_km, 1)`

| Quãng đường | `int(distance_km)` | `round(distance_km, 1)` |
| :--- | :--- | :--- |
| `5.2` | `5` | `5.2` |
| `5.24` | `5` | `5.2` |
| `5.8` | `5` | `5.8` |
| `5.25` | `5` | `5.2` |

- **Khóa trùng nhau khi dùng `int()`:** Cả 4 quãng đường (`5.2`, `5.24`, `5.8`, `5.25`) đều bị cắt bỏ phần thập phân và trùng nhau ở khóa `5`.
- **Khóa trùng nhau khi dùng `round(..., 1)`:** `5.2`, `5.24` và `5.25` (trong Python 3 do quy tắc làm tròn nhị phân dấu phẩy động) cùng tạo ra khóa `5.2`; riêng `5.8` tạo ra khóa `5.8`.

## 4. Hậu quả khi gọi dịch vụ với quãng đường gốc thay vì quãng đường đã làm tròn

Nếu truyền `distance_km` gốc vào `self._service.price(...)`, giá lưu trong bộ nhớ đệm sẽ **phụ thuộc vào thứ tự yêu cầu đầu tiên** đến với khóa đó, làm kết quả không nhất quán.

**Ví dụ (xe `Bike`, `surge = 1.0`, cùng khóa `(5.2, "Bike")`):**
- **Thứ tự 1:** Gọi `quote(5.24, "Bike")` trước $\rightarrow$ khóa `(5.2, "Bike")` lưu giá tính từ `5.24` là `35500`. Sau đó gọi `quote(5.2, "Bike")` lại nhận giá `35500`.
- **Thứ tự 2:** Gọi `quote(5.2, "Bike")` trước $\rightarrow$ khóa `(5.2, "Bike")` lưu giá tính từ `5.2` là `35400`. Sau đó gọi `quote(5.24, "Bike")` lại nhận giá `35400`.

## 5. Vì sao `self._cache.clear` không xóa gì và Python không báo lỗi?

- **Nguyên nhân:** `self._cache.clear` chỉ là **tham chiếu tới đối tượng phương thức** chứ chưa thực hiện lời gọi hàm. Trong Python, một biểu thức chỉ trả về đối tượng rồi bỏ qua là cú pháp hợp lệ nên trình thông dịch không báo lỗi.
- **Cách sửa:** Thêm dấu ngoặc đơn để gọi phương thức: `self._cache.clear()`.

## 6. Số lần gọi dịch vụ và thời gian tiết kiệm

- **Sau khi sửa:** Trước khi gọi `reset()`, kịch bản gọi dịch vụ **3 lần** (`(5.2, "Bike")`, `(5.2, "Car")`, `(5.8, "Bike")`). Tính cả 1 lần sau khi `reset()` ở giờ cao điểm thì tổng cộng là **4 lần**.
- **Không có bộ nhớ đệm:** Tổng cộng **1.005 lần** gọi (4 lần đầu + 1.000 lần trong vòng lặp + 1 lần giờ cao điểm).
- **Thời gian tiết kiệm (mỗi lần 300 ms):**
  - Số lần gọi tiết kiệm: `1005 - 4 = 1001` lần.
  - Thời gian tiết kiệm: `1001 * 300 ms = 300.300 ms = 300,3 giây` (khoảng 5 phút).

## 7. Năm bộ dữ liệu thử nghiệm

| STT | Kịch bản thử nghiệm | Các lời gọi | Kết quả mong đợi |
| :--- | :--- | :--- | :--- |
| 1 | Cùng quãng đường, hai loại xe | `quote(5.2, "Bike")`, `quote(5.2, "Car")` | Trả về `35400` và `90700`; `calls = 2`, `size() = 2` |
| 2 | Hai quãng đường làm tròn về cùng `0.1` km | `quote(5.2, "Bike")`, `quote(5.24, "Bike")` | Cả hai trả về `35400`; `calls = 1`, `size() = 1` |
| 3 | Hỏi lại sau khi gọi `reset()` | `quote(5.2, "Car")` $\rightarrow$ `surge = 1.5` $\rightarrow$ `reset()` $\rightarrow$ `quote(5.2, "Car")` | Trước reset: `90700`. Sau reset: `136100`; `size() = 1` |
| 4 | Giờ cao điểm đổi mà không `reset()` | `quote(5.2, "Car")` $\rightarrow$ `surge = 1.5` $\rightarrow$ `quote(5.2, "Car")` | Vẫn trả về giá cũ `90700` từ bộ nhớ đệm, không gọi lại dịch vụ |
| 5 | 1.000 lần hỏi cùng khóa | Lặp 1.000 lần `quote(5.2, "Car")` | Mọi lần đều trả `90700`; `calls = 1`, `size() = 1` |

## 8. Ước lượng dung lượng bộ nhớ đệm và khi nào không đáng dùng

- **Có lớn mãi không?** Không, vì quãng đường di chuyển thực tế có giới hạn và đã được rời rạc hóa theo bước `0.1` km, đồng thời số lượng loại xe là hữu hạn.
- **Số khóa tối đa (từ `0.1` đến `50.0` km, 2 loại xe):**
  - Số mức quãng đường: `50.0 / 0.1 = 500` mức.
  - Tổng số khóa tối đa: `500 * 2 = 1.000` khóa.
- **Khi nào bộ nhớ đệm không đáng dùng:** Khi khóa có quá nhiều giá trị khác nhau hiếm khi lặp lại (ví dụ dùng tọa độ GPS chính xác thay vì làm tròn quãng đường), khi dữ liệu thay đổi quá nhanh khiến bộ nhớ đệm liên tục phải xóa (`reset()`), hoặc khi chi phí tính toán gốc rất nhỏ và nhanh hơn chi phí duy trì bộ nhớ đệm.