"""BƯỚC 5 - Trực quan hóa, nhận xét và giải pháp (nhóm Phanes).

MỤC TIÊU CỦA BƯỚC NÀY
    Vẽ 6 biểu đồ đúng loại đề yêu cầu, lưu ảnh PNG 300 DPI vào outputs/charts, rồi sinh phần
    nhận xét, giới hạn dữ liệu và 3 giải pháp. Các con số trong nhận xét được TÍNH TỪ DỮ LIỆU
    (không gõ tay), nên đổi dữ liệu thì nhận xét tự cập nhật.

6 BIỂU ĐỒ VÀ LÝ DO CHỌN LOẠI
    1. Line plot (2 trục tung) : xu hướng theo thời gian; 2 trục vì doanh thu và lợi nhuận khác
                                 thang đo nhau.
    2. Grouped bar             : so sánh doanh thu của nhiều nhóm tuyến trong từng tỉnh.
    3. Boxplot                 : xem phân phối (trung vị, tứ phân vị, ngoại lai) giữa các dịch vụ.
    4. Histplot + KDE          : phân phối điểm đánh giá 1-5 sao; KDE là đường cong mật độ làm mượt.
    5. Scatter/Regplot         : quan hệ giữa hai biến số + đường hồi quy tuyến tính.
    6. Heatmap                 : ma trận tương quan Pearson của nhiều biến một lúc.

PHẦN CỐT LÕI (đọc kỹ phần này trước khi vấn đáp)
    - Hàm make_charts()    : trọng tâm của bước 5, vẽ lần lượt 6 biểu đồ, mỗi biểu đồ theo khuôn:
                             tính dữ liệu -> tạo hình (plt.subplots) -> vẽ (sns/plt) -> đặt tiêu đề,
                             nhãn trục -> lưu bằng _save().
    - Hàm _save()          : lưu PNG với dpi=300 theo yêu cầu đề, rồi đóng hình.
    - Hàm build_insights() : sinh nhận xét, giới hạn, giải pháp. Mọi con số được TÍNH từ dữ liệu
                             rồi chèn vào câu (f-string), không gõ tay.
    - Biến valid           : đơn hợp lệ (loại "Hoàn hàng"), dùng cho các biểu đồ về tiền.
                             Biểu đồ 4 dùng toàn bộ master vì đơn hoàn vẫn có thể có đánh giá.
    - Hai dòng đầu phần import: matplotlib.use("Agg") phải đứng TRƯỚC import pyplot.

CÂU HỎI THƯỜNG GẶP KHI VẤN ĐÁP
    H: matplotlib và seaborn khác nhau thế nào?
    Đ: matplotlib là thư viện vẽ nền tảng (điều khiển từng chi tiết). seaborn xây trên matplotlib,
       vẽ biểu đồ thống kê đẹp hơn chỉ với vài dòng. Bài dùng seaborn để vẽ, matplotlib để tinh chỉnh.
    H: Vì sao biểu đồ 3 và 4 chỉ có 792 đơn?
    Đ: Chỉ những đơn có đánh giá mới có trường service_type và điểm sao. Nêu rõ trong phần giới hạn.
    H: dpi=300 nghĩa là gì?
    Đ: 300 điểm ảnh trên mỗi inch, ảnh sắc nét khi in hoặc chiếu lớn (đề yêu cầu 300 DPI).
    H: Heatmap có nhiều ô gần 1, có phải các biến có quan hệ nhân quả không?
    Đ: Không. Doanh thu, chi phí, lợi nhuận cùng được tính từ khối lượng nên tự nhiên tương quan cao
       (do công thức), không phải phát hiện mới.
"""
import sys                 # chỉnh bảng mã in ra màn hình

import matplotlib          # thư viện vẽ nền tảng

# "Agg" là chế độ vẽ thẳng ra file ảnh, không mở cửa sổ. Ổn định khi chạy không có màn hình
# (máy chủ, chạy nền) và đủ cho việc chỉ lưu ảnh PNG.
# Dòng này phải đặt TRƯỚC khi import pyplot.
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  # pyplot: các lệnh vẽ (tạo hình, trục, lưu ảnh)
import pandas as pd  # noqa: E402               # xử lý bảng
import seaborn as sns  # noqa: E402             # vẽ biểu đồ thống kê trên nền matplotlib

from step1_ingestion import BASE_DIR, load_data  # noqa: E402     # bước 1: đọc dữ liệu
from step2_cleaning import clean_data  # noqa: E402                # bước 2: làm sạch
from step3_merging_features import build_master  # noqa: E402     # bước 3: gộp bảng, chỉ số
from step4_eda_analysis import CANCELLED, analyze  # noqa: E402   # bước 4: kết quả phân tích

CHART_DIR = BASE_DIR / "outputs" / "charts"  # nơi lưu ảnh biểu đồ
DPI = 300                                    # độ nét theo đề yêu cầu
BLUE, ORANGE = "#1f6feb", "#f0883e"          # hai màu dùng cho biểu đồ 2 trục


def _setup():
    """Cài đặt chung cho mọi biểu đồ (chạy một lần trước khi vẽ)."""
    CHART_DIR.mkdir(parents=True, exist_ok=True)       # tạo thư mục nếu chưa có
    sns.set_theme(style="whitegrid", context="notebook")  # nền trắng có lưới nhẹ
    plt.rcParams["font.family"] = "DejaVu Sans"        # font có đủ dấu tiếng Việt
    plt.rcParams["axes.unicode_minus"] = False         # hiển thị dấu trừ đúng


def _save(fig, name: str) -> str:
    """Lưu hình ra PNG rồi đóng hình để giải phóng bộ nhớ. Trả về đường dẫn."""
    path = CHART_DIR / name
    fig.tight_layout()           # tự co giãn để chữ không bị cắt hay chồng lên nhau
    fig.savefig(path, dpi=DPI)
    plt.close(fig)
    return str(path)


def make_charts(master: pd.DataFrame) -> dict:
    """Vẽ 6 biểu đồ, lưu PNG 300 DPI, trả về {tên: đường dẫn}."""
    _setup()
    # Doanh thu/lợi nhuận chỉ tính trên đơn hợp lệ (loại Hoàn hàng).
    valid = master[master["status"] != CANCELLED].copy()   # .copy() để thêm cột mà không báo cảnh báo
    valid["DT_nghin"] = valid["Doanh_thu_thuan"] / 1_000   # đổi sang nghìn VNĐ cho dễ đọc
    paths = {}   # dictionary ghi lại đường dẫn từng ảnh đã lưu: {tên biểu đồ: đường dẫn}

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 1 - LINE PLOT 2 TRỤC TUNG: doanh thu và lợi nhuận theo tháng
    #   groupby("Thang") cộng theo tháng; chia 1.000.000 để ra đơn vị triệu VNĐ.
    #   twinx() tạo trục tung thứ hai dùng chung trục hoành: lợi nhuận nhỏ hơn doanh thu
    #   nên nếu vẽ chung một trục thì đường lợi nhuận bị dẹt.
    # ------------------------------------------------------------------
    m = valid.groupby("Thang")[["Doanh_thu_thuan", "Loi_nhuan_gop"]].sum() / 1_000_000
    # plt.subplots tạo "hình" (fig) và "trục vẽ" (ax1); figsize là (rộng, cao) tính bằng inch.
    fig, ax1 = plt.subplots(figsize=(10, 5.5))
    ax2 = ax1.twinx()   # trục tung thứ hai
    # marker: hình điểm đánh dấu (o tròn, s vuông); lw = độ dày nét; ls="--" là nét đứt.
    # .plot trả về danh sách đường vẽ, giữ lại (l1, l2) để gộp chú giải ở dưới.
    l1 = ax1.plot(m.index, m["Doanh_thu_thuan"], color=BLUE, marker="o", lw=2.5,
                  label="Doanh thu cước thuần (trục trái)")
    l2 = ax2.plot(m.index, m["Loi_nhuan_gop"], color=ORANGE, marker="s", ls="--", lw=2.5,
                  label="Lợi nhuận gộp (trục phải)")
    ax2.grid(False)  # tắt lưới của trục phải để khỏi rối
    ax1.set_xticks(range(1, 10))                              # vạch trục x tại tháng 1 đến 9
    ax1.set_xticklabels([f"T{i}" for i in range(1, 10)])      # ghi nhãn T1, T2, ... T9
    ax1.set_title("Biểu đồ 1: Doanh thu cước thuần và lợi nhuận gộp theo tháng (T1–T9/2026)",
                  fontweight="bold")
    ax1.set_xlabel("Tháng")
    ax1.set_ylabel("Doanh thu thuần (triệu VNĐ)", color=BLUE)
    ax2.set_ylabel("Lợi nhuận gộp (triệu VNĐ)", color=ORANGE)
    # Gộp chú giải của cả hai trục vào một khung.
    ax1.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="upper left")
    paths["1. Xu hướng theo tháng"] = _save(fig, "01_xu_huong_doanh_thu_loi_nhuan.png")

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 2 - GROUPED BAR: doanh thu thuần theo nhóm tuyến, trong từng tỉnh
    #   x = tỉnh, hue = nhóm tuyến (mỗi nhóm một màu, đặt cạnh nhau trong cùng tỉnh).
    #   bar_label ghi giá trị lên đầu mỗi cột.
    # ------------------------------------------------------------------
    g = valid.groupby(["province", "route_group"], as_index=False)["Doanh_thu_thuan"].sum()  # tỉnh x nhóm tuyến
    g["Doanh_thu_thuan"] /= 1_000_000   # đổi sang triệu VNĐ
    fig, ax = plt.subplots(figsize=(10.5, 6))
    # hue tách mỗi tỉnh thành các cột theo nhóm tuyến; palette là bảng màu có sẵn của seaborn.
    sns.barplot(data=g, x="province", y="Doanh_thu_thuan", hue="route_group", palette="Set2", ax=ax)
    for c in ax.containers:   # mỗi "container" là một nhóm cột cùng màu (một nhóm tuyến)
        ax.bar_label(c, fmt="%.1f", padding=2, fontsize=8)   # ghi giá trị, 1 số lẻ, lên đầu cột
    ax.set_title("Biểu đồ 2: Doanh thu thuần theo nhóm tuyến và tỉnh/thành phố", fontweight="bold")
    ax.set_xlabel("Tỉnh/thành phố của trung tâm phân phối")
    ax.set_ylabel("Doanh thu thuần (triệu VNĐ)")
    ax.legend(title="Nhóm tuyến")
    paths["2. Nhóm tuyến theo tỉnh"] = _save(fig, "02_doanh_thu_nhom_tuyen_tinh.png")

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 3 - BOXPLOT: giá trị cước mỗi đơn theo hình thức dịch vụ
    #   Hộp = 50% đơn ở giữa (Q1 đến Q3), vạch giữa = trung vị, "râu" = phạm vi thường,
    #   chấm tròn = ngoại lai. Chỉ đơn có service_type (dropna loại đơn không có đánh giá).
    # ------------------------------------------------------------------
    s = valid.dropna(subset=["service_type"])
    order = ["Hỏa tốc", "Tiêu chuẩn", "Tiết kiệm", "Thu hộ COD"]  # thứ tự cột theo đề
    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.boxplot(data=s, x="service_type", y="DT_nghin", order=order, hue="service_type",
                palette="pastel", legend=False, width=0.55, ax=ax)
    ax.set_title("Biểu đồ 3: Phân phối giá trị cước vận đơn theo hình thức dịch vụ", fontweight="bold")
    ax.set_xlabel("Hình thức dịch vụ")
    ax.set_ylabel("Cước thuần mỗi vận đơn (nghìn VNĐ)")
    paths["3. Cước theo dịch vụ"] = _save(fig, "03_phan_phoi_cuoc_dich_vu.png")

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 4 - HISTPLOT + KDE: phân phối điểm đánh giá 1-5 sao
    #   bins đặt các mốc 0,5; 1,5; ... để mỗi cột đúng bằng một số sao nguyên.
    #   kde=True vẽ thêm đường mật độ. Đường đỏ nét đứt là điểm trung bình.
    #   Dùng toàn bộ master (không loại đơn hoàn) vì người nhận hoàn hàng vẫn có thể đánh giá.
    # ------------------------------------------------------------------
    r = master["rating_detail_rating"].dropna()
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    sns.histplot(r, bins=[0.5, 1.5, 2.5, 3.5, 4.5, 5.5], kde=True, color="#2da44e",
                 edgecolor="black", alpha=0.65, ax=ax)
    ax.axvline(r.mean(), color="red", ls="--", lw=2, label=f"Điểm trung bình: {r.mean():.2f} sao")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_title("Biểu đồ 4: Phân phối điểm đánh giá dịch vụ giao hàng (1–5 sao)", fontweight="bold")
    ax.set_xlabel("Điểm đánh giá (sao)")
    ax.set_ylabel("Số lượt đánh giá")
    ax.legend()
    paths["4. Điểm đánh giá"] = _save(fig, "04_phan_phoi_diem_danh_gia.png")

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 5 - REGPLOT: tỷ lệ giảm cước (%) và lợi nhuận gộp mỗi đơn
    #   Mỗi chấm là một vận đơn; đường đỏ là đường hồi quy tuyến tính (xu hướng chung).
    #   x_jitter=0.3 rung nhẹ các chấm theo chiều ngang vì giảm cước chỉ có vài mức rời rạc
    #   (0%, 3%, 5%...), nếu không các chấm sẽ chồng thành cột thẳng.
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.regplot(x=valid["discount_rate"] * 100, y=valid["Loi_nhuan_gop"] / 1_000, ax=ax,
                x_jitter=0.3, scatter_kws={"alpha": 0.35, "s": 25, "color": BLUE},
                line_kws={"color": "red", "lw": 2})
    ax.set_xlim(left=-1)
    ax.set_title("Biểu đồ 5: Tương quan giữa tỷ lệ giảm cước và lợi nhuận gộp mỗi vận đơn",
                 fontweight="bold")
    ax.set_xlabel("Tỷ lệ giảm cước (%)")
    ax.set_ylabel("Lợi nhuận gộp mỗi đơn (nghìn VNĐ)")
    paths["5. Giảm cước và lợi nhuận"] = _save(fig, "05_tuong_quan_giam_cuoc_loi_nhuan.png")

    # ------------------------------------------------------------------
    # BIỂU ĐỒ 6 - HEATMAP: ma trận tương quan Pearson giữa các biến định lượng
    #   cols: cột gốc -> tên tiếng Việt hiển thị. .corr() tính tương quan từng cặp cột.
    #   annot=True ghi số trong ô; cmap="coolwarm": đỏ = dương, xanh = âm; vmin/vmax = -1/1.
    # ------------------------------------------------------------------
    cols = {"weight_kg": "Khối lượng (kg)", "distance_km": "Quãng đường (km)",
            "discount_rate": "Giảm cước", "Doanh_thu_thuan": "Doanh thu thuần",
            "Chi_phi_nhien_lieu": "Chi phí nhiên liệu", "Loi_nhuan_gop": "Lợi nhuận gộp",
            "Bien_loi_nhuan": "Biên lợi nhuận (%)", "rating_detail_rating": "Điểm đánh giá"}
    # list(cols) lấy các tên cột gốc; rename đổi sang tên tiếng Việt; corr() tính tương quan từng cặp.
    corr = valid[list(cols)].rename(columns=cols).corr()
    fig, ax = plt.subplots(figsize=(9.5, 7.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, center=0,
                square=True, linewidths=0.8, ax=ax)
    ax.set_title("Biểu đồ 6: Ma trận tương quan Pearson giữa các biến định lượng", fontweight="bold")
    plt.setp(ax.get_xticklabels(), rotation=35, ha="right")  # nghiêng nhãn trục x cho khỏi chồng
    paths["6. Ma trận tương quan"] = _save(fig, "06_ma_tran_tuong_quan.png")
    return paths   # trả về danh sách 6 ảnh đã lưu


def build_insights(master: pd.DataFrame, res: dict) -> dict:
    """Nhận xét từng biểu đồ, giới hạn dữ liệu và giải pháp. Con số được tính từ dữ liệu.

    res là kết quả của step4.analyze(), dùng lại để các con số nhận xét khớp với bước 4.
    """
    valid = master[master["status"] != CANCELLED]

    # --- Số liệu cho nhận xét biểu đồ 1: tháng cao nhất/thấp nhất và biên lợi nhuận chung ---
    month = valid.groupby("Thang")[["Doanh_thu_thuan", "Loi_nhuan_gop"]].sum()
    top_m, low_m = month["Doanh_thu_thuan"].idxmax(), month["Doanh_thu_thuan"].idxmin()  # idxmax: nhãn có giá trị lớn nhất
    margin = valid["Loi_nhuan_gop"].sum() / valid["Doanh_thu_thuan"].sum() * 100

    # --- Biểu đồ 2: nhóm tuyến và tỉnh chiếm tỷ trọng doanh thu lớn nhất ---
    grp = valid.groupby("route_group")["Doanh_thu_thuan"].sum()
    top_grp, top_grp_pct = grp.idxmax(), grp.max() / grp.sum() * 100
    prov = valid.groupby("province")["Doanh_thu_thuan"].sum()
    top_prov, top_prov_pct = prov.idxmax(), prov.max() / prov.sum() * 100

    # --- Biểu đồ 3 và 4: trung vị cước theo dịch vụ; tỷ lệ đánh giá cao/thấp ---
    svc = valid.dropna(subset=["service_type"]).groupby("service_type")["Doanh_thu_thuan"].median()
    rating = master["rating_detail_rating"].dropna()
    good = (rating >= 4).mean() * 100      # % đánh giá 4-5 sao
    low_good = (rating <= 2).mean() * 100  # % đánh giá 1-2 sao

    # --- Biểu đồ 5 và 6: các hệ số tương quan ---
    r_profit = res["c_corr_loi_nhuan"]
    r_margin = valid["discount_rate"].corr(valid["Bien_loi_nhuan"])
    # Đọc bình luận của các đánh giá 1-2 sao, xem phàn nàn về điều gì.
    # str.contains tìm chuỗi (nhiều từ khóa cách nhau bằng dấu |, nghĩa là "hoặc").
    low_cm = master.loc[master["rating_detail_rating"] <= 2, "rating_detail_comment"]
    late_pct = low_cm.str.contains("chậm|hẹn lại|Giao sai giờ", case=False).mean() * 100
    refund_pct = low_cm.str.contains("Hoàn hàng", case=False).mean() * 100
    over = res["e_ty_le_vuot"]
    hub = res["d_hieu_suat_m2"]
    worst_route = res["b_top_hoan_hang"].iloc[0]       # tuyến hoàn hàng cao nhất
    n_fb = master["rating_detail_rating"].notna().sum()  # số đơn có đánh giá

    # Các câu nhận xét dùng f-string: {biến:.1f} nghĩa là chèn giá trị, làm tròn 1 số lẻ.
    charts = {
        "1. Xu hướng theo tháng":
            f"Doanh thu thuần cao nhất ở tháng {top_m} ({month.loc[top_m, 'Doanh_thu_thuan'] / 1e6:.1f} triệu VNĐ) "
            f"và thấp nhất ở tháng {low_m} ({month.loc[low_m, 'Doanh_thu_thuan'] / 1e6:.1f} triệu). "
            f"Lợi nhuận gộp đi cùng chiều doanh thu, biên lợi nhuận gộp chung khoảng {margin:.1f}%.",
        "2. Nhóm tuyến theo tỉnh":
            f"Nhóm tuyến '{top_grp}' đóng góp nhiều nhất ({top_grp_pct:.1f}% doanh thu thuần). "
            f"{top_prov} dẫn đầu về tỉnh với {top_prov_pct:.1f}% tổng doanh thu "
            f"({(valid['province'] == top_prov).sum()} đơn hợp lệ).",
        "3. Cước theo dịch vụ":
            "Trung vị cước thuần mỗi đơn (nghìn VNĐ): " +
            ", ".join(f"{k} {v / 1000:.1f}" for k, v in svc.sort_values(ascending=False).items()) +
            ". Khối lượng trung vị của các dịch vụ gần như bằng nhau (5,5–5,9 kg) nên cước chênh lệch ít giữa các dịch vụ.",
        "4. Điểm đánh giá":
            f"Điểm trung bình {rating.mean():.2f} sao, {good:.1f}% đánh giá từ 4–5 sao, "
            f"{low_good:.1f}% từ 1–2 sao. Trong các đánh giá 1–2 sao, {late_pct:.0f}% nói về giao chậm, hẹn lại hoặc sai giờ và {refund_pct:.0f}% về hoàn hàng không báo trước.",
        "5. Giảm cước và lợi nhuận":
            f"Giảm cước chỉ tương quan âm yếu với lợi nhuận gộp tuyệt đối mỗi đơn (r = {r_profit:.2f}) vì lợi nhuận chủ yếu do khối lượng quyết định, "
            f"nhưng tương quan rất mạnh với biên lợi nhuận (r = {r_margin:.2f}). "
            f"Cước giảm không kéo theo đơn nặng hơn (r với khối lượng = {res['c_corr_khoi_luong']:.2f}) "
            f"hay khách hài lòng hơn (r với điểm = {res['c_corr_diem']:.2f}).",
        "6. Ma trận tương quan":
            f"Doanh thu thuần, chi phí nhiên liệu và lợi nhuận gộp tương quan mạnh với khối lượng vì cùng "
            f"được tính từ khối lượng (đa cộng tuyến do công thức). Điểm nhấn là biên lợi nhuận: giảm cước kéo biên xuống rõ rệt "
            f"(r = {r_margin:.2f}), còn khối lượng gần như không ảnh hưởng. Điểm đánh giá hầu như không liên quan đến các biến tài chính.",
    }
    # Giới hạn dữ liệu: phần nêu rõ để kết luận không bị hiểu quá mức.
    limits = [
        f"Chỉ {n_fb}/{len(master)} vận đơn có đánh giá, nên biểu đồ 3, 4 và các so sánh theo điểm chỉ phản ánh nhóm có phản hồi.",
        "Chi phí chỉ gồm nhiên liệu (fuel_cost_rate x khối lượng); chưa có lương tài xế, thuê kho, khấu hao, nên lợi nhuận gộp cao hơn lợi nhuận thực.",
        "Dữ liệu 9 tháng đầu năm 2026, chưa đủ để kết luận về mùa vụ; 2 đơn ngoại lai (450 kg, 380 kg) đã bị chặn về ngưỡng IQR.",
        "Doanh thu tính theo công thức khối lượng x đơn giá chứ không dùng shipping_fee gốc (có 32 ô thiếu).",
    ]
    # 3 giải pháp, mỗi cái bám vào một phát hiện có số liệu trong dữ liệu.
    solutions = [
        f"Kiểm soát chiết khấu: {over:.1f}% đơn hợp lệ giảm vượt mức tối đa của nhóm tuyến. "
        "Đặt trần cứng trong hệ thống tạo đơn theo bảng Surcharges.",
        f"Giảm hoàn hàng: '{worst_route['route_name']}' hoàn {worst_route['Ty_le_hoan_hang_%']:.1f}% (cao nhất). "
        f"Xác nhận người nhận trước khi giao; {refund_pct:.0f}% đánh giá thấp phàn nàn hoàn hàng không báo trước.",
        f"Tăng hiệu suất mặt bằng: {hub.iloc[0]['hub_name']} đạt {hub.iloc[0]['Doanh_thu_tren_m2']:,.0f} VNĐ/m2, "
        f"gấp {hub.iloc[0]['Doanh_thu_tren_m2'] / hub.iloc[-1]['Doanh_thu_tren_m2']:.1f} lần "
        f"{hub.iloc[-1]['hub_name']}. Cần xem lại công suất và chi phí thuê của các kho thấp (Sóc Trăng, Hậu Giang) trước khi mở rộng.",
    ]
    return {"charts": charts, "limits": limits, "solutions": solutions}


def main() -> None:
    """Chạy riêng bước 5 trong PyCharm: vẽ biểu đồ và in nhận xét."""
    sys.stdout.reconfigure(encoding="utf-8")
    clean, _ = clean_data(load_data())               # bước 1 và 2
    master, _ = build_master(clean, save=False)      # bước 3 (không ghi lại tệp CSV)
    for name, path in make_charts(master).items():   # vẽ và lưu 6 biểu đồ, in đường dẫn từng ảnh
        print(f"{name}: {path}")
    # analyze(master) là kết quả bước 4; build_insights dùng lại để nhận xét khớp với bước 4.
    ins = build_insights(master, analyze(master))
    for k, v in ins["charts"].items():
        print(f"\n[{k}] {v}")
    # "*danh_sách, sep=..." in từng phần tử, mỗi phần tử trên một dòng bắt đầu bằng "- ".
    print("\nGiới hạn:", *ins["limits"], sep="\n- ")
    print("\nGiải pháp:", *ins["solutions"], sep="\n- ")


if __name__ == "__main__":
    main()
