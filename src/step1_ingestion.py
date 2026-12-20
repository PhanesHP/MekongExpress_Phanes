"""BƯỚC 1 - Thu thập và tích hợp dữ liệu từ 4 nguồn (nhóm Phanes).

MỤC TIÊU CỦA BƯỚC NÀY
    Dữ liệu của MekongExpress nằm ở 4 nơi, 4 định dạng khác nhau. Bước 1 đọc cả 4 vào
    pandas DataFrame (bảng) để các bước sau xử lý chung một cách.

    - CSV     : shipments_2026.csv          -> bảng vận đơn
    - Excel   : routes_pricing.xlsx (2 sheet)-> bảng tuyến đường + bảng chính sách giảm giá
    - JSON    : delivery_feedback.json      -> bảng đánh giá của người nhận (lồng nhau)
    - SQLite  : mekongexpress_ops.db        -> bảng kho (hubs) + nhật ký tài xế (drivers_log)
    Tổng cộng 6 bảng từ 4 tệp.

PHẦN CỐT LÕI (đọc kỹ phần này trước khi vấn đáp)
    - Hàm load_data()  : trọng tâm của bước 1. Gồm 4 lệnh đọc tương ứng 4 nguồn:
                         pd.read_csv, pd.read_excel, json.load + pd.json_normalize,
                         create_engine + pd.read_sql. Kết quả là 6 bảng trả về trong 1 dictionary.
    - BASE_DIR         : đường dẫn gốc dự án tính từ vị trí file, giúp code chạy được ở mọi máy.
    - Các hàm còn lại  : ingestion_log, summarize, main chỉ THỐNG KÊ và IN dữ liệu ra màn hình
                         để kiểm tra; chúng không thay đổi dữ liệu.
    - Cách các bước nối nhau: step2, step3, step4, step5 đều gọi lại load_data() của file này.

CÂU HỎI THƯỜNG GẶP KHI VẤN ĐÁP
    H: Vì sao JSON phải dùng json_normalize?
    Đ: JSON gốc lồng 2 cấp (recipient_info.city, rating_detail.rating). DataFrame chỉ chứa
       bảng phẳng, nên json_normalize "trải phẳng" thành cột recipient_info_city,
       rating_detail_rating... (sep="_" là dấu nối tên cấp cha và cấp con).
    H: SQLAlchemy dùng để làm gì?
    Đ: Là cầu nối giữa Python và cơ sở dữ liệu. create_engine tạo kết nối, pd.read_sql chạy
       câu lệnh SQL (SELECT) và trả về DataFrame.
    H: Vì sao dùng pathlib.Path?
    Đ: Ghép đường dẫn bằng dấu "/" và tính từ vị trí file, nên chạy ở máy nào cũng đúng,
       không phụ thuộc thư mục đang đứng.
"""
import json                          # đọc tệp JSON thành cấu trúc list/dict của Python
import sys                           # dùng để chỉnh bảng mã in ra màn hình (sys.stdout)
from pathlib import Path             # xử lý đường dẫn tệp theo kiểu hướng đối tượng

import pandas as pd                  # thư viện chính: tạo và xử lý bảng (DataFrame)
from sqlalchemy import create_engine  # tạo kết nối tới cơ sở dữ liệu SQLite

# __file__ là đường dẫn của chính file này (src/step1_ingestion.py).
# .resolve() đổi thành đường dẫn đầy đủ; .parent là thư mục cha.
# parent.parent = đi lên 2 cấp: từ src/step1_ingestion.py về thư mục gốc dự án.
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"  # nơi để 4 tệp dữ liệu gốc (không sửa trực tiếp)


def load_data() -> dict:
    """Đọc 4 tệp, trả về 6 bảng trong một dictionary (từ điển: tên -> bảng)."""

    # ---- Nguồn 1: CSV ----
    # read_csv đọc tệp văn bản phân cách bằng dấu phẩy thành DataFrame.
    # Chưa chỉnh gì: ngày vẫn là chuỗi, ô trống thành NaN (not a number = thiếu).
    shipments = pd.read_csv(RAW_DIR / "shipments_2026.csv")

    # ---- Nguồn 2: Excel có 2 sheet ----
    # ExcelFile mở tệp một lần, rồi đọc từng sheet theo tên (tránh mở tệp hai lần).
    # Dùng "with" để tệp tự đóng khi đọc xong.
    with pd.ExcelFile(RAW_DIR / "routes_pricing.xlsx") as xls:
        routes = pd.read_excel(xls, sheet_name="Routes")          # 8 tuyến đường
        surcharges = pd.read_excel(xls, sheet_name="Surcharges")  # 4 nhóm tuyến + mức giảm tối đa

    # ---- Nguồn 3: JSON lồng nhau ----
    # json.load đọc tệp thành list các dict (từ điển lồng nhau).
    # encoding="utf-8" để đọc đúng tiếng Việt có dấu.
    with open(RAW_DIR / "delivery_feedback.json", encoding="utf-8") as f:
        # json_normalize làm phẳng; sep="_" nối tên cấp cha và cấp con thành tên cột.
        feedback = pd.json_normalize(json.load(f), sep="_")

    # ---- Nguồn 4: SQLite qua SQLAlchemy ----
    # Chuỗi kết nối "sqlite:///đường_dẫn" cho biết dùng SQLite và tệp nào.
    engine = create_engine(f"sqlite:///{RAW_DIR / 'mekongexpress_ops.db'}")
    hubs = pd.read_sql("SELECT * FROM hubs", engine)               # 5 trung tâm phân phối
    drivers = pd.read_sql("SELECT * FROM drivers_log", engine)     # nhật ký tài xế từng vận đơn
    engine.dispose()  # đóng kết nối để không giữ khóa tệp .db

    # Trả về một dictionary (khóa = tên bảng, giá trị = DataFrame) để các bước sau
    # lấy bảng cần dùng theo tên, ví dụ data["shipments"].
    return {
        "shipments": shipments,
        "routes": routes,
        "surcharges": surcharges,
        "feedback": feedback,
        "hubs": hubs,
        "drivers_log": drivers,
    }


def ingestion_log(data: dict) -> list:
    """Nhật ký đọc dữ liệu (dùng để trình bày kết quả đọc): mỗi dòng là (nguồn, kết quả).

    Hàm phụ trợ, không tham gia tính toán; có thể bỏ qua khi đọc luồng xử lý chính.

    Mỗi bộ ba trong 'sources' gồm: tên bảng trong dictionary, mô tả nguồn, hàm đã dùng.
    """
    sources = [
        ("shipments", "CSV  shipments_2026.csv", "pd.read_csv"),
        ("routes", "Excel routes_pricing.xlsx (sheet Routes)", "pd.read_excel"),
        ("surcharges", "Excel routes_pricing.xlsx (sheet Surcharges)", "pd.read_excel"),
        ("feedback", "JSON delivery_feedback.json", "json.load + pd.json_normalize"),
        ("hubs", "SQLite mekongexpress_ops.db (bảng hubs)", "SQLAlchemy + pd.read_sql"),
        ("drivers_log", "SQLite mekongexpress_ops.db (bảng drivers_log)", "SQLAlchemy + pd.read_sql"),
    ]
    # df.shape là (số dòng, số cột) nên shape[0] = số dòng, shape[1] = số cột.
    return [(label, f"{func} -> {data[key].shape[0]} dòng x {data[key].shape[1]} cột")
            for key, label, func in sources]


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    """Thống kê từng cột: kiểu dữ liệu, số ô thiếu, số giá trị khác nhau.

    Đây là phần "thống kê tổng quan ban đầu" đề yêu cầu: nhìn vào là biết cột nào
    thiếu nhiều, cột nào có ít giá trị (có thể là nhóm/phân loại).
    """
    return pd.DataFrame({
        "Kiểu dữ liệu": df.dtypes.astype(str),
        "Số ô thiếu": df.isnull().sum(),                          # đếm ô NaN theo cột
        "Tỷ lệ thiếu (%)": (df.isnull().mean() * 100).round(2),   # mean của True/False = tỷ lệ
        "Số giá trị khác nhau": df.nunique(),                     # nunique = number of unique
    })


def main() -> None:
    """Chạy riêng bước 1 trong PyCharm: in thống kê từng bảng ra màn hình."""
    sys.stdout.reconfigure(encoding="utf-8")  # để in được tiếng Việt trên Windows
    pd.set_option("display.max_columns", None)  # in đủ cột, không rút gọn bằng "..."
    pd.set_option("display.width", 200)

    # Duyệt từng bảng trong dictionary; name là tên bảng, df là DataFrame tương ứng.
    for name, df in load_data().items():
        print("=" * 70)
        print(f"BẢNG {name.upper()}: {df.shape[0]} dòng x {df.shape[1]} cột")
        print(f"Số dòng trùng lặp hoàn toàn: {df.duplicated().sum()}")
        print("=" * 70)
        df.info()                      # kiểu dữ liệu và số ô có giá trị của từng cột
        print("\n--- describe() ---")
        print(df.describe())           # thống kê số: trung bình, độ lệch, min, max, tứ phân vị
        print("\n--- Tổng quan từng cột ---")
        print(summarize(df), "\n")


# Đoạn này chỉ chạy khi mở trực tiếp file (Run step1_ingestion.py),
# KHÔNG chạy khi file khác (ví dụ step2) import hàm load_data.
if __name__ == "__main__":
    main()
