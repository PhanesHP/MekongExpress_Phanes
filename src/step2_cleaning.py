"""BƯỚC 2 - Tiền xử lý và làm sạch dữ liệu (nhóm Phanes).

MỤC TIÊU CỦA BƯỚC NÀY
    Dữ liệu thật thường "bẩn". Bước 2 xử lý lần lượt 6 vấn đề:
      1. Dòng trùng lặp
      2. Chữ viết hoa/thường lẫn lộn, thừa khoảng trắng
      3. Ngày có nhiều định dạng
      4. Ô bị thiếu (NaN)
      5. Giá trị ngoại lai (khối lượng 450 kg, 380 kg)
      6. Cước phí bị thiếu

PHẦN CỐT LÕI (đọc kỹ phần này trước khi vấn đáp)
    - Hàm clean_data()      : trọng tâm của bước 2, chạy 6 khối xử lý theo đúng thứ tự trên.
                              Thứ tự có lý do: bỏ trùng -> chuẩn hóa chữ -> đổi ngày -> điền thiếu
                              -> xử lý ngoại lai -> tính lại cước. Điền thiếu phải làm TRƯỚC ngoại lai
                              để các tứ phân vị Q1, Q3 được tính trên dữ liệu đầy đủ.
    - Hàm parse_mixed_date(): cốt lõi của khối "ngày". Đọc từng định dạng một thay vì để pandas tự đoán.
    - Khối ngoại lai (IQR)  : q1, q3, iqr, low, high, rồi clip(). Đây là đoạn thầy hay hỏi nhất.
    - Khối điền thiếu       : fillna kết hợp groupby().transform("median") cho weight_kg,
                              fillna(0.0) cho discount_rate.
    - Biến log (nhật ký)    : chỉ ghi lại việc đã làm để in ra, không ảnh hưởng đến dữ liệu.
    - Nguyên tắc chung      : hàm không sửa dữ liệu gốc của bước 1 (làm việc trên bản .copy()).

CÂU HỎI THƯỜNG GẶP KHI VẤN ĐÁP
    H: Vì sao điền thiếu weight_kg bằng trung vị (median) theo từng tuyến mà không dùng trung bình?
    Đ: Trung vị không bị kéo lệch bởi giá trị cực đoan (450 kg), còn trung bình thì bị. Chia theo tuyến
       vì khối lượng điển hình mỗi tuyến khác nhau.
    H: Vì sao discount_rate thiếu thì điền 0?
    Đ: Không có thông tin giảm giá nghĩa là coi như không giảm (đề yêu cầu điền 0.0).
    H: IQR là gì, vì sao dùng?
    Đ: IQR = Q3 - Q1 (khoảng giữa của 50% dữ liệu ở giữa). Giá trị lớn hơn Q3 + 1,5*IQR bị coi là
       ngoại lai. IQR bền vững, không phụ thuộc phân phối chuẩn.
    H: Vì sao "chặn ngưỡng" (capping) mà không xóa đơn ngoại lai?
    Đ: Xóa sẽ mất cả vận đơn (mất doanh thu, mất dòng khi gộp bảng). Chặn giữ lại đơn nhưng
       hạ giá trị về ngưỡng cao nhất hợp lý.
    H: Vì sao không dùng format='mixed', dayfirst=True như gợi ý của đề?
    Đ: Cách đó đọc nhầm ngày thành tháng ở chuỗi yyyy-mm-dd (2026-01-08 thành 1/8). Đã kiểm tra:
       làm vậy sai 161 trong 1.225 đơn (toàn bộ là chuỗi yyyy-mm-dd có ngày từ 1 đến 12, số đo
       bằng pandas 3.1.2 như ghi trong requirements.txt). Nên đọc riêng từng định dạng.
"""
import sys                              # chỉnh bảng mã in ra màn hình (tiếng Việt có dấu)

import pandas as pd                     # thư viện xử lý bảng

from step1_ingestion import load_data   # hàm đọc 6 bảng từ bước 1


def parse_mixed_date(col: pd.Series) -> pd.Series:
    """Đọc ngày theo TỪNG định dạng.

    Đề gợi ý format='mixed', dayfirst=True. Cách đó đảo nhầm ngày và tháng
    của chuỗi yyyy-mm-dd (2026-01-08 bị hiểu thành ngày 1 tháng 8),
    nên ở đây khai báo rõ 3 định dạng có trong dữ liệu.
    """
    text = col.str.strip()  # bỏ khoảng trắng thừa hai đầu để khớp định dạng
    # Thử định dạng yyyy-mm-dd trước. errors="coerce": chuỗi không khớp -> NaT (ngày trống),
    # chứ không báo lỗi.
    result = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    # Những ô vẫn còn NaT thì thử tiếp từng định dạng còn lại. fillna chỉ lấp ô còn trống,
    # nên ô đã đọc đúng ở bước trước không bị ghi đè.
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        result = result.fillna(pd.to_datetime(text, format=fmt, errors="coerce"))
    return result


def clean_data(raw: dict) -> tuple[dict, list]:
    """Trả về (6 bảng đã sạch + bảng ngoại lai, nhật ký xử lý). Không sửa dữ liệu gốc."""
    # .copy() tạo bản sao: sửa bản sao, dữ liệu gốc từ bước 1 vẫn nguyên (để so sánh trước/sau).
    data = {name: df.copy() for name, df in raw.items()}
    log = []  # nhật ký xử lý; mỗi dòng là (hạng mục, kết quả) để in ra màn hình

    # Lấy sẵn 4 bảng cần sửa ra biến riêng để các lệnh bên dưới ngắn gọn hơn.
    shipments = data["shipments"]    # vận đơn (bảng chính)
    feedback = data["feedback"]      # đánh giá của người nhận
    routes = data["routes"]          # tuyến đường, đơn giá
    surcharges = data["surcharges"]  # mức giảm giá tối đa theo nhóm tuyến

    # ------------------------------------------------------------------
    # 1. XÓA DÒNG TRÙNG LẶP
    #    drop_duplicates() giữ dòng đầu, xóa các dòng giống hệt phía sau.
    #    reset_index đánh lại số thứ tự 0,1,2... sau khi xóa.
    # ------------------------------------------------------------------
    n_ship, n_fb = len(shipments), len(feedback)
    shipments = shipments.drop_duplicates().reset_index(drop=True)
    feedback = feedback.drop_duplicates().reset_index(drop=True)
    log.append(("Trùng lặp - shipments", f"Xóa {n_ship - len(shipments)} dòng, còn {len(shipments)}"))
    log.append(("Trùng lặp - feedback", f"Xóa {n_fb - len(feedback)} dòng, còn {len(feedback)}"))

    # ------------------------------------------------------------------
    # 2. CHUẨN HÓA CHỮ
    #    Mục đích: các bảng phải "khớp khóa" khi gộp ở bước 3. Ví dụ 'nội vùng ' và
    #    'Nội Vùng' là cùng một nhóm nhưng máy coi là khác nhau.
    #    .str.strip()     : bỏ khoảng trắng đầu và cuối
    #    .str.capitalize(): chữ cái đầu viết hoa, còn lại viết thường ("ĐÃ GIAO" -> "Đã giao")
    #    .str.title()     : mỗi từ viết hoa chữ đầu (" cần thơ " -> "Cần Thơ"), hợp với tên tỉnh
    # ------------------------------------------------------------------
    shipments["status"] = shipments["status"].str.strip().str.capitalize()
    routes["route_group"] = routes["route_group"].str.strip().str.capitalize()
    surcharges["route_group_clean"] = surcharges["route_group_clean"].str.strip().str.capitalize()
    feedback["recipient_info_city"] = feedback["recipient_info_city"].str.strip().str.title()
    log.append(("Trạng thái", ", ".join(sorted(shipments["status"].unique()))))
    log.append(("Nhóm tuyến", ", ".join(sorted(routes["route_group"].unique()))))
    log.append(("Tỉnh/thành", ", ".join(sorted(feedback["recipient_info_city"].unique()))))
    # assert = "khẳng định": nếu sai, chương trình dừng và báo lỗi ngay.
    # Ở đây kiểm tra mọi nhóm tuyến trong Routes đều có mặt trong Surcharges (khớp khóa 100%).
    assert routes["route_group"].isin(surcharges["route_group_clean"]).all(), "Nhóm tuyến chưa khớp"

    # ------------------------------------------------------------------
    # 3. ĐỔI NGÀY VỀ KIỂU datetime
    #    Cột ship_date ban đầu là chuỗi với 3 kiểu viết. Đổi sang datetime64 để dùng
    #    được .dt.month, .dt.quarter... ở bước 3.
    # ------------------------------------------------------------------
    shipments["ship_date"] = parse_mixed_date(shipments["ship_date"])
    assert shipments["ship_date"].notna().all(), "Còn ngày chưa đọc được"
    log.append(("Ngày gửi", f"Từ {shipments['ship_date'].min():%d/%m/%Y} "
                            f"đến {shipments['ship_date'].max():%d/%m/%Y}"))

    # ------------------------------------------------------------------
    # 4. ĐIỀN GIÁ TRỊ THIẾU
    #    weight_kg : điền bằng trung vị của TỪNG TUYẾN.
    #      groupby("route_id")[...].transform("median") trả về một cột cùng độ dài, mỗi dòng
    #      là trung vị của tuyến mà dòng đó thuộc về; fillna dùng cột này để lấp ô trống.
    #    discount_rate: điền 0.0 (không giảm giá).
    # ------------------------------------------------------------------
    n_weight = shipments["weight_kg"].isna().sum()
    median_by_route = shipments.groupby("route_id")["weight_kg"].transform("median")
    shipments["weight_kg"] = shipments["weight_kg"].fillna(median_by_route)
    log.append(("Thiếu weight_kg", f"Điền {n_weight} ô bằng trung vị của từng tuyến"))

    n_discount = shipments["discount_rate"].isna().sum()
    shipments["discount_rate"] = shipments["discount_rate"].fillna(0.0)
    log.append(("Thiếu discount_rate", f"Điền {n_discount} ô bằng 0.0"))

    # ------------------------------------------------------------------
    # 5. NGOẠI LAI weight_kg BẰNG IQR + CHẶN NGƯỠNG (capping)
    #    Q1 = tứ phân vị thứ nhất (25% dữ liệu nhỏ hơn), Q3 = tứ phân vị thứ ba (75%).
    #    IQR = Q3 - Q1. Giá trị ngoài [Q1 - 1,5*IQR ; Q3 + 1,5*IQR] là ngoại lai.
    #    Phải xử lý SAU khi điền thiếu để trung vị/tứ phân vị tính trên dữ liệu đầy đủ.
    # ------------------------------------------------------------------
    q1 = shipments["weight_kg"].quantile(0.25)
    q3 = shipments["weight_kg"].quantile(0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    # Lưu lại các đơn ngoại lai (TRƯỚC khi chặn) để hiển thị và báo cáo
    outliers = shipments.loc[
        (shipments["weight_kg"] < low) | (shipments["weight_kg"] > high),
        ["shipment_id", "route_id", "weight_kg"],
    ].sort_values("weight_kg", ascending=False)
    # clip kéo giá trị vượt ngưỡng về đúng ngưỡng. Cận dưới lấy max(low, 0)
    # vì khối lượng không thể âm.
    shipments["weight_kg"] = shipments["weight_kg"].clip(lower=max(low, 0), upper=high)
    log.append(("Ngoại lai weight_kg",
                f"Q1={q1:.2f}, Q3={q3:.2f}, ngưỡng trên={high:.2f} kg; chặn {len(outliers)} đơn"))

    # ------------------------------------------------------------------
    # 6. shipping_fee THIẾU (đề không yêu cầu, nhóm tự quyết định)
    #    Tính lại theo công thức cước: khối lượng x đơn giá x (1 - giảm giá),
    #    làm tròn đến 100 đồng giống dữ liệu gốc (round(-2) làm tròn tới hàng trăm).
    #    .map(...) tra đơn giá theo route_id từ bảng Routes.
    #    Lưu ý: bước 3 không dùng cột này để tính doanh thu, chỉ để cột không còn trống.
    # ------------------------------------------------------------------
    missing_fee = shipments["shipping_fee"].isna()
    rate = shipments["route_id"].map(routes.set_index("route_id")["base_rate_per_kg"])
    estimate = (shipments["weight_kg"] * rate * (1 - shipments["discount_rate"])).round(-2)
    shipments.loc[missing_fee, "shipping_fee"] = estimate[missing_fee]
    log.append(("Thiếu shipping_fee", f"Tính lại {missing_fee.sum()} ô theo công thức cước"))

    # Điểm đánh giá thiếu được GIỮ NGUYÊN: tự điền một số sao sẽ làm sai mức hài lòng thật.
    log.append(("Thiếu rating", f"Giữ nguyên {feedback['rating_detail_rating'].isna().sum()} ô"))

    # Cập nhật lại các bảng đã sửa vào dictionary rồi trả về, kèm bảng ngoại lai.
    data.update(shipments=shipments, feedback=feedback, routes=routes,
                surcharges=surcharges, outliers=outliers)
    # Trả về 2 thứ: dictionary bảng đã sạch (cho bước 3 dùng) và nhật ký (để in ra).
    return data, log


def main() -> None:
    """Chạy riêng bước 2 trong PyCharm: in nhật ký làm sạch."""
    sys.stdout.reconfigure(encoding="utf-8")
    data, log = clean_data(load_data())   # đọc dữ liệu (bước 1) rồi làm sạch (bước 2)
    print("NHẬT KÝ LÀM SẠCH")
    for item, result in log:              # in từng dòng nhật ký theo dạng "- hạng mục: kết quả"
        print(f"- {item}: {result}")
    print("\nCác đơn ngoại lai (giá trị trước khi chặn):")
    print(data["outliers"].to_string(index=False))   # index=False: không in số thứ tự dòng
    print()
    data["shipments"].info()              # kiểm tra lại kiểu dữ liệu và ô thiếu sau khi làm sạch


if __name__ == "__main__":
    main()
