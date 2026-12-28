"""Tính cước theo vùng và khối lượng cho GHN: mỗi vùng một bảng ngưỡng, tra mức bằng bisect."""
from bisect import bisect_left

TABLES = {
    "nội thành": ([500, 1000, 2000, 5000], [22000, 27000, 33000, 45000, 60000]),
    "ngoại thành": ([500, 1000, 3000], [30000, 35000, 42000, 65000]),
    "liên tỉnh": ([500, 1000, 2000, 3000, 5000], [32000, 37000, 45000, 52000, 68000, 90000]),
}


def normalize(text):
    """Có sẵn. Bỏ khoảng trắng hai đầu, đổi sang chữ thường."""
    return text.strip().lower()


def table_error(limits, fees):
    """None nếu bảng hợp lệ (ngưỡng dương, tăng ngặt; số mức cước = số ngưỡng + 1), ngược lại chuỗi lý do."""
    # Kiểm tra số lượng mức cước trước khi kiểm tra giá trị từng ngưỡng.
    if len(fees) != len(limits) + 1:
        return "số mức cước phải nhiều hơn số ngưỡng một"
    # Kiểm tra mọi ngưỡng đều dương và tăng ngặt (không trùng, không giảm).
    for i, limit in enumerate(limits):
        if limit <= 0 or (i > 0 and limit <= limits[i - 1]):
            return "ngưỡng phải dương và tăng dần"
    return None


def quote(zone, weight, tables):
    """Cước (đồng) của một kiện theo vùng và khối lượng (gam); dữ liệu sai trả chuỗi thông báo."""
    normalized_zone = normalize(zone)
    if normalized_zone not in tables:
        return f"Vùng không hợp lệ: {normalized_zone}"
    if weight <= 0:
        return f"Khối lượng không hợp lệ: {weight}"

    limits, fees = tables[normalized_zone]
    # Kiểm tra tính hợp lệ của bảng trước khi tra bằng bisect.
    error = table_error(limits, fees)
    if error is not None:
        return f"Bảng cước lỗi ({normalized_zone}): {error}"

    # Chọn bisect_left vì quy tắc "đến X g" gồm cả ngưỡng:
    # đúng X g vẫn nằm ở mức của ngưỡng X; X + 1 g chuyển sang mức tiếp theo.
    index = bisect_left(limits, weight)
    return fees[index]


def quote_many(orders, tables):
    """Dòng cước của từng đơn (mã, vùng, gam) và dòng tổng; đơn lỗi in lý do, không cộng vào tổng."""
    lines = []
    total_fee = 0
    # Lưu kết quả kiểm tra bảng theo vùng để mỗi bảng chỉ kiểm tra tối đa một lần.
    table_errors = {}

    for order_id, zone, weight in orders:
        normalized_zone = normalize(zone)
        if normalized_zone not in tables:
            lines.append(f"{order_id} | lỗi: Vùng không hợp lệ: {normalized_zone}")
            continue
        if weight <= 0:
            lines.append(f"{order_id} | lỗi: Khối lượng không hợp lệ: {weight}")
            continue

        limits, fees = tables[normalized_zone]
        if normalized_zone not in table_errors:
            table_errors[normalized_zone] = table_error(limits, fees)
        error = table_errors[normalized_zone]
        if error is not None:
            lines.append(f"{order_id} | lỗi: Bảng cước lỗi ({normalized_zone}): {error}")
            continue

        # Chọn bisect_left vì "đến" gồm cả ngưỡng (xem chú thích trong quote).
        fee = fees[bisect_left(limits, weight)]
        total_fee += fee
        lines.append(f"{order_id} | {normalized_zone} | {weight} g | {fee}")

    lines.append(f"Tổng cước: {total_fee}")
    return lines


if __name__ == "__main__":
    orders = [("GH101", "Nội thành", 500), ("GH102", " ngoại thành ", 3000), ("GH103", "liên tỉnh", 3001),
              ("GH104", "LIÊN TỈNH", 120), ("GH105", "hải đảo", 800), ("GH106", "nội thành", 0)]
    for line in quote_many(orders, TABLES):
        print(line)
    broken = {"nội thành": ([500, 500, 2000], [22000, 27000, 33000, 45000])}
    print(quote("nội thành", 700, broken))
    print(quote("nội thành", 700, {"nội thành": ([500, 1000], [22000, 27000])}))
