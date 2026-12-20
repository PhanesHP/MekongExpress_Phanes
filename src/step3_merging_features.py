"""BƯỚC 3 - Ẩn danh hóa, gộp bảng và tạo đặc trưng (nhóm Phanes).

MỤC TIÊU CỦA BƯỚC NÀY
    1. Ẩn danh dữ liệu cá nhân (theo Luật Bảo vệ dữ liệu cá nhân).
    2. Gộp 6 bảng thành MỘT bảng Master (mỗi dòng = một vận đơn, đủ mọi thông tin).
    3. Tính các cột chỉ số: doanh thu, chi phí, lợi nhuận, biên lợi nhuận, tháng, quý, thứ.

PHẦN CỐT LÕI (đọc kỹ phần này trước khi vấn đáp)
    - Hàm build_master()   : trọng tâm của bước 3, gồm 4 khối theo thứ tự:
                             (1) ẩn danh -> (2) gộp 6 bảng -> (3) tính chỉ số tài chính
                             -> (4) tách tháng, quý, thứ.
    - Vòng lặp "for ... in steps": đoạn gộp bảng. Mỗi vòng là một lệnh merge(how="left") kèm
                             assert kiểm tra số dòng không đổi (chống nhân bản dòng).
    - 5 công thức chỉ số   : Doanh_thu_gop, Doanh_thu_thuan, Chi_phi_nhien_lieu, Loi_nhuan_gop,
                             Bien_loi_nhuan. Đây là nền cho toàn bộ kết quả ở bước 4 và 5.
    - Hàm sha12()          : ẩn danh người gửi bằng SHA-256.
    - Tệp đầu ra           : data/processed/mekongexpress_master_clean.csv (1.225 dòng x 37 cột).

CÂU HỎI THƯỜNG GẶP KHI VẤN ĐÁP
    H: SHA-256 là gì? Có giải ngược ra mã gốc được không?
    Đ: Là hàm băm một chiều: cùng đầu vào luôn cho cùng kết quả, nhưng từ kết quả không suy ngược
       ra đầu vào. Nên vẫn đếm/nhóm theo người gửi được mà không biết người đó là ai. Giữ 12 ký tự
       đầu cho gọn.
    H: LEFT JOIN khác INNER JOIN thế nào? Vì sao dùng LEFT?
    Đ: LEFT JOIN giữ TẤT CẢ dòng của bảng bên trái (vận đơn), dòng nào không có đối tượng khớp thì
       ô bên phải là NaN. INNER JOIN sẽ làm mất vận đơn không có đánh giá. Ở đây 835 đánh giá cho
       1.225 vận đơn nên bắt buộc dùng LEFT.
    H: assert len(master) == n0 để làm gì?
    Đ: Phát hiện sớm lỗi "nhân bản dòng". Nếu bảng bên phải có khóa trùng, JOIN sẽ nhân đôi dòng và
       làm doanh thu bị tính gấp. assert dừng chương trình nếu số dòng đổi.
    H: Vì sao dùng khối lượng x đơn giá chứ không dùng cột shipping_fee có sẵn?
    Đ: Đề quy định công thức, và shipping_fee còn 32 ô thiếu. Nhờ vậy mọi đơn dùng chung một cách tính.
    H: "Vector hóa" nghĩa là gì?
    Đ: Tính cả cột một lần (cột A * cột B), không dùng vòng lặp từng dòng. Nhanh hơn và gọn hơn nhiều.
"""
import hashlib                          # thư viện băm (có sẵn trong Python), dùng cho SHA-256
import sys                              # chỉnh bảng mã in ra màn hình

import pandas as pd                     # thư viện xử lý bảng

from step1_ingestion import BASE_DIR, load_data   # đường dẫn gốc và hàm đọc dữ liệu (bước 1)
from step2_cleaning import clean_data             # hàm làm sạch dữ liệu (bước 2)

PROCESSED_DIR = BASE_DIR / "data" / "processed"  # nơi lưu dữ liệu đã xử lý
MASTER_FILE = PROCESSED_DIR / "mekongexpress_master_clean.csv"
# Bảng đổi số thứ tự ngày trong tuần (0 = thứ Hai ... 6 = Chủ nhật) sang tiếng Việt
THU = {0: "Thứ 2", 1: "Thứ 3", 2: "Thứ 4", 3: "Thứ 5", 4: "Thứ 6", 5: "Thứ 7", 6: "Chủ nhật"}


def sha12(value) -> str:
    """Băm một chiều SHA-256, lấy 12 ký tự đầu.

    str(value).encode("utf-8")  : đổi giá trị thành chuỗi rồi thành dãy byte (hàm băm cần byte)
    hashlib.sha256(...)         : thực hiện băm
    .hexdigest()                : kết quả dạng chuỗi 64 ký tự hệ 16
    [:12]                       : lấy 12 ký tự đầu
    """
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()[:12]


def build_master(clean: dict, save: bool = True) -> tuple[pd.DataFrame, list]:
    """Trả về (bảng Master, nhật ký). Không sửa các bảng đầu vào."""
    log = []   # nhật ký các việc đã làm, để in ra màn hình
    tables = {name: df.copy() for name, df in clean.items()}  # sửa bản sao, giữ nguyên đầu vào
    shipments = tables["shipments"]   # bảng vận đơn: sẽ là bảng gốc (bên trái) khi gộp
    feedback = tables["feedback"]     # bảng đánh giá: cần xóa cột số điện thoại

    # ------------------------------------------------------------------
    # 1. ẨN DANH
    #    - Thay sender_id (mã người gửi) bằng sender_hash rồi XÓA cột sender_id gốc.
    #    - Xóa hẳn cột số điện thoại che mờ của người nhận.
    #    Làm trước khi gộp để dữ liệu nhạy cảm không đi vào bảng Master hay file lưu ra.
    # ------------------------------------------------------------------
    shipments["sender_hash"] = shipments["sender_id"].map(sha12)  # map: áp dụng hàm cho từng ô
    shipments = shipments.drop(columns=["sender_id"])
    tables["feedback"] = feedback.drop(columns=["recipient_info_phone_masked"])
    log.append(("Ẩn danh", f"{shipments['sender_hash'].nunique()} người gửi được băm SHA-256 (12 ký tự); "
                           "đã xóa sender_id và recipient_info_phone_masked"))

    # ------------------------------------------------------------------
    # 2. GỘP 6 BẢNG BẰNG LEFT JOIN
    #    Bảng gốc (bên trái) luôn là vận đơn. Mỗi lần nối thêm một bảng:
    #      (tên bảng, cột khóa ở bảng trái, cột khóa ở bảng phải)
    #    Thứ tự quan trọng: nối "routes" trước để có cột route_group, rồi mới nối
    #    "surcharges" theo route_group; nối "drivers_log" trước để có hub_id, rồi mới nối "hubs".
    # ------------------------------------------------------------------
    n0 = len(shipments)  # số dòng ban đầu: 1.225 (mốc để kiểm tra sau mỗi lần nối)
    master = shipments   # bắt đầu từ bảng vận đơn, các bảng khác nối dần vào
    steps = [
        ("routes", "route_id", "route_id"),                  # tuyến đường: đơn giá, phí nhiên liệu
        ("surcharges", "route_group", "route_group_clean"),   # mức giảm giá tối đa theo nhóm tuyến
        ("feedback", "shipment_id", "shipment_id"),          # đánh giá, dịch vụ (chỉ 835 đơn có)
        ("drivers_log", "shipment_id", "shipment_id"),       # tài xế, ca giao, trung tâm xử lý
        ("hubs", "hub_id", "hub_id"),                        # tên kho, tỉnh, diện tích, tiền thuê
    ]
    log.append(("Gộp bảng", f"Bảng gốc shipments: {n0} dòng"))
    for name, left_key, right_key in steps:   # mỗi vòng nối thêm một bảng vào master
        # how="left": giữ mọi dòng bảng trái. suffixes: nếu hai bảng trùng tên cột
        # (ngoài khóa) thì cột bảng phải được thêm đuôi "_dup" thay vì ghi đè.
        master = master.merge(tables[name], how="left", left_on=left_key, right_on=right_key,
                              suffixes=("", "_dup"))
        # Khi hai khóa khác tên (route_group và route_group_clean) thì cột khóa bên phải
        # thừa ra, xóa đi cho gọn.
        if right_key != left_key:
            master = master.drop(columns=[right_key])
        # Kiểm tra an toàn: số dòng KHÔNG được đổi sau mỗi lần nối.
        assert len(master) == n0, f"Nối {name} làm số dòng thay đổi ({len(master)} khác {n0})"
        log.append(("Gộp bảng", f"LEFT JOIN {name} theo {left_key}: {len(master)} dòng (giữ nguyên)"))

    # ------------------------------------------------------------------
    # 3. CHỈ SỐ TÀI CHÍNH (vector hóa: tính cả cột một lần)
    #    Doanh_thu_gop      = khối lượng x đơn giá theo kg            (trước giảm giá)
    #    Doanh_thu_thuan    = Doanh_thu_gop x (1 - tỷ lệ giảm giá)    (sau giảm giá)
    #    Chi_phi_nhien_lieu = khối lượng x phí nhiên liệu theo kg
    #    Loi_nhuan_gop      = Doanh_thu_thuan - Chi_phi_nhien_lieu
    #    Bien_loi_nhuan     = Loi_nhuan_gop / Doanh_thu_thuan x 100   (đơn vị %)
    # ------------------------------------------------------------------
    master["Doanh_thu_gop"] = master["weight_kg"] * master["base_rate_per_kg"]
    master["Doanh_thu_thuan"] = master["Doanh_thu_gop"] * (1 - master["discount_rate"])
    master["Chi_phi_nhien_lieu"] = master["weight_kg"] * master["fuel_cost_rate"]
    master["Loi_nhuan_gop"] = master["Doanh_thu_thuan"] - master["Chi_phi_nhien_lieu"]
    master["Bien_loi_nhuan"] = (master["Loi_nhuan_gop"] / master["Doanh_thu_thuan"] * 100).round(2)
    log.append(("Chỉ số", "Doanh_thu_gop, Doanh_thu_thuan, Chi_phi_nhien_lieu, Loi_nhuan_gop, Bien_loi_nhuan"))

    # ------------------------------------------------------------------
    # 4. ĐẶC TRƯNG THỜI GIAN bằng thuộc tính .dt (chỉ dùng được với cột kiểu datetime)
    #    .dt.month -> số tháng 1-12 ; .dt.quarter -> quý 1-4 ; .dt.day_of_week -> thứ 0-6
    # ------------------------------------------------------------------
    master["Thang"] = master["ship_date"].dt.month
    master["Quy"] = "Q" + master["ship_date"].dt.quarter.astype(str)   # ví dụ "Q1"
    master["Thu_trong_tuan"] = master["ship_date"].dt.day_of_week.map(THU)
    log.append(("Thời gian", "Thang, Quy, Thu_trong_tuan"))

    # Kiểm tra cuối: chắc chắn thông tin cá nhân không còn trong bảng Master.
    # Điều kiện 1: không còn cột sender_id. Điều kiện 2: không cột nào có chữ "phone" trong tên.
    assert "sender_id" not in master.columns and not any("phone" in c for c in master.columns)

    # save=True: ghi bảng Master ra tệp CSV. Bước 4, 5 gọi với save=False vì chỉ cần tính toán.
    if save:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)  # tạo thư mục nếu chưa có
        # utf-8-sig để Excel mở file CSV vẫn đọc đúng tiếng Việt có dấu
        master.to_csv(MASTER_FILE, index=False, encoding="utf-8-sig")
        log.append(("Lưu file", f"{MASTER_FILE.name}: {master.shape[0]} dòng x {master.shape[1]} cột"))
    return master, log   # master là đầu vào cho bước 4 và bước 5


def main() -> None:
    """Chạy riêng bước 3 trong PyCharm: in nhật ký và 5 dòng đầu các cột mới."""
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 200)
    clean, _ = clean_data(load_data())     # "_" = bỏ qua nhật ký của bước 2, chỉ lấy bảng sạch
    master, log = build_master(clean)      # mặc định save=True: ghi luôn tệp CSV
    for item, result in log:
        print(f"- {item}: {result}")
    print()
    # In thử 5 dòng đầu của các cột quan trọng để kiểm tra bằng mắt.
    print(master[["shipment_id", "sender_hash", "route_name", "Doanh_thu_thuan",
                  "Loi_nhuan_gop", "Bien_loi_nhuan", "Thang", "Quy", "Thu_trong_tuan"]].head())


if __name__ == "__main__":
    main()
