"""BƯỚC 4 - Tổng hợp và phân tích khám phá, 4 bài toán (a)-(d) (nhóm Phanes).

MỤC TIÊU CỦA BƯỚC NÀY
    Dùng bảng Master để trả lời 4 câu hỏi quản trị của đề:
      (a) Doanh thu thuần và lợi nhuận gộp theo từng tỉnh và từng quý.
      (b) Top 5 tuyến lợi nhuận cao nhất; Top 5 tuyến hoàn hàng nhiều nhất.
      (c) Giảm cước ảnh hưởng thế nào đến khối lượng và điểm hài lòng.
      (d) Doanh thu thuần trên mỗi m2 của 5 trung tâm (xếp hạng).
    Thêm câu (e) do nhóm tự bổ sung: bao nhiêu đơn giảm giá vượt mức cho phép.

NGUYÊN TẮC QUAN TRỌNG
    - Doanh thu và lợi nhuận chỉ tính trên đơn HỢP LỆ (loại đơn "Hoàn hàng"), vì đơn hoàn
      không thu được cước.
    - Tỷ lệ hoàn hàng thì phải tính trên TẤT CẢ đơn (kể cả đơn hoàn), nếu không sẽ luôn bằng 0.

PHẦN CỐT LÕI (đọc kỹ phần này trước khi vấn đáp)
    - Hàm analyze()        : trọng tâm của bước 4, trả về dictionary kết quả gồm 5 nhóm:
                             (a) pivot_table   : tỉnh x quý
                             (b) groupby + nlargest, crosstab : top 5 lợi nhuận, top 5 hoàn hàng
                             (c) pd.cut + groupby + .corr()   : giảm cước với khối lượng, điểm, lợi nhuận
                             (d) groupby + chia diện tích     : doanh thu mỗi m2 của từng trung tâm
                             (e) lọc discount_rate > max_discount_allowed : đơn giảm vượt mức
    - Biến valid           : bảng đơn hợp lệ (loại "Hoàn hàng"). Doanh thu, lợi nhuận luôn tính
                             trên valid; riêng tỷ lệ hoàn hàng và điểm đánh giá tính trên master.
    - Hằng CANCELLED       : tên trạng thái đơn hoàn, dùng chung với bước 5.

CÂU HỎI THƯỜNG GẶP KHI VẤN ĐÁP
    H: groupby, pivot_table, crosstab khác nhau thế nào?
    Đ: groupby: gom nhóm rồi tính (tổng, đếm, trung bình...). pivot_table: giống groupby nhưng
       trình bày thành bảng có hàng và cột (ở đây tỉnh x quý). crosstab: bảng chéo đếm số lần
       xuất hiện, dùng normalize để ra tỷ lệ phần trăm.
    H: pd.cut để làm gì?
    Đ: Chia một cột số liên tục (tỷ lệ giảm giá) thành các nhóm có tên (0%, 1-3%...) để so sánh nhóm.
    H: Hệ số tương quan Pearson (r) nói lên điều gì?
    Đ: r từ -1 đến 1. Gần 1: hai biến cùng tăng; gần -1: một tăng một giảm; gần 0: hầu như không
       liên quan. Chỉ đo quan hệ tuyến tính, không chứng minh nhân quả.
    H: Vì sao tỉnh lấy theo trung tâm phân phối mà không theo tỉnh người nhận?
    Đ: Doanh thu ghi nhận tại trung tâm xử lý đơn, và cùng cách tính với câu (d) (m2 của kho).
       Đề không chỉ rõ nên nhóm chọn và ghi chú lại.
"""
import sys                                   # chỉnh bảng mã in ra màn hình

import pandas as pd                          # thư viện xử lý bảng

from step1_ingestion import load_data        # bước 1: đọc dữ liệu
from step2_cleaning import clean_data        # bước 2: làm sạch
from step3_merging_features import build_master   # bước 3: gộp bảng, tạo chỉ số

CANCELLED = "Hoàn hàng"  # trạng thái của đơn bị hoàn


def analyze(master: pd.DataFrame) -> dict:
    """Trả về dictionary các bảng kết quả.

    'Tỉnh/thành phố' ở đây là tỉnh của TRUNG TÂM PHÂN PHỐI (hubs.province) xử lý đơn,
    vì doanh thu được ghi nhận tại kho và cùng cách tính với câu (d).
    """
    # Lọc đơn hợp lệ: giữ các dòng có status khác "Hoàn hàng".
    valid = master[master["status"] != CANCELLED]   # lọc theo điều kiện: chỉ giữ dòng thỏa mãn
    out = {"n_all": len(master), "n_valid": len(valid)}   # dictionary kết quả; đã ghi sẵn số đơn

    # ------------------------------------------------------------------
    # (a) DOANH THU THUẦN VÀ LỢI NHUẬN GỘP THEO TỈNH x QUÝ
    #     pivot_table: index = hàng (tỉnh), columns = cột (quý), values = cột cần tính,
    #     aggfunc="sum" = cộng dồn, margins=True = thêm hàng/cột "Tổng cộng".
    #     fill_value=0: ô không có dữ liệu thì ghi 0.
    # ------------------------------------------------------------------
    def pivot(col):   # hàm nhỏ dùng 2 lần (doanh thu, lợi nhuận) để khỏi viết lặp lại
        return pd.pivot_table(valid, values=col, index="province", columns="Quy", aggfunc="sum",
                              fill_value=0, margins=True, margins_name="Tổng cộng")
    out["a_doanh_thu"] = pivot("Doanh_thu_thuan")
    out["a_loi_nhuan"] = pivot("Loi_nhuan_gop")

    # ------------------------------------------------------------------
    # (b) TOP 5 TUYẾN LỢI NHUẬN và TOP 5 TUYẾN HOÀN HÀNG
    #     Top lợi nhuận: gom theo tuyến (trên đơn hợp lệ), đếm đơn, cộng doanh thu, lợi nhuận;
    #                    nlargest(5, cột) lấy 5 dòng có giá trị lớn nhất.
    #     Hoàn hàng    : crosstab đếm số đơn theo (tuyến x trạng thái); normalize="index" chia
    #                    mỗi hàng cho tổng hàng, nên ra TỶ LỆ trạng thái trong từng tuyến.
    #                    Nhân 100 để ra phần trăm. Dùng toàn bộ master (kể cả đơn hoàn).
    # ------------------------------------------------------------------
    out["b_top_loi_nhuan"] = (
        valid.groupby(["route_id", "route_name"], as_index=False)   # gom theo tuyến
        # agg: mỗi tham số là "tên cột mới = (cột nguồn, phép tính)"; count = đếm số dòng
        .agg(So_don=("shipment_id", "count"), Doanh_thu_thuan=("Doanh_thu_thuan", "sum"),
             Loi_nhuan_gop=("Loi_nhuan_gop", "sum"))
        .nlargest(5, "Loi_nhuan_gop").reset_index(drop=True)        # lấy 5 tuyến lãi cao nhất
    )
    # Bảng tỷ lệ % mỗi trạng thái (Đã giao / Đang giao / Hoàn hàng) trong từng tuyến.
    ct = pd.crosstab(master["route_name"], master["status"], normalize="index") * 100
    out["b_trang_thai_tuyen"] = ct.round(2)
    # Lấy riêng cột "Hoàn hàng", sắp 5 giá trị lớn nhất, đặt tên cột rồi đưa về dạng bảng.
    out["b_top_hoan_hang"] = ct[CANCELLED].nlargest(5).round(2).rename("Ty_le_hoan_hang_%").reset_index()

    # ------------------------------------------------------------------
    # (c) GIẢM CƯỚC với KHỐI LƯỢNG và ĐIỂM HÀI LÒNG
    #     pd.cut chia discount_rate thành 5 nhóm theo các mốc bins (nhóm đầu bắt đầu từ -0,001
    #     để gom đúng giá trị 0 vào nhóm "0%"). labels là tên nhóm.
    #     Với mỗi nhóm tính: số đơn, khối lượng TB, điểm hài lòng TB (mean bỏ qua ô trống),
    #     số lượt đánh giá thực có, lợi nhuận TB.
    #     Dùng toàn bộ đơn (biến d) vì người nhận đơn hoàn hàng vẫn có thể để lại đánh giá.
    # ------------------------------------------------------------------
    d = master.copy()   # bản sao để thêm cột nhóm chiết khấu mà không đụng vào bảng Master
    d["Nhom_chiet_khau"] = pd.cut(d["discount_rate"], bins=[-0.001, 0, 0.03, 0.05, 0.08, 1.0],
                                  labels=["0%", "1-3%", "4-5%", "6-8%", "Trên 8%"])
    out["c_nhom_chiet_khau"] = (
        d.groupby("Nhom_chiet_khau", observed=True)   # observed=True: chỉ lấy nhóm có dữ liệu
        .agg(So_don=("shipment_id", "count"), Khoi_luong_TB_kg=("weight_kg", "mean"),
             Diem_hai_long_TB=("rating_detail_rating", "mean"),
             So_danh_gia=("rating_detail_rating", "count"),
             Loi_nhuan_TB=("Loi_nhuan_gop", "mean"))
        .round(2).reset_index()
    )
    # Hệ số tương quan Pearson: Series.corr(Series khác). Bỏ qua cặp có ô trống.
    out["c_corr_khoi_luong"] = d["discount_rate"].corr(d["weight_kg"])           # giảm cước vs khối lượng
    out["c_corr_diem"] = d["discount_rate"].corr(d["rating_detail_rating"])      # giảm cước vs điểm hài lòng
    out["c_corr_loi_nhuan"] = valid["discount_rate"].corr(valid["Loi_nhuan_gop"])  # giảm cước vs lợi nhuận (đơn hợp lệ)

    # ------------------------------------------------------------------
    # (d) DOANH THU THUẦN TRÊN MỖI m2 CỦA 5 TRUNG TÂM
    #     Gom theo trung tâm (trên đơn hợp lệ), cộng doanh thu thuần; chia cho diện tích;
    #     sắp xếp giảm dần và chèn cột Xep_hang = 1, 2, 3...
    # ------------------------------------------------------------------
    hub = (
        # Đưa cả diện tích và tiền thuê vào khóa gom nhóm để chúng đi theo vào bảng kết quả
        # (mỗi trung tâm chỉ có một giá trị diện tích nên không làm tăng số nhóm).
        valid.groupby(["hub_id", "hub_name", "province", "area_m2", "monthly_rent_vnd"], as_index=False)
        .agg(So_don=("shipment_id", "count"), Doanh_thu_thuan=("Doanh_thu_thuan", "sum"),
             Loi_nhuan_gop=("Loi_nhuan_gop", "sum"))
    )
    hub["Doanh_thu_tren_m2"] = hub["Doanh_thu_thuan"] / hub["area_m2"]   # chia cả cột một lần
    # Sắp xếp giảm dần (kho hiệu quả nhất lên đầu); reset_index đánh lại số thứ tự 0,1,2...
    hub = hub.sort_values("Doanh_thu_tren_m2", ascending=False).reset_index(drop=True)
    hub.insert(0, "Xep_hang", hub.index + 1)  # insert(vị trí, tên cột, giá trị): thêm cột ở đầu
    out["d_hieu_suat_m2"] = hub

    # ------------------------------------------------------------------
    # (e) BỔ SUNG: ĐƠN GIẢM GIÁ VƯỢT MỨC CHO PHÉP
    #     Bảng Surcharges quy định mức giảm tối đa theo nhóm tuyến (max_discount_allowed).
    #     Lọc đơn có discount_rate lớn hơn mức đó, đếm theo nhóm tuyến và ước tính số tiền
    #     giảm vượt = doanh thu gộp x (giảm thực tế - giảm cho phép).
    # ------------------------------------------------------------------
    # So sánh từng dòng: giữ các đơn có mức giảm thực tế lớn hơn mức tối đa của nhóm tuyến.
    over = valid[valid["discount_rate"] > valid["max_discount_allowed"]]
    out["e_vuot_tran"] = (
        over.groupby("route_group")   # gom theo nhóm tuyến
        .agg(So_don=("shipment_id", "count"),
             # lambda = hàm ẩn danh nhận s là cột Doanh_thu_gop của MỘT nhóm. s.index là số
             # thứ tự các dòng trong nhóm đó, dùng để lấy đúng mức giảm thực tế và mức cho phép
             # của chính các dòng ấy từ bảng over. Công thức mỗi đơn:
             #   doanh thu gộp x (giảm thực tế - giảm cho phép) = số tiền giảm vượt mức,
             # rồi .sum() cộng lại cho cả nhóm.
             Giam_vuot_tran=("Doanh_thu_gop", lambda s: (s * (over.loc[s.index, "discount_rate"]
                                                           - over.loc[s.index, "max_discount_allowed"])).sum()))
        .round(0).reset_index()   # làm tròn đến đồng, đưa tên nhóm về thành cột thường
    )
    out["e_ty_le_vuot"] = len(over) / len(valid) * 100  # % đơn hợp lệ giảm vượt mức
    return out


def main() -> None:
    """Chạy riêng bước 4 trong PyCharm: in các bảng kết quả."""
    sys.stdout.reconfigure(encoding="utf-8")
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 220)
    pd.set_option("display.float_format", "{:,.2f}".format)  # số có dấu phẩy ngăn nghìn, 2 số lẻ
    clean, _ = clean_data(load_data())           # bước 1 và 2
    master, _ = build_master(clean, save=False)  # bước 3; save=False: chỉ tính, không ghi file
    res = analyze(master)                        # bước 4: tính toàn bộ kết quả
    print(f"Tổng đơn: {res['n_all']} | Đơn hợp lệ: {res['n_valid']}")
    for key, val in res.items():
        if isinstance(val, pd.DataFrame):        # giá trị là bảng thì in cả bảng
            print(f"\n=== {key} ===\n{val}")
        elif key.startswith("c_corr"):           # giá trị là hệ số tương quan thì in 4 số lẻ
            print(f"{key}: {val:.4f}")


if __name__ == "__main__":
    main()
