import re

VALID_STATUSES = ("Sẵn sàng", "Đang chở khách", "Nghỉ")
_CODE_PATTERN = re.compile(r"^TX\d{4,5}$")


def normalize(code):
    """Có sẵn. Chuẩn hóa mã tài xế: bỏ khoảng trắng hai đầu và viết hoa."""
    return code.strip().upper()


class HashTable:
    """Có sẵn. Bảng băm tự mở rộng dùng chaining (danh sách liên kết/mảng động trong từng bucket)."""

    def __init__(self, capacity=8, load_factor=0.75):
        self._capacity = capacity
        self._load_factor = load_factor
        self._size = 0
        self._buckets = [[] for _ in range(self._capacity)]

    def _hash(self, key):
        return hash(key) % self._capacity

    def _resize(self):
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [[] for _ in range(self._capacity)]
        self._size = 0
        for bucket in old_buckets:
            for k, v in bucket:
                self.put(k, v)

    def put(self, key, value):
        if (self._size + 1) / self._capacity > self._load_factor:
            self._resize()
        idx = self._hash(key)
        bucket = self._buckets[idx]
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1

    def get(self, key):
        idx = self._hash(key)
        for k, v in self._buckets[idx]:
            if k == key:
                return v
        return None

    def __len__(self):
        return self._size


def is_valid_code(code):
    """Trả về True nếu mã (đã chuẩn hóa) có dạng TX theo sau là 4 hoặc 5 chữ số. O(1)."""
    if not isinstance(code, str):
        return False
    return bool(_CODE_PATTERN.match(normalize(code)))


class DriverRegistry:
    """Sổ tài xế dùng HashTable tự cài, không dùng dict/set của Python."""

    def __init__(self):
        self._table = HashTable()
        # Lưu bộ đếm trực tiếp để count_available() đạt O(1)
        self._available_count = 0

    def register(self, code, name):
        norm_code = normalize(code)
        if not is_valid_code(norm_code):
            return f"Mã không hợp lệ: {norm_code}"

        # Tra cứu trực tiếp trên HashTable: trung bình O(1)
        if self._table.get(norm_code) is not None:
            return f"Mã đã tồn tại: {norm_code}"

        # Lưu list [tên, trạng thái] để set_status có thể sửa trực tiếp (in-place)
        # mà không cần gọi put() lại.
        self._table.put(norm_code, [name, "Nghỉ"])
        return f"Đã đăng ký {norm_code}: {name}"

    def set_status(self, code, status):
        # Kiểm tra trạng thái hợp lệ trước khi tra cứu tài xế
        if status not in VALID_STATUSES:
            return f"Trạng thái không hợp lệ: {status}"

        norm_code = normalize(code)
        record = self._table.get(norm_code)
        if record is None:
            return f"Không có tài xế {norm_code}"

        old_status = record[1]
        if old_status != status:
            # Cập nhật bộ đếm sẵn sàng theo sự thay đổi trạng thái: O(1)
            if old_status == "Sẵn sàng":
                self._available_count -= 1
            if status == "Sẵn sàng":
                self._available_count += 1
            # Sửa trực tiếp phần tử trạng thái trong list (tham chiếu trong HashTable)
            record[1] = status

        return f"{norm_code}: {status}"

    def lookup(self, code):
        norm_code = normalize(code)
        record = self._table.get(norm_code)
        if record is None:
            return f"Không có tài xế {norm_code}"
        return f"{norm_code} | {record[0]} | {record[1]}"

    def count_available(self):
        # Trả về biến đếm đã duy trì sẵn: O(1), không duyệt bảng
        return self._available_count


if __name__ == "__main__":
    reg = DriverRegistry()
    print(reg.register("tx1001", "Nguyễn Văn An"))
    print(reg.register(" TX1002 ", "Trần Thị Bình"))
    print(reg.register("Tx1001", "Người Trùng"))
    print(reg.register("tx12a4", "Mã Sai"))
    print(reg.set_status("TX1001", "Sẵn sàng"))
    print(reg.set_status("tx1002", "Sẵn sàng"))
    print(reg.set_status("TX1002", "Đang chở khách"))
    print(reg.set_status("TX1001", "Sẵn sàng"))
    print(reg.set_status("tx9999", "Nghỉ"))
    print(reg.set_status("TX1001", "Bay"))
    print(reg.lookup(" tx1002 "), "/", reg.lookup("TX7777"))
    print("Đang sẵn sàng:", reg.count_available())