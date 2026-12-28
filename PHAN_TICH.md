# Phân tích và thiết kế: cước theo vùng và khối lượng

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `table_error(limits, fees)` | `limits: list[int]` (ngưỡng gam), `fees: list[int]` (mức cước đồng) | `None` nếu `len(fees) == len(limits) + 1` và mọi ngưỡng đều dương, tăng ngặt (kể cả `limits = []`, `fees = [9]`). | - Bẫy 3 (thiếu/thừa mức cước): `"số mức cước phải nhiều hơn số ngưỡng một"` (ưu tiên kiểm tra trước).<br>- Bẫy 3 (ngưỡng `<= 0`, trùng, hoặc giảm): `"ngưỡng phải dương và tăng dần"`. |
| `quote(zone, weight, tables)` | `zone: str`, `weight: int` (gam), `tables: dict[str, tuple[list[int], list[int]]]` | `int` — mức cước tương ứng với chỉ số `bisect_left(limits, weight)` (Bẫy 1: đúng ngưỡng giữ mức hiện tại, ngưỡng + 1 lên mức tiếp theo; Bẫy 2: tên vùng khác hoa/thường hoặc dư khoảng trắng đầu/cuối vẫn tra đúng). | - Bẫy 2 (vùng lạ sau `normalize`): `"Vùng không hợp lệ: <vùng đã chuẩn hóa>"`.<br>- Bẫy 4 (`weight <= 0`): `"Khối lượng không hợp lệ: <weight>"`.<br>- Bẫy 3 (bảng của vùng lỗi): `"Bảng cước lỗi (<vùng đã chuẩn hóa>): <lý do từ table_error>"`.<br>- Không sửa `tables`. |
| `quote_many(orders, tables)` | `orders: list[tuple[str, str, int]]` gồm `(mã đơn, vùng, gam)`, `tables: dict[str, tuple[list[int], list[int]]]` | `list[str]`: mỗi đơn hợp lệ một dòng `"<mã> \| <vùng chuẩn hóa> \| <gam> g \| <cước>"`, dòng cuối `"Tổng cước: <tổng>"`. | - Bẫy 2/3/4 (đơn lỗi): `"<mã> \| lỗi: <thông báo của 2.2>"` và **không** cộng vào tổng.<br>- Bẫy 4 (`orders` rỗng): `["Tổng cước: 0"]`, không sửa `tables`.<br>- Bẫy 5 (100.000 đơn): hoàn thành trong `< 2 giây`. |

## 2. Chọn `bisect_left` hay `bisect_right`

Bảng `"liên tỉnh"`:
- `limits = [500, 1000, 2000, 3000, 5000]`
- `fees   = [32000, 37000, 45000, 52000, 68000, 90000]`

Theo quy tắc **"đến X g"** gồm cả ngưỡng:
- Kiện nặng **đúng** `X` g vẫn thuộc mức của ngưỡng `X` (`limits[i] >= weight` đầu tiên).
- Kiện nặng `X + 1` g vượt qua ngưỡng `X` nên phải sang mức tiếp theo (`i + 1`).

`bisect_left(limits, w)` trả về chỉ số `i` nhỏ nhất sao cho `limits[i] >= w` (tức số lượng ngưỡng **nhỏ hơn hẳn** `w`). Do đó khi `w == limits[i]`, `bisect_left` trả `i` (giữ đúng mức ngưỡng `X`), còn khi `w == limits[i] + 1`, nó trả `i + 1` (lên mức trên). Ngược lại, `bisect_right(limits, w)` trả về chỉ số của ngưỡng đầu tiên **lớn hơn hẳn** `w`, nên khi `w == limits[i]` sẽ bị đẩy nhầm lên `i + 1` (tính đắt hơn một bậc).

Vì vậy ta chọn **`bisect_left`**.

| Gam (liên tỉnh) | `bisect_left` (chỉ số → cước) | `bisect_right` (chỉ số → cước) | Cước đúng |
|---:|---|---|---:|
| 500 | `0` → `32000` | `1` → `37000` | `32000` |
| 501 | `1` → `37000` | `1` → `37000` | `37000` |
| 3000 | `3` → `52000` | `4` → `68000` | `52000` |
| 3001 | `4` → `68000` | `4` → `68000` | `68000` |

## 3. Bảng lỗi `[500, 500, 2000]`

Giả sử bảng vùng `"nội thành"` bị sửa nhầm thành:
- `limits = [500, 500, 2000]` (chỉ số `0, 1, 2`)
- `fees   = [22000, 27000, 33000, 45000]` (chỉ số `0, 1, 2, 3`)

Hàm `bisect_left` **không tự kiểm tra** tính tăng ngặt của danh sách, chỉ so sánh nhị phân trên mảng đầu vào và trả về một chỉ số hợp lệ trong `[0, len(limits)]`:

1. **Với `weight = 500`:**
   - Khởi tạo `lo = 0, hi = 3`.
   - Bước 1: `mid = (0 + 3) // 2 = 1`, `limits[1] = 500 >= 500` ⇒ `hi = 1`.
   - Bước 2: `mid = (0 + 1) // 2 = 0`, `limits[0] = 500 >= 500` ⇒ `hi = 0`.
   - Dừng vì `lo == hi == 0` ⇒ trả chỉ số `0` ⇒ `fees[0] = 22000`.
2. **Với `weight = 700`:**
   - Khởi tạo `lo = 0, hi = 3`.
   - Bước 1: `mid = (0 + 3) // 2 = 1`, `limits[1] = 500 < 700` ⇒ `lo = 2`.
   - Bước 2: `mid = (2 + 3) // 2 = 2`, `limits[2] = 2000 >= 700` ⇒ `hi = 2`.
   - Dừng vì `lo == hi == 2` ⇒ trả chỉ số `2` ⇒ `fees[2] = 33000`.

**Vì sao tra vẫn ra số nhưng sai ý nghĩa?**
- Vì `len(fees) = len(limits) + 1 = 4`, nên mọi chỉ số trả về đều nằm trong `0..3` và truy cập `fees[index]` không hề ném lỗi.
- Tuy nhiên, ngưỡng `500` bị lặp ở cả chỉ số `0` và `1` tạo ra một **mức cước chết** (`fees[1] = 27000`): không có khối lượng `w` nào cho `bisect_left` trả `1` (nếu `w <= 500` thì trả `0`, nếu `w > 500` thì vượt qua cả hai phần tử `500` và trả ít nhất `2`).
- Hậu quả: kiện `700 g` (thực chất thuộc khoảng `(500, 2000]`) bị tính nhảy vọt lên `fees[2] = 33000` thay vì `27000`, và mọi kiện vượt `500 g` đều bị thu lệch một bậc mà không có cảnh báo nào nếu không gọi `table_error` trước.

## 4. Thiết kế `quote` và lưu đồ

Các bước xử lý của `quote(zone, weight, tables)` theo đúng thứ tự kiểm tra:

- **B1:** Chuẩn hóa tên vùng: `normalized_zone = normalize(zone)` (cắt khoảng trắng hai đầu, chuyển chữ thường).
- **B2:** Kiểm tra vùng tồn tại trong `tables`. Nếu không có, trả `f"Vùng không hợp lệ: {normalized_zone}"`.
- **B3:** Kiểm tra khối lượng dương (`weight <= 0`). Nếu sai, trả `f"Khối lượng không hợp lệ: {weight}"`.
- **B4:** Lấy `(limits, fees) = tables[normalized_zone]` và gọi `error = table_error(limits, fees)`. Nếu `error is not None`, trả `f"Bảng cước lỗi ({normalized_zone}): {error}"`.
- **B5:** Tra chỉ số mức cước bằng `index = bisect_left(limits, weight)`.
- **B6:** Trả về `fees[index]` (số nguyên, không sửa `tables`).

```mermaid
flowchart TD
    Start(["Bắt đầu quote(zone, weight, tables)"]) --> B1["B1: normalized_zone = normalize(zone)"]
    B1 --> B2{"B2: normalized_zone in tables?"}
    B2 -- "Không" --> E1(["Trả: Vùng không hợp lệ: {normalized_zone}"])
    B2 -- "Có" --> B3{"B3: weight <= 0?"}
    B3 -- "Có" --> E2(["Trả: Khối lượng không hợp lệ: {weight}"])
    B3 -- "Không" --> B4["B4: error = table_error(limits, fees)"]
    B4 --> CheckErr{"error is not None?"}
    CheckErr -- "Có" --> E3(["Trả: Bảng cước lỗi ({normalized_zone}): {error}"])
    CheckErr -- "Không" --> B5["B5: index = bisect_left(limits, weight)"]
    B5 --> B6(["B6: Trả fees[index]"])
```

## 5. Bộ dữ liệu thử

| Bẫy / Trường hợp | Đầu vào | Kết quả mong đợi (tính tay) | Kết quả chạy thật |
|---|---|---|---|
| Bẫy 1 (đúng ngưỡng) | `quote("nội thành", 500, TABLES)` | `22000` | `22000` |
| Bẫy 1 (ngưỡng + 1) | `quote("liên tỉnh", 3001, TABLES)` | `68000` | `68000` |
| Bẫy 2 (khoảng trắng, chữ hoa) | `quote(" ngoại thành ", 3000, TABLES)` / `quote("LIÊN TỈNH", 120, TABLES)` | `42000` / `32000` | `42000` / `32000` |
| Bẫy 2 (vùng lạ) | `quote("hải đảo", 800, TABLES)` | `"Vùng không hợp lệ: hải đảo"` | `'Vùng không hợp lệ: hải đảo'` |
| Bẫy 3 (ngưỡng trùng) | `quote("nội thành", 700, {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])})` | `"Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần"` | `'Bảng cước lỗi (nội thành): ngưỡng phải dương và tăng dần'` |
| Bẫy 3 (thiếu mức cước) | `quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])})` | `"Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một"` | `'Bảng cước lỗi (nội thành): số mức cước phải nhiều hơn số ngưỡng một'` |
| Bẫy 3 (ngưỡng không dương / rỗng hợp lệ) | `table_error([0, 500], [1, 2, 3])` / `table_error([], [9])` | `"ngưỡng phải dương và tăng dần"` / `None` | `'ngưỡng phải dương và tăng dần'` / `None` |
| Bẫy 4 (khối lượng không dương) | `quote("nội thành", 0, TABLES)` / `quote("nội thành", -10, TABLES)` | `"Khối lượng không hợp lệ: 0"` / `"Khối lượng không hợp lệ: -10"` | `'Khối lượng không hợp lệ: 0'` / `'Khối lượng không hợp lệ: -10'` |
| Bẫy 4 (danh sách đơn rỗng) | `quote_many([], TABLES)` | `["Tổng cước: 0"]` | `['Tổng cước: 0']` |
| Bẫy 5 (100.000 đơn, 3 vùng) | 100.000 đơn ngẫu nhiên (`random.Random(19)`) trong `test_100000_don_trong_2_giay` | `< 2 giây`, dòng cuối `"Tổng cước: 5635449000"` | `0.0813s`, `'Tổng cước: 5635449000'` |

## 6. Độ phức tạp và kiểm tra bảng một lần

Gọi `m` là số đơn trong `orders`, `k` là số ngưỡng tối đa trong mỗi bảng cước, và `z` là số vùng thực tế được tra cứu trong `tables` (ở bài này `z = 3`).

- **Nếu gọi `quote` lặp lại (kiểm tra bảng ở mỗi đơn):**
  - Mỗi lần gọi `quote`: `table_error` tốn `O(k)` để duyệt toàn bộ danh sách ngưỡng; `bisect_left` tốn `O(log k)`.
  - Với `m` đơn: tổng thời gian là **`O(m · (k + log k)) = O(m · k)`**.
  - Khi `k` nhỏ (3–5 ngưỡng) thì độ trễ chưa lớn, nhưng nếu bảng cước có hàng trăm/nghìn ngưỡng và `m = 100.000` (hoặc lớn hơn nữa), việc lặp lại `table_error` **chắc chắn làm chậm** hệ thống một cách lãng phí vì bảng cước không thay đổi trong cùng một lô xuất hóa đơn.
- **Đề xuất kiểm tra mỗi bảng một lần (đã áp dụng trong `quote_many`):**
  - Dùng dict cục bộ `table_errors = {}` trong `quote_many` để lưu kết quả `table_error(limits, fees)` theo từng vùng đã gặp (hoặc tiền kiểm tra toàn bộ `tables` trước vòng lặp nếu muốn từ chối cả vùng chưa dùng).
  - Mỗi bảng chỉ được quét `O(k)` **tối đa một lần**, còn `m` đơn chỉ tốn `O(log k)` cho `bisect_left` và `O(1)` tra cứu dict.
  - **Độ phức tạp thời gian:** **`O(z · k + m · log k)`** (giảm từ `O(m · k)` xuống tuyến tính theo `m · log k`, không làm biến đổi `tables`).
  - **Độ phức tạp không gian phụ:** **`O(z + m)`** (`O(z)` cho `table_errors`, `O(m)` cho danh sách dòng kết quả trả về).
  - **Thực nghiệm:** 100.000 đơn trên 3 vùng chạy hết **`0.0813 giây`** (nhanh gấp ~24 lần so với ngưỡng 2 giây của đề bài).
