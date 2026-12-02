"use strict";

/* =====================================================================
   CHƯƠNG 1 & CHƯƠNG 2: NGUYÊN TẮC VÀ QUY TRÌNH TUYỂN DỤNG TỪ A ĐẾN Z
   ===================================================================== */
const WRONG_HIRE_LESSONS = [
    {
        title: "1. Sai người là sập kế hoạch tăng trưởng",
        detail: "Mang tư duy hệ thống cồng kềnh vào doanh nghiệp vừa và nhỏ, lập kế hoạch xa thực tế khiến đội ngũ không theo kịp, hiệu suất thấp và liên tục đổ lỗi cấp dưới (cả quý không đạt nổi 30% chỉ tiêu)."
    },
    {
        title: "2. Sai người là đốt tiền như đốt giấy",
        detail: "Chỉ tiêu không đạt nhưng các khoản lương thưởng và chi phí vận hành vẫn phải chi đều, có thể gây thiệt hại tới gần 30% ngân sách đầu tư chỉ vì một quyết định vội vàng."
    },
    {
        title: "3. Sai người phá hủy cả văn hóa đội ngũ",
        detail: "Phòng ban đang đoàn kết bị chia rẽ giữa người mới và người cũ, nhân sự chủ chốt mất động lực và nghỉ việc, doanh nghiệp tốn thêm nhiều tháng để ổn định lại tinh thần."
    }
];

const RIGHT_PERSON_PILLARS = [
    {
        title: "1. Năng lực chuyên môn phải qua thực chiến",
        detail: "Thiết kế bài kiểm tra mô phỏng 30% công việc thực tế, yêu cầu xử lý tình huống nóng của vị trí và kiểm tra khả năng áp dụng thay vì chỉ nghe kể lại kinh nghiệm trên hồ sơ."
    },
    {
        title: "2. Thái độ làm việc là yếu tố sống còn",
        detail: "Kỹ năng có thể đào tạo, thái độ đúng mới tạo kết quả bền vững. Kiểm tra bằng tình huống đạo đức nghề nghiệp, quan sát phản ứng khi bị chất vấn về thất bại và tốc độ tiếp nhận góp ý."
    },
    {
        title: "3. Mức độ gắn kết với văn hóa công ty",
        detail: "Kiểm tra độ tương thích qua 1 ngày làm việc thử cùng đội nhóm, câu hỏi tình huống xung đột giá trị (lợi nhuận ngắn hạn so với uy tín dài hạn) và cách tương tác với nhân viên cấp dưới."
    }
];

const PROCESS_STEPS = [
    {
        stepLabel: "Bước 1",
        tag: "Định chuẩn",
        title: "Xây dựng chân dung ứng viên",
        detail: "Xác định 3 kết quả đầu ra cụ thể khi đi làm, liệt kê 5 tiêu chí bắt buộc (2 chuyên môn, 2 thái độ, 1 giá trị cốt lõi) và vẽ chân dung lý tưởng. Đưa thẳng chân dung vào mô tả công việc để tiết kiệm 80% thời gian lọc hồ sơ."
    },
    {
        stepLabel: "Bước 2",
        tag: "Thu hút",
        title: "Viết tin tuyển dụng hấp dẫn theo công thức AIDA",
        detail: "Bán cơ hội thay vì liệt kê đầu việc: Tiêu đề thu hút như quảng cáo (A), đãi ngộ và môi trường rõ ràng (I), lộ trình thăng tiến cụ thể (D) và lời kêu gọi ứng tuyển mạnh mẽ (A). Dưới 50% hồ sơ đạt chuẩn trong tuần đầu phải viết lại tin."
    },
    {
        stepLabel: "Bước 3",
        tag: "Kênh nguồn",
        title: "Chọn kênh tuyển dụng tiết kiệm, hiệu quả cao",
        detail: "Phân bổ đúng kênh theo từng cấp bậc: ưu tiên giới thiệu nội bộ trước để tiết kiệm chi phí và hợp văn hóa; mỗi kênh phải viết nội dung phù hợp đối tượng và công khai lương thưởng."
    },
    {
        stepLabel: "Bước 4",
        tag: "Đánh giá",
        title: "Lọc hồ sơ & Phỏng vấn STAR + Bài kiểm tra",
        detail: "Lọc hồ sơ theo số liệu cụ thể và tốc độ phản hồi. Phỏng vấn sâu theo mô hình STAR kết hợp bài kiểm tra thực tế ngắn (15–30 phút). Tốt nhất có ít nhất 2 vòng phỏng vấn và 1 bài kiểm tra."
    },
    {
        stepLabel: "Bước 5",
        tag: "Chốt nhận việc",
        title: "Gửi thư mời rõ ràng & Giữ lửa trước ngày đi làm",
        detail: "Gửi thư mời minh bạch (vị trí, lương thưởng, ngày bắt đầu, người phụ trách) trong vòng 24–48 giờ. Chủ động gọi điện hoặc gửi email 1–2 lần/tuần, giới thiệu trước người hướng dẫn và gửi sớm tài liệu hội nhập."
    },
    {
        stepLabel: "Bước 6",
        tag: "Cải tiến",
        title: "Theo dõi 30–90 ngày & Tối ưu quy trình",
        detail: "Gặp riêng sau 30 ngày để đối chiếu kỳ vọng công việc thực tế và khảo sát ẩn danh sau 90 ngày. Xem quy trình tuyển dụng như một sản phẩm cần liên tục nâng cấp qua dữ liệu phản hồi."
    }
];

const RECRUITMENT_CHANNELS = [
    {
        channel: "Trang tuyển dụng (TopCV, VietnamWorks...)",
        audience: "Vị trí phổ thông đến trung cấp (Kinh doanh, Kế toán, Hành chính - Nhân sự).",
        tips: "Ghi rõ lương và phúc lợi ngay tiêu đề; mô tả ngắn gọn nhấn mạnh 3 lợi ích chính; thông tin minh bạch, dễ hiểu.",
        example: "Tuyển Nhân viên Kế toán — Lương 10–12 triệu + thưởng quý lên đến 3 tháng lương."
    },
    {
        channel: "LinkedIn",
        audience: "Vị trí quản lý, chuyên gia có kinh nghiệm, ứng viên chất lượng cao.",
        tips: "Nhấn mạnh cơ hội thăng tiến; nêu rõ chính sách đặc biệt (cổ phần, đào tạo); dùng ngôn ngữ chuyên nghiệp.",
        example: "Tuyển Trưởng phòng Marketing — Làm việc trực tiếp Ban Giám đốc, cơ hội nhận cổ phần."
    },
    {
        channel: "Nhóm tuyển dụng Facebook",
        audience: "Bán thời gian, thời vụ, sinh viên, lao động phổ thông.",
        tips: "Ngôn ngữ thân thiện, gần gũi; đăng kèm hình ảnh môi trường làm việc thực tế; phản hồi tin nhắn nhanh.",
        example: "Cần bạn năng động hỗ trợ bán hàng online — Lương 5tr + hoa hồng không giới hạn."
    },
    {
        channel: "Giới thiệu nội bộ (Ưu tiên số 1)",
        audience: "Mọi vị trí, đặc biệt vị trí quan trọng cần độ phù hợp văn hóa cao.",
        tips: "Thưởng hấp dẫn cho người giới thiệu (5–10 triệu); thông báo rộng rãi nội bộ; nêu rõ tiêu chuẩn tuyển chọn.",
        example: "Thưởng 10 triệu cho mỗi ứng viên trúng tuyển qua giới thiệu nội bộ."
    }
];

const THREE_GOLD_FACTORS = [
    { label: "1. Chuyên môn", method: "Bài kiểm tra thực tế và hỏi sâu về nghiệp vụ.", example: "Ví dụ: Ứng viên kỹ thuật xử lý bài tập trực tiếp 15 phút; ứng viên nội dung lập dàn ý bài viết 500 từ trong 20 phút." },
    { label: "2. Văn hóa", method: "Câu hỏi tình huống xung đột và quan sát thái độ ứng xử.", example: "Ví dụ: Hỏi ứng viên cách xử lý khi bất đồng quan điểm với cấp trên." },
    { label: "3. Tiềm năng", method: "Đánh giá tốc độ học hỏi và kế hoạch phát triển bản thân.", example: "Ví dụ: Hỏi về sách chuyên môn đã đọc gần đây hoặc mục tiêu nghề nghiệp 1–3 năm tới." }
];

const OPTIMIZE_STEPS = [
    { step: "1. Thu thập ý kiến", desc: "Hỏi ứng viên từ chối thư mời, hỏi trải nghiệm của nhân viên mới và phản hồi từ quản lý trực tiếp." },
    { step: "2. Tìm vấn đề chính", desc: "Rà soát điểm nghẽn: mô tả công việc chưa rõ, khung lương chưa cạnh tranh hay vòng phỏng vấn thiếu sát." },
    { step: "3. Thử nghiệm cải tiến", desc: "Điều chỉnh từng phần nhỏ: viết lại tin tuyển dụng, cập nhật bộ câu hỏi hoặc tinh gọn bài kiểm tra." },
    { step: "4. Đánh giá hiệu quả", desc: "So sánh trước và sau về tỷ lệ nhận thư mời, chất lượng nhân sự và mức độ hài lòng khi thử việc." }
];

/* =====================================================================
   CHƯƠNG 3 ĐẾN CHƯƠNG 8: 12 VỊ TRÍ CHUẨN + KHO TỰ TẠO ĐẶC THÙ
   ===================================================================== */
const BUILTIN_ROLE_PROFILES = [
    {
        key: "HCNS_STAFF",
        dept: "HCNS",
        deptName: "Phòng Hành chính - Nhân sự",
        label: "Nhân viên HCNS",
        passRule: "Đạt 7–8/10 câu vòng 1-1",
        summary: "Giúp bộ máy vận hành trơn tru từ việc nhỏ nhất: chấm công, lưu trữ hồ sơ, hậu cần và sự kiện nội bộ.",
        traits: [
            "Tổ chức & xử lý hành chính – hậu cần gọn gàng, biết sắp xếp ưu tiên.",
            "Cẩn thận, tỉ mỉ trong giấy tờ, lưu trữ hồ sơ khoa học và kiểm tra kỹ trước khi gửi.",
            "Cần cù, chủ động hoàn thành việc lặp lại hằng ngày, không đùn đẩy trách nhiệm.",
            "Bảo mật tuyệt đối hồ sơ nhân sự, hợp đồng lao động và bảng lương."
        ],
        testIds: ["T_HCNS_STAFF"]
    },
    {
        key: "HCNS_LEAD",
        dept: "HCNS",
        deptName: "Phòng Hành chính - Nhân sự",
        label: "Trưởng phòng HCNS",
        passRule: "Đạt 7–8/10 câu vòng 1-1",
        summary: "Thiết lập và kiểm soát toàn bộ hệ thống nhân sự, kết nối đội ngũ với Ban lãnh đạo và gìn giữ văn hóa doanh nghiệp.",
        traits: [
            "Giao tiếp và kết nối tốt với nhiều phòng ban (Kinh doanh, Kỹ thuật, Marketing...).",
            "Tư duy chiến lược về cơ cấu tổ chức, hoạch định nhân sự và lộ trình phát triển.",
            "Xây dựng và giữ lửa văn hóa doanh nghiệp xuyên suốt tuyển dụng – hội nhập – đánh giá.",
            "Bản lĩnh xử lý tình huống nhân sự nhạy cảm đúng luật và nhân văn; đào tạo đội ngũ kế thừa."
        ],
        testIds: ["T_HCNS_LEAD"]
    },
    {
        key: "KT_STAFF",
        dept: "KETOAN",
        deptName: "Phòng Kế toán",
        label: "Nhân viên Kế toán",
        passRule: "Đạt 7–8/10 câu vòng 1-1",
        summary: "Người giữ nền cho tính chính xác và minh bạch tài chính: theo dõi dòng tiền, đối soát chứng từ và cảnh báo sớm rủi ro.",
        traits: [
            "Cẩn thận và tỉ mỉ cao để tránh sai sót dây chuyền trên hóa đơn, định khoản.",
            "Nắm chắc nghiệp vụ kế toán cơ bản: định khoản, luồng chứng từ, bảng cân đối, giá thành.",
            "Tư duy đối chiếu chéo, phát hiện sai lệch số liệu và đề xuất hướng xử lý nhanh.",
            "Thành thạo phần mềm kế toán (MISA, FAST) và các hàm Excel; cầu tiến cập nhật luật thuế."
        ],
        testIds: ["T_KT_STAFF"]
    },
    {
        key: "KT_LEAD",
        dept: "KETOAN",
        deptName: "Phòng Kế toán",
        label: "Trưởng phòng Kế toán",
        passRule: "Đạt tối thiểu 10/12 câu vòng 1-1",
        summary: "Điều phối dòng tiền, quản trị rủi ro tài chính và tư vấn dữ liệu chuẩn xác cho Ban lãnh đạo.",
        traits: [
            "Xây dựng và chuẩn hóa hệ thống quy trình, biểu mẫu báo cáo kế toán – tài chính nội bộ.",
            "Kinh nghiệm trực tiếp quyết toán thuế, làm việc với cơ quan thuế và kiểm toán.",
            "Tư duy số liệu, biết chuyển hóa con số tài chính thành ngôn ngữ dễ hiểu cho lãnh đạo.",
            "Huấn luyện đội ngũ kế thừa; giữ vững nguyên tắc tài chính nhưng linh hoạt hỗ trợ kinh doanh."
        ],
        testIds: ["T_KT_LEAD"]
    },
    {
        key: "MKT_STAFF",
        dept: "MARKETING",
        deptName: "Phòng Marketing",
        label: "Nhân viên Marketing",
        passRule: "Vòng 1 (60%): đạt ≥2/3 câu; Vòng 2 (40%): thái độ & xử lý tình huống",
        summary: "Người kể chuyện đúng cách về sản phẩm, triển khai chiến dịch gắn liền với dữ liệu chuyển đổi thực tế.",
        traits: [
            "Thái độ chủ động, chịu trách nhiệm và không đổ lỗi cho thuật toán hay ngân sách.",
            "Hiểu sâu sản phẩm và khách hàng mục tiêu hơn là chỉ nói lý thuyết.",
            "Kỹ năng thực chiến chứng minh bằng chỉ số thật (ROAS, CPA, lượt chuyển đổi).",
            "Phối hợp tốt với Kinh doanh, Sản phẩm và Kỹ thuật."
        ],
        testIds: ["T_MKT_S1", "T_MKT_S2", "T_MKT_S3"]
    },
    {
        key: "MKT_LEAD",
        dept: "MARKETING",
        deptName: "Phòng Marketing",
        label: "Leader Marketing",
        passRule: "Trọng số: Trách nhiệm 30% • Sản phẩm 25% • Điều phối 25% • Dữ liệu 20%",
        summary: "Dẫn dắt đội ngũ, định hướng thương hiệu và tối ưu hiệu quả đầu tư tiếp thị theo số liệu thực chất.",
        traits: [
            "Trách nhiệm và quyết đoán (30%): chủ động nhận việc, ra quyết định nhanh, không đổ lỗi.",
            "Thấu hiểu sản phẩm và khách hàng (25%): nắm sâu nhu cầu thị trường và triển khai thực tế.",
            "Lãnh đạo và điều phối đa phòng ban (25%): gắn kết Marketing, Sales, Thiết kế, Kỹ thuật, CSKH.",
            "Tư duy chiến lược dựa trên dữ liệu (20%): bám sát ROI, CAC và tỷ lệ chuyển đổi."
        ],
        testIds: ["T_MKT_L1", "T_MKT_L2", "T_MKT_L3"]
    },
    {
        key: "PROD_STAFF",
        dept: "SANPHAM",
        deptName: "Phòng Sản phẩm",
        label: "Nhân viên Sản phẩm",
        passRule: "Trọng số: Thái độ 40% • Chuyên môn 40% • Kỹ năng 20% (Đạt ≥7/9 câu 1-1)",
        summary: "Hiểu trọn vẹn hành trình tạo ra sản phẩm, tư duy lấy người dùng làm trung tâm và kiểm soát chặt tiến độ.",
        traits: [
            "Thái độ (40%): chủ động hỏi sâu, phản biện xây dựng điềm đạm, nhận trách nhiệm đến cùng.",
            "Chuyên môn (40%): nắm quy trình phát triển sản phẩm từ nghiên cứu đến ra mắt, viết tài liệu rõ, kiểm thử theo góc nhìn người dùng.",
            "Kỹ năng công việc (20%): phối hợp liên phòng ban, quản lý tiến độ và dùng thành thạo công cụ (Excel, Jira, Notion...)."
        ],
        testIds: ["T_PROD_STAFF"]
    },
    {
        key: "PROD_LEAD",
        dept: "SANPHAM",
        deptName: "Phòng Sản phẩm",
        label: "Leader / Trưởng phòng Sản phẩm",
        passRule: "Trọng số: Thái độ 40% • Chuyên môn 40% • Kỹ năng 20% (Đạt ≥7/10 câu 1-1)",
        summary: "Điều hướng lộ trình sản phẩm dựa trên dữ liệu, giải quyết điểm nghẽn liên phòng ban và dẫn dắt đội ngũ.",
        traits: [
            "Thái độ lãnh đạo (40%): chủ động gánh vác, phản biện chiến lược sắc sảo, truyền cảm hứng tích cực.",
            "Chuyên môn tổng hợp (40%): làm chủ chu trình sản phẩm, viết & duyệt tài liệu chuẩn, ra quyết định bằng dữ liệu và thử nghiệm A/B.",
            "Kỹ năng vận hành (20%): hóa giải xung đột liên phòng ban, phòng ngừa rủi ro trễ hạn, cải tiến quy trình duyệt."
        ],
        testIds: ["T_PROD_LEAD"]
    },
    {
        key: "LOG_STAFF",
        dept: "LOGISTICS",
        deptName: "Phòng Vận đơn / Logistics",
        label: "Nhân viên Logistics",
        passRule: "Trọng số: Quy trình 30–40% • Trách nhiệm & Hệ thống 40–50% (Đạt ≥7/11 câu 1-1)",
        summary: "Xử lý đơn hàng chính xác, kiểm tra chéo kỹ lưỡng và phối hợp nhịp nhàng giữa kho, giao nhận và CSKH.",
        traits: [
            "Kiến thức nền & thao tác quy trình (30–40%): xử lý đơn trên phần mềm, kiểm hàng, in tem, đóng gói chuẩn không nhảy bước.",
            "Phối hợp và giao tiếp rõ ràng: nắm chặt mốc giao – nhận, báo cáo ngay khi thiếu hàng hay phát sinh lỗi.",
            "Tư duy trách nhiệm & tính hệ thống (40–50%): có danh mục tự kiểm tra 2–3 lớp, không đổ lỗi và biết đề xuất cải tiến."
        ],
        testIds: []
    },
    {
        key: "LOG_LEAD",
        dept: "LOGISTICS",
        deptName: "Phòng Vận đơn / Logistics",
        label: "Quản lý Logistics",
        passRule: "Trọng số: Kiểm soát quy trình 40–50% • Giao tiếp xử lý • Cải tiến hệ thống",
        summary: "Làm chủ toàn chuỗi vận hành vận đơn – kho bãi – giao nhận, tối ưu chi phí và xử lý khủng hoảng cao điểm.",
        traits: [
            "Kiểm soát quy trình tổng thể (40–50%): thiết kế SOP, quản trị chỉ số hiệu suất (thời gian xử lý, tỷ lệ lỗi/hoàn), chủ động phát hiện điểm nghẽn.",
            "Giao tiếp phối hợp & xử lý vấn đề: cầu nối giữa Kho – CSKH – Kinh doanh – Kế toán, giải quyết bình tĩnh theo nguyên nhân gốc.",
            "Tư duy chủ động & cải tiến: cân đối chi phí – hiệu suất – độ chính xác, chịu trách nhiệm toàn diện."
        ],
        testIds: ["T_LOG_LEAD"]
    },
    {
        key: "OPS_STAFF",
        dept: "VANTAC",
        deptName: "Vị trí Thao tác trực tiếp",
        label: "Nhân viên Pha chế / Phục vụ / CSKH",
        passRule: "Trọng số: Kiến thức nền <30% • Linh hoạt ca 30–40% • Tư duy dịch vụ quan trọng nhất",
        summary: "Điểm chạm đầu tiên trong trải nghiệm khách hàng: thao tác chuẩn, giữ vệ sinh và giữ thái độ phục vụ niềm nở.",
        traits: [
            "Kiến thức nền cơ bản (<30%): biết thao tác pha chế, bưng bê, nhận yêu cầu, giữ vệ sinh gọn gàng.",
            "Thời gian làm việc linh hoạt (30–40%): sẵn sàng xoay ca sáng/chiều, cuối tuần, ngày lễ và báo trước khi đổi lịch.",
            "Tư duy dịch vụ & thái độ (ưu tiên cao nhất): thân thiện, hỗ trợ đồng đội giờ cao điểm, nhận lỗi và sửa sai."
        ],
        testIds: []
    },
    {
        key: "OPS_LEAD",
        dept: "VANTAC",
        deptName: "Vị trí Thao tác trực tiếp",
        label: "Quản lý Pha chế / Phục vụ / Cửa hàng",
        passRule: "Trọng số: Thái độ làm chủ – Tư duy chủ quán chiếm 50%",
        summary: "Đại diện giữ văn hóa và chất lượng vận hành tại điểm bán, điều phối giờ cao điểm và dẫn dắt đội ngũ ổn định.",
        traits: [
            "Năng lực tổ chức: truyền đạt rõ mục tiêu ca làm, quan sát điểm nghẽn và chủ động điều phối.",
            "Kỹ năng giao tiếp & phản hồi: khen đúng lúc, góp ý cụ thể, bình tĩnh không dùng cảm xúc để điều hành.",
            "Tư duy chủ quán & trách nhiệm toàn diện (50%): quan tâm doanh thu, chi phí, nhân sự, trải nghiệm khách và không đổ lỗi."
        ],
        testIds: []
    }
];

const BUILTIN_INTERVIEW_QUESTIONS = [
    // --- CHƯƠNG 3A: NHÂN VIÊN HCNS ---
    { id: "HCNS-S-P1", roleKey: "HCNS_STAFF", round: "PHONE", title: "Kinh nghiệm làm hành chính", q: "Bạn có thể chia sẻ một chút về những công việc hành chính hoặc hỗ trợ nhân sự mà bạn từng đảm nhận trước đây không?", pass: "Từng làm ít nhất 6 tháng liên quan tới hành chính, nhân sự.", fail: "Chưa từng làm hoặc thời gian quá ngắn (dưới 3 tháng)." },
    { id: "HCNS-S-P2", roleKey: "HCNS_STAFF", round: "PHONE", title: "Mong muốn và động lực ứng tuyển", q: "Lý do bạn muốn ứng tuyển vị trí nhân viên HCNS là gì?", pass: "Trình bày rõ ràng, có mục tiêu và định hướng phù hợp với công việc.", fail: "Trả lời chung chung, thiếu định hướng rõ ràng." },
    { id: "HCNS-S-P3", roleKey: "HCNS_STAFF", round: "PHONE", title: "Kỹ năng công cụ văn phòng", q: "Kỹ năng sử dụng Word, Excel hoặc Google Sheets của bạn đến mức độ nào? Chia sẻ cụ thể?", pass: "Sử dụng tốt Word, Excel/Google Sheets cơ bản (nhập liệu, công thức đơn giản).", fail: "Chỉ biết sơ qua, chưa làm được thao tác cơ bản." },
    { id: "HCNS-S-P4", roleKey: "HCNS_STAFF", round: "PHONE", title: "Định hướng nghề nghiệp 1–3 năm", q: "Bạn có định hướng phát triển nghề nghiệp thế nào trong 1–3 năm tới và muốn nâng cao kỹ năng HCNS nào?", pass: "Định hướng rõ ràng, mong muốn nâng cao kỹ năng và học hỏi chuyên sâu.", fail: "Trả lời lệch ngành, muốn chuyển nghề hoặc tâm lý làm tạm thời." },
    { id: "HCNS-S-D1", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Quản lý hồ sơ nhân sự", q: "Bạn đã từng quản lý hồ sơ nhân sự chưa? Mô tả các bước quản lý hồ sơ mà bạn thường làm.", pass: "Nêu rõ các bước cụ thể: thu thập, phân loại, lưu trữ, cập nhật hồ sơ.", fail: "Không nêu rõ hoặc chỉ mô tả chung chung." },
    { id: "HCNS-S-D2", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Ứng dụng Excel trong HCNS", q: "Bạn sử dụng Excel để làm các công việc hành chính – nhân sự nào?", pass: "Trình bày rõ ứng dụng: quản lý dữ liệu, lập bảng chấm công, thống kê cơ bản.", fail: "Không mô tả rõ ứng dụng hoặc chỉ nêu chung chung." },
    { id: "HCNS-S-D3", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Kiến thức Luật Lao động cơ bản", q: "Những loại hợp đồng lao động nào phổ biến nhất theo Luật Lao động hiện hành?", pass: "Trả lời chính xác ít nhất 2 loại (xác định thời hạn, không xác định thời hạn).", fail: "Trả lời sai hoặc không rõ ràng." },
    { id: "HCNS-S-D4", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Kỹ năng bảo mật thông tin", q: "Theo bạn, thông tin nhân sự nào là nhạy cảm và cần bảo mật tuyệt đối?", pass: "Nêu rõ các thông tin như lương thưởng, thông tin cá nhân, thông tin gia đình.", fail: "Không nhận thức rõ hoặc thiếu sót nghiêm trọng." },
    { id: "HCNS-S-D5", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Chủ động trong công việc", q: "Nếu quản lý vắng mặt và phát sinh công việc quan trọng, bạn sẽ làm gì?", pass: "Chủ động liên hệ cấp trên hoặc các phòng ban liên quan để xử lý ngay.", fail: "Thụ động, chờ hướng dẫn." },
    { id: "HCNS-S-D6", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Tinh thần học hỏi, cầu tiến", q: "Bạn có từng chủ động tìm hiểu hay nâng cao kỹ năng nào liên quan đến HCNS không? Hãy chia sẻ thêm.", pass: "Trình bày được kỹ năng cụ thể đã học hoặc muốn học (khóa học, đào tạo nội bộ).", fail: "Không thể hiện sự chủ động học hỏi hoặc thiếu định hướng." },
    { id: "HCNS-S-D7", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Giao tiếp & Xử lý mâu thuẫn", q: "Khi nhận thấy bất đồng hoặc mâu thuẫn giữa các đồng nghiệp, bạn thường làm gì để hỗ trợ giải quyết?", pass: "Nêu rõ cách lắng nghe các bên, tổ chức hòa giải hiệu quả.", fail: "Không nêu rõ cách xử lý hoặc né tránh." },
    { id: "HCNS-S-D8", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Tính cẩn thận, tỉ mỉ", q: "Khi được giao sắp xếp, lưu trữ hồ sơ nhân sự, bạn thực hiện thế nào để đảm bảo không thất lạc?", pass: "Nêu rõ phương pháp cụ thể: đánh số, phân loại, ghi chú hệ thống.", fail: "Không đưa ra phương pháp cụ thể hoặc thiếu tính hệ thống." },
    { id: "HCNS-S-D9", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Kỹ năng tổ chức công việc", q: "Bạn thường tổ chức và lên kế hoạch công việc mỗi ngày ra sao để đảm bảo hiệu quả?", pass: "Trình bày rõ cách sắp xếp, ưu tiên việc hằng ngày (lập kế hoạch, ghi chú).", fail: "Thiếu kế hoạch cụ thể, không rõ ràng." },
    { id: "HCNS-S-D10", roleKey: "HCNS_STAFF", round: "DIRECT", title: "Làm việc dưới áp lực", q: "Bạn sắp xếp và triển khai công việc thế nào khi nhận nhiều nhiệm vụ cần hoàn thành gấp trong thời gian ngắn?", pass: "Biết ưu tiên công việc, quản lý thời gian khoa học và đề xuất hỗ trợ khi cần.", fail: "Trả lời chung chung hoặc quá phụ thuộc vào quản lý hướng dẫn từng bước." },

    // --- CHƯƠNG 3B: TRƯỞNG PHÒNG HCNS ---
    { id: "HCNS-L-P1", roleKey: "HCNS_LEAD", round: "PHONE", title: "Kinh nghiệm quản lý đội nhóm", q: "Bạn đã có kinh nghiệm quản lý đội nhóm bao nhiêu người và trong khoảng thời gian bao lâu?", pass: "Từng quản lý tối thiểu 3 người trở lên và kinh nghiệm ít nhất 1 năm.", fail: "Chưa từng quản lý hoặc kinh nghiệm dưới 6 tháng." },
    { id: "HCNS-L-P2", roleKey: "HCNS_LEAD", round: "PHONE", title: "Hoạch định & Triển khai công việc", q: "Bạn thường áp dụng phương pháp nào để phân công, theo dõi tiến độ và đảm bảo cả nhóm hoàn thành đúng hạn?", pass: "Đưa ra cách thức cụ thể: giao đầu việc rõ, đặt hạn chót, kiểm tra tiến độ định kỳ.", fail: "Trả lời chung chung, bị động, không có phương pháp." },
    { id: "HCNS-L-P3", roleKey: "HCNS_LEAD", round: "PHONE", title: "Xử lý xung đột nội bộ", q: "Khi nhóm có bất đồng ý kiến hoặc xung đột nội bộ, bạn xử lý thế nào? Nêu ví dụ cụ thể.", pass: "Cách xử lý rõ ràng, trao đổi trực tiếp, hòa giải bình tĩnh và trung lập.", fail: "Né tránh hoặc để mặc vấn đề tự xử lý." },
    { id: "HCNS-L-D1", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Luật Lao động & Bảo hiểm nâng cao", q: "Bạn xử lý thế nào khi người lao động yêu cầu giải thích quyền lợi BHXH, BHTN?", pass: "Hiểu rõ quyền lợi, chính sách BHXH/BHTN để tư vấn đầy đủ, chính xác.", fail: "Không rõ ràng hoặc thiếu kiến thức luật." },
    { id: "HCNS-L-D2", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Xây dựng quy trình nhân sự", q: "Bạn thường triển khai những bước cụ thể nào khi xây dựng một quy trình quản lý nhân sự mới?", pass: "Nêu rõ phương pháp từng bước cụ thể, có tính hệ thống.", fail: "Chung chung hoặc thiếu tính hệ thống." },
    { id: "HCNS-L-D3", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Lập kế hoạch & Báo cáo nhân sự", q: "Hãy nêu kinh nghiệm lập kế hoạch nhân sự theo quý hoặc năm của bạn.", pass: "Có kinh nghiệm rõ ràng, mô tả cách lập kế hoạch thực tế.", fail: "Không có kinh nghiệm hoặc mô tả sơ sài." },
    { id: "HCNS-L-D4", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Thành thạo Excel quản trị", q: "Với vai trò quản lý, bạn thường dùng Excel vào những công việc cụ thể nào để nâng cao hiệu quả?", pass: "Nêu rõ ứng dụng nâng cao: lập kế hoạch, quản lý KPI, báo cáo dữ liệu nhân sự.", fail: "Chỉ nêu cơ bản hoặc không rõ ràng." },
    { id: "HCNS-L-D5", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Đào tạo & Hội nhập nhân sự mới", q: "Khi tiếp nhận nhân viên mới, bạn áp dụng phương pháp nào để giúp họ nhanh hòa nhập và làm việc hiệu quả?", pass: "Trình bày phương pháp đào tạo và hội nhập rõ ràng, bài bản.", fail: "Thiếu kinh nghiệm đào tạo hoặc trả lời mơ hồ." },
    { id: "HCNS-L-D6", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Quản lý thời gian quản trị", q: "Bạn làm thế nào để cân bằng thời gian giữa công tác quản lý và nhiệm vụ chuyên môn?", pass: "Nêu phương pháp phân bổ thời gian rõ ràng, hợp lý và khả thi.", fail: "Không rõ hoặc thiếu khả thi." },
    { id: "HCNS-L-D7", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Thực tế quản lý đội nhóm", q: "Chia sẻ chi tiết kinh nghiệm quản lý nhóm trước đây (quy mô, thời gian, nhiệm vụ cụ thể).", pass: "Quản lý ít nhất 3 người trên 6 tháng, mô tả rõ nhiệm vụ quản lý.", fail: "Chưa từng quản lý hoặc mô tả chung chung." },
    { id: "HCNS-L-D8", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Kỹ năng giải quyết xung đột", q: "Trong trường hợp xảy ra xung đột nội bộ trong nhóm, bạn thực hiện những bước gì?", pass: "Đưa ra phương án rõ ràng: gặp mặt trực tiếp, lắng nghe hai chiều, hòa giải.", fail: "Không có phương án cụ thể hoặc trả lời chung chung." },
    { id: "HCNS-L-D9", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Thái độ chịu trách nhiệm", q: "Là người quản lý, khi công việc xảy ra sự cố, bạn thể hiện vai trò và trách nhiệm ra sao để hỗ trợ cả đội?", pass: "Chủ động nhận trách nhiệm, cùng tìm phương án giải quyết, thái độ cầu thị.", fail: "Né tránh trách nhiệm hoặc đổ lỗi cho người khác." },
    { id: "HCNS-L-D10", roleKey: "HCNS_LEAD", round: "DIRECT", title: "Cam kết phát triển 2–3 năm", q: "Mục tiêu phát triển của bạn với vai trò Trưởng phòng HCNS trong 2–3 năm tới là gì?", pass: "Mục tiêu phát triển rõ ràng và thể hiện cam kết gắn bó lâu dài.", fail: "Không rõ định hướng hoặc thiếu cam kết." },

    // --- CHƯƠNG 4A: NHÂN VIÊN KẾ TOÁN ---
    { id: "KT-S-P1", roleKey: "KT_STAFF", round: "PHONE", title: "Độ phù hợp lĩnh vực doanh nghiệp", q: "Công ty bạn từng làm có quy mô bao nhiêu, hoạt động lĩnh vực gì (sản xuất, thương mại, dịch vụ...)?", pass: "Mô tả rõ quy mô và lĩnh vực, có kinh nghiệm ngành tương tự hoặc chuyển đổi tốt.", fail: "Không nắm được tính chất ngành, mô tả mơ hồ." },
    { id: "KT-S-P2", roleKey: "KT_STAFF", round: "PHONE", title: "Phạm vi phụ trách nghiệp vụ", q: "Phòng kế toán trước đây có bao nhiêu người và bạn phụ trách chính phần nào (thuế, công nợ, nội bộ, tổng hợp...)?", pass: "Biết rõ vai trò và phần việc độc lập trong nhóm kế toán.", fail: "Trả lời chung chung, chưa từng đảm nhiệm phần việc độc lập." },
    { id: "KT-S-P3", roleKey: "KT_STAFF", round: "PHONE", title: "Phần mềm kế toán", q: "Bạn đã từng làm việc với những phần mềm kế toán nào và mức độ thành thạo ra sao?", pass: "Biết ít nhất một phần mềm phổ biến (MISA, FAST) ở mức khá.", fail: "Chưa từng sử dụng hoặc chỉ biết sơ sài." },
    { id: "KT-S-P4", roleKey: "KT_STAFF", round: "PHONE", title: "Kỹ năng Excel kế toán", q: "Bạn đã dùng những hàm Excel cơ bản và nâng cao nào để phục vụ công việc kế toán?", pass: "Thành thạo SUM, VLOOKUP, IF và các hàm nâng cao (INDEX, MATCH, SUMIFS, COUNTIFS...).", fail: "Không thành thạo hoặc chỉ biết sơ qua." },
    { id: "KT-S-P5", roleKey: "KT_STAFF", round: "PHONE", title: "Định hướng nghề kế toán", q: "Định hướng nghề nghiệp 1–3 năm tới của bạn trong lĩnh vực kế toán là gì?", pass: "Định hướng rõ ràng, muốn nâng cao chuyên môn kế toán – tài chính.", fail: "Lệch ngành, muốn chuyển nghề hoặc tâm lý làm tạm." },
    { id: "KT-S-D1", roleKey: "KT_STAFF", round: "DIRECT", title: "Nghiệp vụ kế toán tổng hợp", q: "Bạn đã làm những công việc cụ thể nào trong kế toán tổng hợp?", pass: "Kinh nghiệm rõ ràng về công nợ, báo cáo tài chính, báo cáo thuế.", fail: "Không rõ ràng hoặc chưa làm nghiệp vụ cụ thể." },
    { id: "KT-S-D2", roleKey: "KT_STAFF", round: "DIRECT", title: "Lập báo cáo tài chính", q: "Bạn đã từng lập báo cáo tài chính chưa? Các bước cơ bản bạn thực hiện là gì?", pass: "Nêu rõ từng bước: tập hợp số liệu, cân đối số dư, lập bảng cân đối kế toán, báo cáo KQKD.", fail: "Không rõ ràng hoặc thiếu các bước cơ bản." },
    { id: "KT-S-D3", roleKey: "KT_STAFF", round: "DIRECT", title: "Quyết toán thuế cuối năm", q: "Khi chuẩn bị quyết toán thuế cuối năm, bạn thường làm những công việc cụ thể nào?", pass: "Mô tả rõ việc kiểm tra chứng từ, đối chiếu số liệu, lập báo cáo quyết toán đầy đủ.", fail: "Không nêu rõ quy trình hoặc công việc cụ thể." },
    { id: "KT-S-D4", roleKey: "KT_STAFF", round: "DIRECT", title: "Xử lý sai sót số liệu", q: "Nếu phát hiện số liệu kế toán bị sai lệch nghiêm trọng, bạn sẽ xử lý như thế nào?", pass: "Đưa ra phương pháp kiểm tra, đối chiếu chứng từ, tìm nguyên nhân và khắc phục cụ thể.", fail: "Không có phương án xử lý cụ thể." },
    { id: "KT-S-D5", roleKey: "KT_STAFF", round: "DIRECT", title: "Excel chuyên sâu trong kế toán", q: "Bạn dùng các hàm hoặc tính năng nâng cao nào trên Excel / Google Sheets để xử lý dữ liệu kế toán?", pass: "Nêu rõ ứng dụng VLOOKUP, Pivot Table, SUMIF, COUNTIF...", fail: "Không biết rõ các hàm cụ thể." },
    { id: "KT-S-D6", roleKey: "KT_STAFF", round: "DIRECT", title: "Tự đánh giá điểm mạnh / điểm yếu", q: "Nêu 3 điểm mạnh và 3 điểm yếu của bạn trong công việc kế toán?", pass: "Gắn sát đặc thù nghề kế toán, nêu rõ ảnh hưởng và cách khắc phục điểm yếu.", fail: "Không liên quan nghề kế toán, trả lời mơ hồ, không có cách khắc phục." },
    { id: "KT-S-D7", roleKey: "KT_STAFF", round: "DIRECT", title: "Sự chủ động cải tiến", q: "Tại công ty cũ, bạn có từng chủ động đề xuất cải tiến quy trình kế toán hoặc quản lý dữ liệu không? Cụ thể là gì?", pass: "Nêu ít nhất 1 ví dụ cụ thể thể hiện vai trò chủ động cải tiến.", fail: "Chỉ làm theo phân công, không nhớ từng đề xuất gì." },
    { id: "KT-S-D8", roleKey: "KT_STAFF", round: "DIRECT", title: "Quản lý thời gian & Áp lực", q: "Bạn xử lý hiệu quả ra sao khi nhận nhiều báo cáo và chứng từ cần hoàn thành cùng lúc?", pass: "Có phương pháp ưu tiên công việc và quản lý thời gian rõ ràng.", fail: "Thiếu phương pháp xử lý hiệu quả." },
    { id: "KT-S-D9", roleKey: "KT_STAFF", round: "DIRECT", title: "Giải quyết chênh lệch số liệu", q: "Khi gặp chênh lệch trong số liệu, quy trình xử lý của bạn là gì?", pass: "Kiểm tra kỹ chứng từ, đối chiếu sổ sách để tìm nguyên nhân gốc và giải pháp.", fail: "Không có phương pháp cụ thể." },
    { id: "KT-S-D10", roleKey: "KT_STAFF", round: "DIRECT", title: "Cam kết cống hiến lâu dài", q: "Bạn cân bằng công việc và gia đình thế nào trong các giai đoạn kế toán cao điểm cuối tháng/quý?", pass: "Có kế hoạch rõ ràng, hợp lý và cam kết ổn định lâu dài.", fail: "Thiếu kế hoạch rõ ràng hoặc dễ bị ảnh hưởng dẫn tới thiếu cam kết." },

    // --- CHƯƠNG 4B: TRƯỞNG PHÒNG KẾ TOÁN ---
    { id: "KT-L-P1", roleKey: "KT_LEAD", round: "PHONE", title: "Kinh nghiệm quản lý đội kế toán", q: "Bạn đã từng quản lý bao nhiêu nhân viên kế toán, trong bao lâu và nhiệm vụ quản lý chính là gì?", pass: "Quản lý tối thiểu 3 nhân viên kế toán, kinh nghiệm ít nhất 2 năm.", fail: "Chưa từng quản lý hoặc dưới 1 năm." },
    { id: "KT-L-P2", roleKey: "KT_LEAD", round: "PHONE", title: "Kinh nghiệm quyết toán thuế", q: "Bạn đã lập báo cáo tài chính và quyết toán thuế cuối năm bao nhiêu kỳ? Vai trò giải trình trực tiếp hay hỗ trợ?", pass: "Trực tiếp lập BCTC và quyết toán thuế ít nhất 2 năm trở lên.", fail: "Chưa từng làm hoặc làm không trọn vẹn quy trình." },
    { id: "KT-L-D1", roleKey: "KT_LEAD", round: "DIRECT", title: "Xây dựng quy trình kế toán", q: "Khi xây dựng một quy trình kế toán mới cho phòng, bạn thực hiện những bước nào?", pass: "Phân tích nhu cầu thực tế, vẽ sơ đồ quy trình, thiết lập chốt kiểm soát, đào tạo và đánh giá hiệu quả.", fail: "Không rõ ràng các bước hoặc chưa có kinh nghiệm xây quy trình." },
    { id: "KT-L-D2", roleKey: "KT_LEAD", round: "DIRECT", title: "Kiểm soát nội bộ", q: "Bạn làm thế nào để đảm bảo hiệu quả kiểm soát nội bộ tại phòng kế toán?", pass: "Phân chia nhiệm vụ rõ, kiểm tra chéo dữ liệu, kiểm toán nội bộ định kỳ và phản hồi kịp thời.", fail: "Trả lời thiếu cụ thể các biện pháp kiểm soát." },
    { id: "KT-L-D3", roleKey: "KT_LEAD", round: "DIRECT", title: "Kiến thức sâu về thuế", q: "Bạn đã quyết toán thuế bao nhiêu kỳ? Nêu các vấn đề thường gặp và cách bạn xử lý?", pass: "Trực tiếp quyết toán từ 2 kỳ trở lên, trình bày rõ tình huống (thiếu chứng từ, lệch số, quy định thuế) và giải pháp.", fail: "Làm chưa đủ 2 kỳ hoặc trả lời mơ hồ." },
    { id: "KT-L-D4", roleKey: "KT_LEAD", round: "DIRECT", title: "Quản lý & Tối ưu ngân sách", q: "Bạn từng quản lý ngân sách kế toán thế nào để tối ưu chi phí cho doanh nghiệp?", pass: "Nêu rõ các bước lập ngân sách, theo dõi chi phí, phân tích sai lệch và đề xuất tối ưu.", fail: "Thiếu kinh nghiệm hoặc phương pháp cụ thể." },
    { id: "KT-L-D5", roleKey: "KT_LEAD", round: "DIRECT", title: "Lập kế hoạch tài chính", q: "Bạn xây dựng kế hoạch tài chính ngắn hạn và dài hạn cho doanh nghiệp như thế nào?", pass: "Thu thập & phân tích dữ liệu, dự báo mục tiêu, lập kịch bản dự phòng và cập nhật theo thực tế.", fail: "Thiếu kinh nghiệm lập kế hoạch tài chính." },
    { id: "KT-L-D6", roleKey: "KT_LEAD", round: "DIRECT", title: "Quản trị rủi ro tài chính", q: "Trong vai trò kế toán trưởng, bạn làm gì để phát hiện sớm và hạn chế rủi ro tài chính?", pass: "Đối chiếu sổ sách thường xuyên, phân tích biến động số liệu, cập nhật luật thuế và có phương án ứng phó.", fail: "Trả lời chung chung, thiếu thực tế." },
    { id: "KT-L-D7", roleKey: "KT_LEAD", round: "DIRECT", title: "Xử lý sai sót BCTC nghiêm trọng", q: "Khi phát hiện sai sót nghiêm trọng trong báo cáo tài chính, bạn xử lý thế nào để hạn chế thiệt hại?", pass: "Khoanh vùng, xác định nguyên nhân, đánh giá ảnh hưởng, phối hợp liên bộ phận khắc phục và ngăn tái diễn.", fail: "Không nêu rõ quy trình xử lý kịp thời." },
    { id: "KT-L-D8", roleKey: "KT_LEAD", round: "DIRECT", title: "Phong cách làm việc / lãnh đạo", q: "Nếu dùng 3 từ mô tả phong cách làm việc của bạn, bạn chọn từ nào và vì sao?", pass: "Từ khóa gắn nghề kế toán (tỉ mỉ, nguyên tắc, trách nhiệm, minh bạch, logic) kèm ví dụ cụ thể.", fail: "Dùng từ chung chung như vui vẻ, hòa đồng không thể hiện tư duy kế toán." },
    { id: "KT-L-D9", roleKey: "KT_LEAD", round: "DIRECT", title: "Quản lý bộ phận kế toán", q: "Bạn từng quản lý phòng kế toán bao nhiêu người, trong bao lâu và đạt kết quả cụ thể gì?", pass: "Quản lý từ 3 người trở lên tối thiểu 2 năm, nêu rõ phân công, giám sát và thành tích nhóm.", fail: "Dưới 3 người, dưới 2 năm hoặc không nêu rõ kết quả." },
    { id: "KT-L-D10", roleKey: "KT_LEAD", round: "DIRECT", title: "Nhìn người & Đào tạo nhân sự", q: "Một nhân viên kế toán giỏi theo bạn là người thế nào? Với nhân viên còn non, bạn đào tạo ra sao?", pass: "Tiêu chí sát thực tế (cẩn thận, hiểu quy trình, logic) và có cách đào tạo cụ thể (kèm 1:1, checklist, thực hành).", fail: "Để nhân viên tự học hoàn toàn, thiếu vai trò dẫn dắt." },
    { id: "KT-L-D11", roleKey: "KT_LEAD", round: "DIRECT", title: "Tổ chức & Đảm bảo tiến độ báo cáo", q: "Bạn quản lý khối lượng công việc phòng kế toán thế nào để báo cáo luôn hoàn thành đúng hạn?", pass: "Nêu rõ cách tổ chức, phân bổ thời gian và chủ động xử lý phát sinh.", fail: "Thiếu phương pháp tổ chức cụ thể." },
    { id: "KT-L-D12", roleKey: "KT_LEAD", round: "DIRECT", title: "Giao tiếp liên phòng ban", q: "Khi làm việc với các phòng ban không am hiểu tài chính, bạn giao tiếp thế nào để đạt mục tiêu chung?", pass: "Chuyển hóa ngôn ngữ kế toán sang ngôn ngữ phổ thông, dùng ví dụ/báo cáo trực quan và phối hợp linh hoạt.", fail: "Cứng nhắc kiểu 'đưa đúng số, ai hiểu thì hiểu', dễ tạo rào cản." },

    // --- CHƯƠNG 5A: NHÂN VIÊN MARKETING ---
    { id: "MKT-S-P1", roleKey: "MKT_STAFF", round: "PHONE", title: "Điểm mạnh gắn với vị trí", q: "Bạn tự đánh giá điểm mạnh lớn nhất của bản thân là gì và nó giúp gì cho vị trí Marketing này?", pass: "Điểm mạnh cụ thể liên quan trực tiếp (VD: phân tích dữ liệu để tối ưu quảng cáo, giảm chi phí, tăng chuyển đổi).", fail: "Chung chung như 'chăm chỉ, chịu khó' không gắn với công việc Marketing." },
    { id: "MKT-S-P2", roleKey: "MKT_STAFF", round: "PHONE", title: "Thành tựu định lượng gần nhất", q: "Công việc gần nhất bạn phụ trách cụ thể là gì và thành tựu nổi bật nhất bạn đạt được?", pass: "Mô tả rõ công việc và có số liệu thật (VD: quản lý ngân sách 150tr/tháng, giảm CPA từ 100k xuống 60k, doanh số tăng 25%).", fail: "Mơ hồ, không nhớ số liệu cụ thể." },
    { id: "MKT-S-P3", roleKey: "MKT_STAFF", round: "PHONE", title: "Định hướng nghề nghiệp", q: "Định hướng nghề nghiệp sắp tới của bạn là gì và tại sao chọn vị trí này?", pass: "Nêu rõ định hướng chuyên môn và lý do phù hợp thế mạnh/lĩnh vực.", fail: "Trả lời kiểu 'chưa rõ', 'ứng tuyển thử sức'." },
    { id: "MKT-S-D1", roleKey: "MKT_STAFF", round: "DIRECT", title: "Vòng 1 (60%) — Kết quả chiến dịch gần nhất", q: "Trong chiến dịch gần nhất bạn từng chạy, kết quả nổi bật nhất là gì? Bạn đóng vai trò gì và đã làm gì để đạt kết quả đó?", pass: "Nêu tên chiến dịch, mục tiêu, chỉ số cụ thể (ROAS, chuyển đổi, CPA) và hành động cá nhân cụ thể.", fail: "Kết quả mơ hồ, không rõ vai trò cá nhân, chỉ lặp lại hồ sơ." },
    { id: "MKT-S-D2", roleKey: "MKT_STAFF", round: "DIRECT", title: "Vòng 1 (60%) — Phân tích đối thủ", q: "Với chiến dịch quảng cáo gần đây, bạn đã phân tích đối thủ thế nào trước khi bắt đầu?", pass: "Phân tích sản phẩm, giá, thông điệp, nền tảng, chân dung khách hàng để rút ra điểm khác biệt.", fail: "Chỉ nói chung chung 'xem fanpage đối thủ', thiếu tư duy chiến lược." },
    { id: "MKT-S-D3", roleKey: "MKT_STAFF", round: "DIRECT", title: "Vòng 1 (60%) — Xử lý giảm truy cập tự nhiên", q: "Bạn ưu tiên làm gì khi website bắt đầu giảm lượng truy cập tự nhiên rõ rệt?", pass: "Thứ tự rõ: rà lỗi kỹ thuật, kiểm tra Google Search Console, đánh giá nội dung, rà backlink và xử lý gốc rễ.", fail: "Không có kế hoạch hoặc chỉ nói viết thêm bài mới mà không tìm nguyên nhân gốc." },
    { id: "MKT-S-D4", roleKey: "MKT_STAFF", round: "DIRECT", title: "Vòng 2 (40%) — Chi phí chuyển đổi tăng đột ngột", q: "Khi chi phí mỗi chuyển đổi tăng đột ngột 20% trong 48 giờ, bạn xử lý bước đầu như thế nào?", pass: "Rà soát tệp đối tượng, so sánh mẫu quảng cáo, kiểm tra trang đích; tạm dừng nhóm bất thường, thử nghiệm nội dung mới, giới hạn ngân sách.", fail: "Vòng vo, đổ lỗi cho hệ thống/thuật toán mà không có giải pháp." },
    { id: "MKT-S-D5", roleKey: "MKT_STAFF", round: "DIRECT", title: "Vòng 2 (40%) — Xử lý phản hồi tiêu cực", q: "Bạn xử lý thế nào khi một bài đăng trên fanpage nhận nhiều phản hồi tiêu cực từ khách hàng?", pass: "Đánh giá mức độ nghiêm trọng, phản hồi nhanh chuyên nghiệp, tiếp thu cải thiện và tránh tranh cãi kéo dài.", fail: "Né tránh, thiếu quy trình hoặc phản ứng tiêu cực với khách." },

    // --- CHƯƠNG 5B: LEADER MARKETING ---
    { id: "MKT-L-P1", roleKey: "MKT_LEAD", round: "PHONE", title: "Trách nhiệm & Thành quả nổi bật", q: "Mô tả cụ thể trách nhiệm ở công ty gần nhất và thành quả nổi bật nhất bạn đóng góp?", pass: "Nêu rõ vai trò chiến lược/điều phối kèm số liệu minh chứng (VD: tăng doanh số online từ 1 tỷ lên 1.5 tỷ/tháng).", fail: "Mô tả chung chung, không nhớ số liệu." },
    { id: "MKT-L-P2", roleKey: "MKT_LEAD", round: "PHONE", title: "Định hướng 2–3 năm", q: "Trong 2–3 năm tới bạn định hướng sự nghiệp thế nào và vị trí Leader Marketing đóng vai trò gì?", pass: "Mục tiêu trung hạn rõ ràng (Head of Marketing, quản trị P&L, đa kênh) và gắn chặt với vai trò hiện tại.", fail: "Vòng vo hoặc chỉ nói muốn thử sức." },
    { id: "MKT-L-P3", roleKey: "MKT_LEAD", round: "PHONE", title: "Quy mô đội nhóm & Ngân sách", q: "Đội nhóm lớn nhất và ngân sách quảng cáo lớn nhất bạn từng quản lý là bao nhiêu? Thành tựu tự hào nhất là gì?", pass: "Số liệu cụ thể ấn tượng (VD: nhóm 10 người, ngân sách 500tr/tháng, tăng doanh thu 30%, giảm CPA 20%).", fail: "Mơ hồ, không có con số dẫn chứng." },
    { id: "MKT-L-D1", roleKey: "MKT_LEAD", round: "DIRECT", title: "Vòng 1 (60%) — Chiến dịch thành công nhất", q: "Bạn từng chạy chiến dịch Marketing nào thành công nhất trong 6–12 tháng qua? Kết quả và vai trò cá nhân ra sao?", pass: "Nêu rõ chiến dịch, mục tiêu, chỉ số thực tế (ROAS, giảm chi phí/đơn, tăng đơn) và phần việc cá nhân trực tiếp phụ trách.", fail: "Nói chung chung 'tương tác ổn', núp sau từ 'team em làm'." },
    { id: "MKT-L-D2", roleKey: "MKT_LEAD", round: "DIRECT", title: "Vòng 1 (60%) — Phối hợp liên phòng ban", q: "Bạn làm cách nào để phòng Marketing phối hợp hiệu quả với Kinh doanh, Sản phẩm và Kỹ thuật?", pass: "Họp liên phòng ban định kỳ, thống nhất mục tiêu chung, dùng công cụ quản trị (Notion, Slack...) thể hiện tư duy hệ thống.", fail: "Chỉ nói chung chung 'cần phối hợp tốt' mà không có cơ chế cụ thể." },
    { id: "MKT-L-D3", roleKey: "MKT_LEAD", round: "DIRECT", title: "Vòng 1 (60%) — Xử lý giảm truy cập website", q: "Bạn ưu tiên làm gì khi website có dấu hiệu giảm lượng truy cập tự nhiên rõ rệt?", pass: "Kiểm tra kỹ thuật, trạng thái index trên Google Search Console, chất lượng nội dung, backlink và lộ trình khắc phục.", fail: "Không có kế hoạch hoặc chỉ kêu viết thêm nội dung mới." },
    { id: "MKT-L-D4", roleKey: "MKT_LEAD", round: "DIRECT", title: "Vòng 2 (40%) — Ngân sách bị cắt giảm 30%", q: "Nếu ngân sách Marketing bất ngờ bị cắt giảm 30%, bạn ứng phó thế nào để vẫn giữ hiệu quả?", pass: "Rà soát giữ kênh chuyển đổi cao nhất, cắt lãng phí, đẩy mạnh remarketing khách cũ và kênh chi phí thấp (SEO, nội dung tự nhiên).", fail: "Than phiền về ngân sách mà không có chiến lược tối ưu." },
    { id: "MKT-L-D5", roleKey: "MKT_LEAD", round: "DIRECT", title: "Vòng 2 (40%) — Quản lý nhân sự không đạt hiệu suất", q: "Khi một thành viên trong đội không đạt kỳ vọng về hiệu suất công việc, bạn sẽ làm gì?", pass: "Trao đổi trực tiếp tìm nguyên nhân, lập kế hoạch cải thiện có mốc thời gian và tiêu chí rõ ràng, kèm cặp/phân bổ lại hợp lý.", fail: "Chỉ nói 'nhắc nhở thêm' thiếu kế hoạch hành động và vai trò lãnh đạo." },

    // --- CHƯƠNG 6A: NHÂN VIÊN SẢN PHẨM ---
    { id: "PRD-S-P1", roleKey: "PROD_STAFF", round: "PHONE", title: "Kinh nghiệm tham gia tạo sản phẩm", q: "Bạn từng tham gia công đoạn nào trong quá trình tạo ra một sản phẩm cụ thể ở công ty cũ? Kể 1 ví dụ thực tế.", pass: "Nêu rõ tên sản phẩm, mô tả cụ thể công đoạn trực tiếp làm và vai trò cá nhân.", fail: "Mơ hồ kiểu 'em có tham gia hỗ trợ', không rõ công đoạn." },
    { id: "PRD-S-P2", roleKey: "PROD_STAFF", round: "PHONE", title: "Mong muốn & Định hướng", q: "Điều gì khiến bạn chọn phòng Sản phẩm và bạn kỳ vọng phát triển kỹ năng gì ở vị trí này?", pass: "Chủ động tìm hiểu vai trò phòng Sản phẩm, muốn đi sâu vào quy trình, nghiên cứu thị trường, quản lý dự án.", fail: "Chọn đại kiểu 'thấy hay nên thử', không gắn đặc thù vị trí." },
    { id: "PRD-S-D1", roleKey: "PROD_STAFF", round: "DIRECT", title: "Xử lý bất đồng trong dự án cũ", q: "Trong dự án sản phẩm gần nhất ở hồ sơ, có bước nào khiến bạn tranh luận với nhóm không? Bạn xử lý thế nào?", pass: "Kể tình huống thật, có phản biện xây dựng, vai trò chủ động và chịu trách nhiệm.", fail: "Không nhớ rõ sản phẩm, nói 'mọi thứ đều ổn'." },
    { id: "PRD-S-D2", roleKey: "PROD_STAFF", round: "DIRECT", title: "Điểm mạnh không thể thiếu", q: "Bạn có điểm mạnh nào mà nếu bạn rút lui khỏi dự án, cả nhóm sẽ thấy thiếu?", pass: "Điểm mạnh thật gắn với vai trò sản phẩm (cầu nối, tư duy logic, kiểm lỗi tốt, ra quyết định nhanh).", fail: "Chung chung như 'hòa đồng, vui vẻ'." },
    { id: "PRD-S-D3", roleKey: "PROD_STAFF", round: "DIRECT", title: "Hiểu quy trình phát triển sản phẩm", q: "Mô tả quy trình phát triển một sản phẩm bạn từng tham gia từ lúc lên ý tưởng đến khi ra mắt thị trường.", pass: "Đủ các bước: Nghiên cứu → Khách hàng → Concept → Mẫu thử → Hoàn thiện → Kiểm tra chất lượng → Ra mắt, kèm ví dụ đo lường được.", fail: "Chỉ mô tả 1–2 bước, lẫn lộn giữa sản phẩm với marketing/kỹ thuật." },
    { id: "PRD-S-D4", roleKey: "PROD_STAFF", round: "DIRECT", title: "Tư duy người dùng cuối", q: "Bạn đã từng làm gì để đảm bảo sản phẩm mình phụ trách phù hợp với người dùng mục tiêu?", pass: "Nêu hoạt động thực tế: khảo sát, phỏng vấn người dùng, phân tích đối thủ, thử nghiệm A/B, theo dõi phản hồi sau mua.", fail: "Chỉ làm theo cảm tính cá nhân hoặc ý kiến sếp, không nhắc người dùng." },
    { id: "PRD-S-D5", roleKey: "PROD_STAFF", round: "DIRECT", title: "Phân tích yêu cầu từ Kinh doanh", q: "Nếu phòng Kinh doanh đề xuất thay đổi tính năng/nội dung sản phẩm sắp ra mắt, bạn xử lý thế nào?", pass: "Phân tích lý do thị trường, đánh giá ảnh hưởng, bàn với thiết kế/kỹ thuật để cân bằng nhu cầu và tính khả thi.", fail: "Nhận mọi đề xuất không phân tích hoặc 'sếp bảo sao làm vậy'." },
    { id: "PRD-S-D6", roleKey: "PROD_STAFF", round: "DIRECT", title: "Quản lý tiến độ dự án", q: "Nếu một dự án có nguy cơ chậm tiến độ, bạn sẽ làm gì?", pass: "Phát hiện sớm, báo cáo và đề xuất phương án (tăng người, chia lại khối lượng, xin gia hạn hợp lý) cân bằng tốc độ và chất lượng.", fail: "Trả lời mơ hồ kiểu 'cố gắng làm nhanh hơn'." },
    { id: "PRD-S-D7", roleKey: "PROD_STAFF", round: "DIRECT", title: "Phản biện mang tính xây dựng", q: "Nếu bạn không đồng ý với quyết định sản phẩm của trưởng phòng, bạn sẽ làm gì?", pass: "Đưa ý kiến có dữ liệu và phân tích khách hàng, thái độ tích cực, tôn trọng quyết định cuối cùng nếu không thuyết phục được.", fail: "Không dám nói, phản ứng tiêu cực hoặc bảo thủ." },
    { id: "PRD-S-D8", roleKey: "PROD_STAFF", round: "DIRECT", title: "Trách nhiệm trước lỗi nghiêm trọng", q: "Nếu phát hiện lỗi nghiêm trọng trong sản phẩm ngay sát ngày ra mắt, bạn xử lý ra sao?", pass: "Báo cáo sớm, đề xuất sửa lỗi, kiểm tra liên đới các phần khác và tìm cách giảm thiểu hậu quả.", fail: "Chỉ nói 'xin lỗi rồi sửa' mà thiếu hành động kiểm soát rủi ro." },
    { id: "PRD-S-D9", roleKey: "PROD_STAFF", round: "DIRECT", title: "Sự bền bỉ & Chủ động", q: "Kể lại giai đoạn phải làm việc cường độ cao kéo dài khi làm sản phẩm. Điều gì giúp bạn duy trì động lực?", pass: "Tình huống thật, tinh thần tự nguyện sở hữu công việc, biết chia nhỏ đầu việc và phối hợp giữ nhịp.", fail: "Chỉ làm khi có người nhắc hoặc than vãn khối lượng việc." },

    // --- CHƯƠNG 6B: LEADER / TRƯỞNG PHÒNG SẢN PHẨM ---
    { id: "PRD-L-P1", roleKey: "PROD_LEAD", round: "PHONE", title: "Kinh nghiệm dẫn dắt đội sản phẩm", q: "Bạn từng dẫn dắt đội sản phẩm quy mô bao nhiêu người và đạt thành tựu định lượng gì nổi bật?", pass: "Nêu rõ quy mô nhóm, thời gian, kết quả định lượng (tăng số sản phẩm ra mắt, giảm lỗi, tối ưu quy trình duyệt).", fail: "Chỉ kể thành công chung cả nhóm, không rõ vai trò lãnh đạo cá nhân." },
    { id: "PRD-L-P2", roleKey: "PROD_LEAD", round: "PHONE", title: "Phẩm chất lãnh đạo cốt lõi", q: "Kỹ năng nào là sống còn để lãnh đạo thành công phòng Sản phẩm? Kể một tình huống thực tế bạn từng trải qua.", pass: "Nêu từ khóa cốt lõi (cân bằng sáng tạo và tiến độ, gỡ xung đột liên phòng ban, nhìn bài toán thị trường) kèm tình huống thật.", fail: "Chỉ liệt kê lý thuyết 'lắng nghe, quyết đoán' không có dẫn chứng." },
    { id: "PRD-L-D1", roleKey: "PROD_LEAD", round: "DIRECT", title: "Tầm nhìn đội nhóm 3 năm", q: "Nếu dẫn dắt nhóm sản phẩm trong 3 năm tới, bạn muốn nhóm được biết đến là nhóm thế nào và vai trò của bạn là gì?", pass: "Có tầm nhìn rõ về giá trị sản phẩm/quy trình tinh gọn/đào tạo nhân sự và vai trò định hướng lộ trình.", fail: "Chỉ nói về bản thân, thiếu tầm nhìn xây dựng đội ngũ." },
    { id: "PRD-L-D2", roleKey: "PROD_LEAD", round: "DIRECT", title: "Tự đánh giá trên 3 trục lãnh đạo", q: "Trên 3 trục (1) Xây đội nhóm, (2) Tư duy sản phẩm, (3) Phối hợp đa phòng ban — bạn mạnh nhất và yếu nhất ở đâu? Vì sao?", pass: "Tự đánh giá sâu sắc, không tô hồng, nêu rõ lý do và cách đang cải thiện điểm yếu.", fail: "Trả lời 'em đều ổn cả 3', thiếu chiều sâu tự nhận thức." },
    { id: "PRD-L-D3", roleKey: "PROD_LEAD", round: "DIRECT", title: "Vai trò Leader trong quy trình sản phẩm", q: "Mô tả chi tiết 5 giai đoạn phát triển sản phẩm và vai trò của người trưởng phòng ở từng giai đoạn.", pass: "Đủ 5 giai đoạn từ nghiên cứu đến hậu kỳ và nêu rõ vai trò phân bổ người, duyệt concept, giám sát chất lượng, xử lý lỗi hệ thống.", fail: "Thiếu giai đoạn hoặc chỉ đóng vai hỗ trợ kỹ thuật." },
    { id: "PRD-L-D4", roleKey: "PROD_LEAD", round: "DIRECT", title: "Hệ thống hóa trải nghiệm người dùng", q: "Làm sao đảm bảo đội nhóm luôn tập trung vào trải nghiệm người dùng khi làm sản phẩm?", pass: "Có hệ thống: chân dung người dùng, khảo sát định kỳ, gắn KPI theo phản hồi khách và đánh giá sau mỗi lần ra mắt.", fail: "Chỉ nói 'luôn lắng nghe khách hàng' không có công cụ/phương pháp." },
    { id: "PRD-L-D5", roleKey: "PROD_LEAD", round: "DIRECT", title: "Hóa giải xung đột 3 bên", q: "Bạn từng xử lý mâu thuẫn giữa Sản phẩm – Marketing – Kỹ thuật như thế nào?", pass: "Họp 3 bên, phân tích mục tiêu chung, xác định ưu tiên và phân vai minh bạch.", fail: "Trả lời chung chung hoặc thiên vị 1 bên." },
    { id: "PRD-L-D6", roleKey: "PROD_LEAD", round: "DIRECT", title: "Phân tích yêu cầu tăng chuyển đổi", q: "Khi Ban giám đốc yêu cầu 'tăng tỷ lệ chuyển đổi sản phẩm A', bạn bắt đầu từ đâu?", pass: "Phân tích dữ liệu hiện tại → xác định rào cản → nghiên cứu xu hướng → đề xuất cải tiến nội dung/thiết kế/UX và viết tài liệu yêu cầu chuẩn.", fail: "Trả lời cảm tính như 'đổi nội dung đi' mà không thu thập dữ liệu." },
    { id: "PRD-L-D7", roleKey: "PROD_LEAD", round: "DIRECT", title: "Xử lý trễ tiến độ do phòng khác", q: "Nếu dự án chậm 1 tuần vì phòng Thiết kế quá tải, bạn xử lý sao để giữ tiến độ tổng thể?", pass: "Đàm phán lại lịch trình, điều chỉnh luồng phụ thuộc, chia nhỏ khối lượng, chủ động tìm nguồn hỗ trợ.", fail: "Chỉ đổ lỗi cho phòng Thiết kế mà không gỡ rối." },
    { id: "PRD-L-D8", roleKey: "PROD_LEAD", round: "DIRECT", title: "Phản biện khi bị phản đối trong họp", q: "Nếu phương án sản phẩm bạn đề xuất bị phản đối trong cuộc họp, bạn xử lý thế nào?", pass: "Trình bày logic có số liệu, tôn trọng ý kiến khác, giữ bình tĩnh bảo vệ mục tiêu người dùng.", fail: "Tranh luận cảm tính cá nhân hoặc dễ lung lay không cơ sở." },
    { id: "PRD-L-D9", roleKey: "PROD_LEAD", round: "DIRECT", title: "Xử lý thu hồi sản phẩm lỗi", q: "Nếu sản phẩm bạn phụ trách bị thu hồi do lỗi nghiêm trọng, bạn báo cáo và xử lý ra sao?", pass: "Chủ động nhận trách nhiệm, báo cáo rõ nguyên nhân, đề xuất sửa lỗi, cập nhật quy trình kiểm soát và đào tạo lại nhóm.", fail: "Chậm báo cáo, đổ lỗi bên khác hoặc né tránh trách nhiệm." },
    { id: "PRD-L-D10", roleKey: "PROD_LEAD", round: "DIRECT", title: "Tinh thần làm chủ 'việc không tên'", q: "Có phần việc nhỏ lặp lại không thuộc riêng ai, nếu không làm có thể không ai biết nhưng làm sẽ tốn vài giờ cuối tuần — bạn xử lý thế nào?", pass: "Hiểu trách nhiệm gián tiếp của quản lý, chủ động xử lý hoặc phân bổ hợp lý, tìm cách tối ưu thời gian cho nhóm.", fail: "Từ chối đùn đẩy vì 'không thuộc trách nhiệm' hoặc tính toán công nhận." },

    // --- CHƯƠNG 7A: NHÂN VIÊN LOGISTICS ---
    { id: "LOG-S-P1", roleKey: "LOG_STAFF", round: "PHONE", title: "Kinh nghiệm thực tế Logistics", q: "Bạn đã từng làm công việc Logistics cụ thể nào và đạt kết quả ra sao?", pass: "Kinh nghiệm cụ thể, mô tả rõ kết quả (giảm tỷ lệ hàng hỏng, tối ưu quy trình giao nhận...).", fail: "Chưa có kinh nghiệm hoặc không rõ kết quả." },
    { id: "LOG-S-P2", roleKey: "LOG_STAFF", round: "PHONE", title: "Điều phối vận chuyển", q: "Bạn làm thế nào để quản lý và điều phối công việc vận chuyển hiệu quả?", pass: "Có phương pháp rõ ràng: lập lịch giao hàng, dùng phần mềm theo dõi vận đơn.", fail: "Thiếu phương pháp cụ thể, trả lời chung chung." },
    { id: "LOG-S-P3", roleKey: "LOG_STAFF", round: "PHONE", title: "Phối hợp các bộ phận", q: "Bạn phối hợp với kho, kinh doanh, CSKH thế nào để đảm bảo tiến độ giao nhận?", pass: "Chủ động giao tiếp thường xuyên, cập nhật tiến độ và xử lý ngay phát sinh.", fail: "Giao tiếp kém, thiếu chủ động hoặc phụ thuộc cấp trên." },
    { id: "LOG-S-D1", roleKey: "LOG_STAFF", round: "DIRECT", title: "Mức độ tham gia sâu công việc", q: "Ở công ty cũ bạn phụ trách những đầu việc nào? Phần nào bạn tập trung nhất?", pass: "Mô tả chi tiết đầu việc trực tiếp làm, hiểu logic quy trình và chủ động xử lý vấn đề.", fail: "Trả lời chung chung, không thể hiện trách nhiệm chính." },
    { id: "LOG-S-D2", roleKey: "LOG_STAFF", round: "DIRECT", title: "Phần mềm kho & Giao nhận", q: "Bạn đã dùng phần mềm quản lý kho hoặc giao nhận nào? Kể cụ thể cách sử dụng.", pass: "Có kinh nghiệm thực tế dùng phần mềm (SAP, ERP, Excel, phần mềm vận đơn...).", fail: "Chưa từng dùng hoặc trả lời mơ hồ." },
    { id: "LOG-S-D3", roleKey: "LOG_STAFF", round: "DIRECT", title: "Ưu tiên 50 đơn hàng cùng lúc", q: "Khi có 50 đơn hàng cần giao cùng lúc vào buổi sáng, bạn ưu tiên theo thứ tự nào? Vì sao?", pass: "Trả lời logic, biết sắp theo độ khẩn cấp, tuyến đường/khoảng cách, cam kết thời gian.", fail: "Không rõ thứ tự ưu tiên hoặc thiếu logic." },
    { id: "LOG-S-D4", roleKey: "LOG_STAFF", round: "DIRECT", title: "Xử lý lệch tồn kho", q: "Nếu phát hiện một đơn hàng trong kho bị lệch số lượng so với hệ thống, bạn xử lý cụ thể thế nào?", pass: "Đưa các bước rõ ràng: kiểm tra lại thực tế kho, đối chiếu phiếu, báo cáo cấp trên và điều chỉnh hệ thống.", fail: "Không rõ cách xử lý hoặc thiếu chi tiết." },
    { id: "LOG-S-D5", roleKey: "LOG_STAFF", round: "DIRECT", title: "Phối hợp khi Sales hối giao sớm", q: "Nếu bộ phận bán hàng liên tục hối thúc giao hàng sớm hơn lịch trình, bạn giao tiếp và phối hợp ra sao?", pass: "Giải pháp giao tiếp bình tĩnh, rõ ràng về tiến độ thực tế và phương án ưu tiên hợp lý.", fail: "Thiếu chủ động hoặc dễ gây căng thẳng." },
    { id: "LOG-S-D6", roleKey: "LOG_STAFF", round: "DIRECT", title: "Sự cố phương tiện vận chuyển", q: "Khi đơn hàng đang giao gặp sự cố phương tiện vận chuyển, bạn xử lý cụ thể như thế nào?", pass: "Giải pháp nhanh: liên hệ phương tiện dự phòng, điều phối lại và thông báo sớm cho khách/CSKH.", fail: "Trả lời chung chung hoặc thiếu chủ động." },
    { id: "LOG-S-D7", roleKey: "LOG_STAFF", round: "DIRECT", title: "Áp lực đơn hàng tăng gấp đôi", q: "Vào cuối tháng nhận yêu cầu giao lượng hàng gấp đôi bình thường, bạn làm gì để giữ tiến độ và chất lượng?", pass: "Trình bày rõ các bước chia nhóm đơn, tăng cường kiểm soát và phối hợp khả thi.", fail: "Thiếu giải pháp thực tế." },
    { id: "LOG-S-D8", roleKey: "LOG_STAFF", round: "DIRECT", title: "Ra quyết định khi thiếu chứng từ", q: "Một lô hàng cần giao gấp bị thiếu giấy tờ hải quan/chứng từ, bạn quyết định xử lý ra sao?", pass: "Quyết định kịp thời, khả thi, tuân thủ quy định và báo sớm cho các bên liên quan.", fail: "Thiếu quyết đoán, không rõ phương án." },
    { id: "LOG-S-D9", roleKey: "LOG_STAFF", round: "DIRECT", title: "Cải tiến quy trình kiểm kê", q: "Nếu thấy việc kiểm kê tồn kho hiện tại mất quá nhiều thời gian, bạn đề xuất giải pháp cải tiến nào?", pass: "Đề xuất cụ thể, khả thi (mã vạch, phân khu, kiểm kê xoay vòng, chuẩn hóa file...).", fail: "Giải pháp mơ hồ hoặc không khả thi." },
    { id: "LOG-S-D10", roleKey: "LOG_STAFF", round: "DIRECT", title: "Trách nhiệm với hàng hư hỏng", q: "Phát hiện một lô hàng đã giao có phần nhỏ bị hư hỏng, bạn xử lý thế nào?", pass: "Chủ động nhận trách nhiệm: xác minh mức độ, liên hệ khách hàng, thực hiện đổi trả và tìm nguyên nhân.", fail: "Né tránh hoặc không rõ cách xử lý." },
    { id: "LOG-S-D11", roleKey: "LOG_STAFF", round: "DIRECT", title: "Thích nghi phần mềm mới", q: "Nếu công ty triển khai phần mềm quản lý mới mà bạn chưa từng dùng, bạn sẽ làm gì?", pass: "Có kế hoạch chủ động tìm hiểu tài liệu, thực hành và nắm bắt nhanh.", fail: "Trả lời chung chung, thiếu kế hoạch." },

    // --- CHƯƠNG 7B: QUẢN LÝ LOGISTICS ---
    { id: "LOG-L-P1", roleKey: "LOG_LEAD", round: "PHONE", title: "Kinh nghiệm quản lý nhóm Logistics", q: "Bạn từng quản lý bao nhiêu nhân viên và hiệu quả đội nhóm đạt được ra sao?", pass: "Kinh nghiệm quản lý cụ thể, nêu rõ kết quả (giảm tỷ lệ hàng hỏng, tối ưu thời gian/chi phí).", fail: "Chưa có kinh nghiệm hoặc không rõ kết quả." },
    { id: "LOG-L-P2", roleKey: "LOG_LEAD", round: "PHONE", title: "Tư duy chiến lược Logistics", q: "Bạn thường xây dựng chiến lược quản lý Logistics dựa trên những tiêu chí nào?", pass: "Tư duy logic, nêu rõ tiêu chí đánh giá hiệu quả, tối ưu chi phí và quản trị rủi ro.", fail: "Trả lời chung chung, thiếu rõ ràng." },
    { id: "LOG-L-P3", roleKey: "LOG_LEAD", round: "PHONE", title: "Xử lý khủng hoảng khẩn cấp", q: "Khi xảy ra sự cố thất lạc hoặc chậm trễ hàng hóa nghiêm trọng, bạn xử lý thế nào?", pass: "Có quy trình: điều tra nhanh nguyên nhân, thông báo minh bạch cho khách, triển khai phương án thay thế.", fail: "Né tránh trách nhiệm, thiếu phương án." },
    { id: "LOG-L-D1", roleKey: "LOG_LEAD", round: "DIRECT", title: "Quản lý quy trình vận chuyển lớn", q: "Quy trình vận chuyển lớn nhất bạn từng quản lý là gì? Thành tích và thử thách chính?", pass: "Nêu rõ quy mô (nhân sự, sản lượng), thành tích đo lường được và cách vượt thử thách.", fail: "Thiếu kinh nghiệm quản lý hoặc không rõ thành tích." },
    { id: "LOG-L-D2", roleKey: "LOG_LEAD", round: "DIRECT", title: "Lập kế hoạch vận hành hàng quý", q: "Trình bày ngắn gọn cách bạn xây dựng kế hoạch vận hành hàng quý cho phòng Logistics.", pass: "Đủ bước: phân tích tồn kho & dữ liệu, dự báo nhu cầu, đặt mục tiêu KPI và kế hoạch nguồn lực.", fail: "Thiếu chi tiết, không logic." },
    { id: "LOG-L-D3", roleKey: "LOG_LEAD", round: "DIRECT", title: "Tối ưu chi phí vận hành", q: "Bạn sẽ làm gì để giảm chi phí vận hành Logistics mà vẫn đảm bảo chất lượng dịch vụ?", pass: "Giải pháp thực tiễn: tối ưu tuyến đường, đàm phán giá cước, quản lý tồn kho thông minh.", fail: "Chung chung, thiếu dẫn chứng thực tế." },
    { id: "LOG-L-D4", roleKey: "LOG_LEAD", round: "DIRECT", title: "Phát triển nhân viên trong nhóm", q: "Bạn áp dụng biện pháp gì để đào tạo và nâng cao kỹ năng cho nhân viên Logistics?", pass: "Biện pháp cụ thể: đào tạo nội bộ, tập huấn thực hành, đánh giá định kỳ và phản hồi 1:1.", fail: "Trả lời chung chung, không có hoạt động cụ thể." },
    { id: "LOG-L-D5", roleKey: "LOG_LEAD", round: "DIRECT", title: "Xử lý mất hoặc hư hỏng hàng lớn", q: "Nếu xảy ra mất hàng hoặc hư hỏng lớn khi vận chuyển, bạn xử lý ra sao?", pass: "Xác định nguyên nhân, liên hệ khách và bảo hiểm/đối tác, đưa phương án khắc phục và phòng ngừa.", fail: "Thiếu bước xử lý rõ ràng." },
    { id: "LOG-L-D6", roleKey: "LOG_LEAD", round: "DIRECT", title: "Xử lý lô hàng kẹt hải quan", q: "Nhận tin một lô hàng quan trọng bị kẹt hải quan ảnh hưởng tiến độ giao hàng, bạn xử lý thế nào?", pass: "Liên hệ trực tiếp cơ quan hải quan, cập nhật sớm cho khách hàng và kích hoạt phương án hàng thay thế nếu cần.", fail: "Giải pháp thiếu chi tiết, không linh hoạt." },
    { id: "LOG-L-D7", roleKey: "LOG_LEAD", round: "DIRECT", title: "Đàm phán với đối tác vận chuyển", q: "Bạn từng đàm phán thành công với nhà cung cấp/đối tác vận chuyển để có điều kiện tốt hơn chưa? Kết quả cụ thể?", pass: "Ví dụ rõ ràng về nội dung đàm phán và kết quả cải thiện (giảm cước, rút ngắn thời gian).", fail: "Chưa từng đàm phán hoặc kết quả mơ hồ." },
    { id: "LOG-L-D8", roleKey: "LOG_LEAD", round: "DIRECT", title: "Cải tiến tốc độ xử lý tại kho", q: "Nếu thời gian xử lý đơn tại kho kéo dài ảnh hưởng tiến độ giao, bạn cải thiện thế nào?", pass: "Tối ưu quy trình lấy/đóng hàng, ứng dụng công nghệ quản lý kho và sắp xếp lại nhân lực.", fail: "Thiếu giải pháp cụ thể." },
    { id: "LOG-L-D9", roleKey: "LOG_LEAD", round: "DIRECT", title: "Chiến lược Logistics 1 năm", q: "Bạn xây dựng chiến lược quản lý Logistics 1 năm tới thế nào để tăng hiệu suất và giảm rủi ro?", pass: "Kế hoạch logic có phân tích thị trường, dự báo rủi ro, phương án ứng phó và chỉ số KPI rõ ràng.", fail: "Thiếu tính chiến lược, không khả thi." },
    { id: "LOG-L-D10", roleKey: "LOG_LEAD", round: "DIRECT", title: "Xử lý xung đột đội nhóm", q: "Khi đội nhóm xảy ra xung đột nội bộ, bạn giải quyết thế nào để duy trì hiệu quả vận hành?", pass: "Đối thoại trực tiếp, tìm hiểu nguyên nhân gốc, tổ chức thảo luận công bằng và xây môi trường tích cực.", fail: "Không rõ phương án giải quyết." },

    // --- CHƯƠNG 8A: NHÂN VIÊN PHA CHẾ / PHỤC VỤ / CSKH ---
    { id: "OPS-S-D1", roleKey: "OPS_STAFF", round: "DIRECT", title: "Kinh nghiệm thực tế cơ bản", q: "Bạn từng làm pha chế/phục vụ/CSKH ở đâu chưa? Mô tả ngắn gọn các đầu việc bạn từng làm.", pass: "Nêu nơi làm cụ thể và mô tả được ít nhất 1–2 đầu việc (pha chế cơ bản, dọn bàn, phục vụ, nhận yêu cầu). Chấp nhận chưa có kinh nghiệm nếu quán đào tạo từ đầu.", fail: "Nói chung chung, không rõ công việc." },
    { id: "OPS-S-D2", roleKey: "OPS_STAFF", round: "DIRECT", title: "Chủ động học việc ngày đầu", q: "Nếu hôm đầu đi làm chưa rành quy trình, bạn xử lý thế nào để không ảnh hưởng ca làm?", pass: "Nêu ít nhất 1–2 hành động cụ thể: chủ động hỏi, quan sát, hỗ trợ việc đơn giản.", fail: "Thái độ thụ động, chờ đợi." },
    { id: "OPS-S-D3", roleKey: "OPS_STAFF", round: "DIRECT", title: "Thời gian làm việc linh hoạt", q: "Trong tuần bạn rảnh thời gian nào? Có thể xoay ca linh hoạt, làm buổi tối hoặc cuối tuần không?", pass: "Nêu rõ làm được 4–5 buổi/tuần, sẵn sàng xoay ca.", fail: "Chỉ làm được dưới 2 buổi/tuần hoặc không rõ khung giờ." },
    { id: "OPS-S-D4", roleKey: "OPS_STAFF", round: "DIRECT", title: "Ý thức giữ vệ sinh", q: "Theo bạn, đâu là những vị trí cần đảm bảo vệ sinh tại nơi làm việc?", pass: "Nêu được cả khu vực khách nhìn thấy lẫn các khu vực khuất, ít dùng bên trong.", fail: "Bỏ qua khu vực khuất hoặc xem nhẹ vệ sinh." },
    { id: "OPS-S-D5", roleKey: "OPS_STAFF", round: "DIRECT", title: "Tư duy dịch vụ cốt lõi", q: "Theo bạn làm phục vụ, pha chế hoặc chăm sóc khách hàng thì điều gì quan trọng nhất?", pass: "Thể hiện thái độ tốt và trách nhiệm: nhanh nhẹn, sạch sẽ, niềm nở, đúng món/đúng yêu cầu.", fail: "Trả lời chung chung không nêu yếu tố cụ thể." },
    { id: "OPS-S-D6", roleKey: "OPS_STAFF", round: "DIRECT", title: "Xử lý phản ánh của khách", q: "Nếu khách phản ánh món không giống lần trước họ dùng, bạn sẽ nói và làm gì?", pass: "Phản hồi lịch sự: kiểm tra lại đơn, xin lỗi nếu cần, giải thích nhẹ nhàng hoặc đổi theo quy định.", fail: "Phản hồi lạnh lùng, gắt gỏng hoặc thiếu khéo léo." },

    // --- CHƯƠNG 8B: QUẢN LÝ PHA CHẾ / PHỤC VỤ / CỬA HÀNG ---
    { id: "OPS-L-P1", roleKey: "OPS_LEAD", round: "PHONE", title: "Kinh nghiệm quản lý ca/nhóm", q: "Trước đây bạn từng quản lý nhóm pha chế/phục vụ khoảng bao nhiêu người và trong bối cảnh nào?", pass: "Quản lý thực tế tối thiểu 3–5 người trong môi trường quán, nhà hàng hoặc chuỗi dịch vụ.", fail: "Chưa có kinh nghiệm hoặc mô tả mơ hồ." },
    { id: "OPS-L-P2", roleKey: "OPS_LEAD", round: "PHONE", title: "Động lực & Định hướng quản lý", q: "Bạn mong đợi điều gì khi đảm nhận vai trò quản lý khu vực pha chế/phục vụ tại đây?", pass: "Mong muốn gắn bó lâu dài, nâng cao năng lực quản trị vận hành và lộ trình phát triển rõ trong ngành dịch vụ.", fail: "Trả lời kiểu 'thử sức', 'nhận tạm xem sao'." },
    { id: "OPS-L-P3", roleKey: "OPS_LEAD", round: "PHONE", title: "Nhận diện thách thức vận hành", q: "Bạn nghĩ điều gì là khó nhất khi làm quản lý trong quán cà phê / nhà hàng / điểm bán?", pass: "Nhận diện đúng khó khăn thật: giữ nhân sự ổn định, kiểm soát giờ cao điểm, duy trì trải nghiệm khách.", fail: "Trả lời mơ hồ hoặc nói không thấy khó gì." },
    { id: "OPS-L-D1", roleKey: "OPS_LEAD", round: "DIRECT", title: "Sẵn sàng đứng ca thao tác", q: "Khi thiếu người cần thay thế vị trí pha chế hoặc phục vụ, bạn sẽ đảm nhận việc gì và lưu ý thao tác nào?", pass: "Nêu ít nhất 2–3 thao tác cụ thể đúng vai trò và sẵn sàng xắn tay hỗ trợ khi cần.", fail: "Không biết thao tác cơ bản hoặc trả lời chung chung." },
    { id: "OPS-L-D2", roleKey: "OPS_LEAD", round: "DIRECT", title: "Kiểm soát vệ sinh trong ca", q: "Bạn kiểm soát vấn đề vệ sinh trong ca làm việc như thế nào?", pass: "Có phân công rõ, kiểm tra định kỳ và tiêu chí đánh giá vệ sinh cụ thể.", fail: "Chỉ nói 'dặn nhân viên làm kỹ' mà không có cơ chế kiểm tra." },
    { id: "OPS-L-D3", roleKey: "OPS_LEAD", round: "DIRECT", title: "Kiểm soát tiêu chuẩn sản phẩm", q: "Khi kiểm tra một món nhân viên vừa chuẩn bị xong, bạn nhìn vào những yếu tố nào để đánh giá đạt chuẩn?", pass: "Nêu ít nhất 3 tiêu chí cụ thể: định lượng, trình bày, thành phần, sạch sẽ, nhiệt độ/thời gian, đúng chuẩn thương hiệu.", fail: "Chỉ nói 'đúng hoặc đẹp là được', thiếu tiêu chuẩn rõ." },
    { id: "OPS-L-D4", roleKey: "OPS_LEAD", round: "DIRECT", title: "Điều phối giờ cao điểm & Khiếu nại", q: "Trong ca khách đông, đơn dồn, nhân viên rối và có 2 khách phàn nàn cùng lúc — bạn điều phối thế nào?", pass: "Giữ bình tĩnh, phân vai rõ, trực tiếp hỗ trợ điểm kẹt, xử lý phàn nàn trước với thái độ chủ động và trấn an đội ngũ.", fail: "Lúng túng, không có thứ tự ưu tiên hoặc đẩy cho cấp trên." },
    { id: "OPS-L-D5", roleKey: "OPS_LEAD", round: "DIRECT", title: "Xử lý nhân sự giỏi nhưng cáu gắt", q: "Nếu có nhân viên giỏi chuyên môn nhưng hay cáu gắt, không hợp tác lúc đông khách, bạn xử lý ra sao?", pass: "Nói chuyện riêng, phản hồi cụ thể ảnh hưởng đến nhóm, theo dõi tiến trình điều chỉnh và can thiệp đúng lúc nếu tái phạm.", fail: "Cực đoan đòi đuổi ngay hoặc chỉ nhắc nhở qua loa." },
    { id: "OPS-L-D6", roleKey: "OPS_LEAD", round: "DIRECT", title: "Xử lý phản ánh của khách thân thiết", q: "Một khách hàng quen phản ánh gần đây thái độ nhân viên không còn niềm nở, bạn xử lý thế nào?", pass: "Bình tĩnh lắng nghe, xin lỗi trấn an khách; sau đó gặp riêng nhân viên, kiểm tra camera và chấn chỉnh phong cách phục vụ.", fail: "Phản ứng cảm tính hoặc hời hợt." },
    { id: "OPS-L-D7", roleKey: "OPS_LEAD", round: "DIRECT", title: "Tiếp thu góp ý về điều hành", q: "Bạn từng được cấp trên góp ý về phong cách điều hành chưa? Bạn đã thay đổi điều gì và giữ lại điều gì?", pass: "Nêu ít nhất 1 ví dụ cụ thể về việc điều chỉnh bản thân, thể hiện tư duy cầu tiến có chọn lọc.", fail: "Né tránh kiểu 'em làm đúng nên không cần sửa' hoặc không có dẫn chứng." }
];

const BUILTIN_PRACTICAL_TESTS = [
    {
        id: "T_HCNS_STAFF",
        roleKey: "HCNS_STAFF",
        code: "Đề HCNS-01",
        title: "Bài kiểm tra năng lực — Nhân viên HCNS (2 phần)",
        duration: "48 giờ (cá nhân, không dùng AI)",
        mode: "Nộp qua email / Google Drive (hoặc chọn 1 phần làm trực tiếp tại buổi phỏng vấn)",
        data: [
            "Phần 1 (Xử lý sự cố nhân sự): Sáng thứ Hai, một nhân viên Kinh doanh nhắn vào nhóm Zalo toàn công ty phàn nàn bảng chấm công sai ảnh hưởng số ngày phép, thái độ rất bức xúc.",
            "Phần 2 (Tư duy hệ thống): Công ty 40 nhân sự chưa có hệ thống cho 5 quy trình: Tuyển dụng, Hội nhập nhân sự mới, Email sinh nhật/nghỉ lễ, Theo dõi nghỉ phép và Quản lý hồ sơ."
        ],
        tasks: [
            "Phần 1: Viết email phản hồi nội bộ trấn an chuyên nghiệp; đề xuất 3 bước kiểm tra – rà soát lỗi chấm công; nêu 2 nguyên tắc truyền thông nội bộ tránh lặp lại.",
            "Phần 2: Lập kế hoạch 1 tháng xử lý 5 đầu việc theo từng tuần; gợi ý cách dùng công cụ miễn phí (Google Sheets, Google Forms, Trello...); đề xuất 1 cách tự động hóa đơn giản cho 1 quy trình."
        ],
        evaluation: [
            "9–10 điểm: Trình bày rõ ràng, logic, thực tế, có tư duy tổ chức và đề xuất cải tiến tốt.",
            "7–8 điểm: Hoàn thành tốt nhiệm vụ, giải pháp có tính áp dụng, văn phong lịch sự trung lập.",
            "Dưới 6 điểm: Trả lời sơ sài, đổ lỗi hoặc thiếu giải pháp và tính hệ thống."
        ]
    },
    {
        id: "T_HCNS_LEAD",
        roleKey: "HCNS_LEAD",
        code: "Đề HCNS-02",
        title: "Bài kiểm tra năng lực — Trưởng phòng HCNS (2 phần)",
        duration: "48 giờ (hoặc chọn 1 phần trình bày trực tiếp)",
        mode: "Làm bài trực tuyến / Nộp bản kế hoạch hoàn chỉnh",
        data: [
            "Phần 1 (Khủng hoảng nội bộ): Trong 1 tháng có 3 nhân sự chủ chốt phòng Kinh doanh xin nghỉ liên tiếp vì áp lực cao, đánh giá lương thưởng thiếu minh bạch và cảm giác không được lắng nghe (cung cấp khảo sát ẩn danh, quy chế thưởng và thư nghỉ việc).",
            "Phần 2 (Tối ưu hệ thống): Doanh nghiệp 70 nhân sự có quy trình rời rạc, chưa tự động hóa chấm công – lương, đánh giá cảm tính, hội nhập chưa rõ ràng."
        ],
        tasks: [
            "Phần 1: Phân tích nguyên nhân gốc rễ rạn nứt nội bộ; lập kế hoạch 2 tuần hành động nhanh trấn an – giữ người; viết thư gửi toàn công ty (300–400 từ) thể hiện sự minh bạch và kết nối.",
            "Phần 2: Xây sơ đồ tổng thể hệ thống HCNS cho quy mô 50–100 người; gợi ý 3 công cụ ngân sách vừa phải; lập lộ trình triển khai 3 tháng ưu tiên khâu tác động lớn nhất."
        ],
        evaluation: [
            "9–10 điểm: Giải quyết toàn diện cả 2 phần, nhận diện đúng ≥80% vấn đề, chiến lược rõ và có sáng kiến nổi bật.",
            "7–8 điểm: Xử lý tốt phần lớn yêu cầu, cân bằng Con người – Quy trình – Công cụ, giải pháp khả thi.",
            "Dưới 6 điểm: Thiếu tư duy tổng thể hoặc giải pháp mơ hồ."
        ]
    },
    {
        id: "T_KT_STAFF",
        roleKey: "KT_STAFF",
        code: "Đề KT-01",
        title: "Bài kiểm tra năng lực — Nhân viên Kế toán (File Excel 4 trang)",
        duration: "24 giờ",
        mode: "Làm trực tuyến trên Excel / Google Sheets (gửi qua email hoặc Drive)",
        data: [
            "Trang 1: Dữ liệu hóa đơn đầu vào – đầu ra (50 dòng có cài lỗi ngày tháng, mã số thuế, tính sai đơn giá...).",
            "Trang 2: Bảng lương tạm tính (10 nhân viên có công thức thiếu chính xác hoặc thiếu điều kiện phụ).",
            "Trang 3: Báo cáo thu – chi theo tuần (lỗi công thức SUM, sai định dạng dòng tiền âm/dương).",
            "Trang 4: Danh mục tài khoản kế toán (trộn lẫn chưa đúng hệ thống 133, 511, 632...)."
        ],
        tasks: [
            "Kiểm tra toàn bộ 4 trang dữ liệu trong vòng 24 giờ.",
            "Đánh dấu rõ các lỗi sai, ghi chú nguyên nhân và đề xuất cách sửa hợp lý ngay trên bảng tính.",
            "Viết đoạn nhận xét ngắn (150–200 chữ) phân tích rủi ro kế toán – tài chính nếu không phát hiện kịp các lỗi trên."
        ],
        evaluation: [
            "Chỉ ra được ≥80% lỗi cài sẵn và đề xuất điều chỉnh công thức chính xác.",
            "Đoạn phân tích rủi ro thể hiện tư duy kiểm soát tài chính tổng thể.",
            "Trình bày sạch sẽ, mạch lạc, không phát sinh lỗi logic mới."
        ]
    },
    {
        id: "T_KT_LEAD",
        roleKey: "KT_LEAD",
        code: "Đề KT-02",
        title: "Bài kiểm tra năng lực — Trưởng phòng Kế toán (2 phần)",
        duration: "24–48 giờ (hoặc trình bày trực tiếp)",
        mode: "Làm bài phân tích và đề xuất phương án quản trị",
        data: [
            "Phần 1 (Tối ưu quy trình): Báo cáo tài chính cuối kỳ thường chậm 10–15 ngày do thu thập dữ liệu và đối soát lương – chi phí – công nợ rời rạc.",
            "Phần 2 (Đàm phán ngân sách): Phòng Kinh doanh – Marketing đề xuất tăng 30% ngân sách quý sau, trong khi phòng Kế toán phản biện vì ngân sách năm đã sát trần."
        ],
        tasks: [
            "Phần 1: Vẽ sơ đồ quy trình hiện tại và quy trình đề xuất; nêu 3 cải tiến quản lý dữ liệu chính; tính số ngày rút ngắn được.",
            "Phần 2: Soạn phương án dung hòa; lập bảng phân tích lợi ích – rủi ro theo từng kịch bản (giữ nguyên / cắt giảm / duyệt theo giai đoạn); viết kịch bản họp thuyết phục Trưởng phòng Marketing."
        ],
        evaluation: [
            "Xuất sắc (9–10 điểm): Tối ưu giảm ≥40% thời gian báo cáo, có sáng kiến chuyển đổi số, giải pháp đàm phán win-win kiểm soát tốt rủi ro.",
            "Đạt (7–8 điểm): Xử lý tốt phần lớn yêu cầu, phân tích số liệu rõ ràng, sát thực tế.",
            "Không đạt (<6 điểm): Thiếu phân tích số, tư duy cắt giảm cứng nhắc hoặc phương án thiếu khả thi."
        ]
    },
    {
        id: "T_MKT_S1",
        roleKey: "MKT_STAFF",
        code: "Đề MKT-NV1",
        title: "Bài kiểm tra Nhân viên Marketing (Mẫu 1) — Viết nội dung quảng cáo",
        duration: "30 phút",
        mode: "Thực hành viết nội dung trực tiếp hoặc trực tuyến",
        data: [
            "Công ty chuẩn bị ra mắt sản phẩm mới: ứng dụng theo dõi sức khỏe và quản lý căng thẳng dành cho giới trẻ văn phòng."
        ],
        tasks: [
            "Viết 01 bài đăng Facebook ngắn (~150 từ) nhấn mạnh lợi ích sản phẩm và kêu gọi tải ứng dụng.",
            "Viết 03 tiêu đề quảng cáo ngắn gọn, hấp dẫn phù hợp chạy trên Facebook và Instagram."
        ],
        evaluation: [
            "Xuất sắc: Nội dung chạm đúng nhu cầu văn phòng, tiêu đề thu hút dễ nhớ, kích thích hành động.",
            "Đạt: Đầy đủ thông tin, lợi ích rõ ràng, tiêu đề dễ hiểu.",
            "Không đạt: Sơ sài, không rõ lợi ích sản phẩm, tiêu đề kém hấp dẫn."
        ]
    },
    {
        id: "T_MKT_S2",
        roleKey: "MKT_STAFF",
        code: "Đề MKT-NV2",
        title: "Bài kiểm tra Nhân viên Marketing (Mẫu 2) — Ý tưởng hình ảnh quảng cáo",
        duration: "30–45 phút",
        mode: "Phác thảo hoặc thiết kế trực quan",
        data: [
            "Thiết kế một banner quảng cáo đơn giản quảng bá ứng dụng sức khỏe dành cho giới trẻ văn phòng trên mạng xã hội."
        ],
        tasks: [
            "Phác thảo hoặc thiết kế banner thể hiện rõ thông điệp chính của sản phẩm.",
            "Đề xuất yếu tố hình ảnh và bảng màu phù hợp với nhóm khách hàng mục tiêu."
        ],
        evaluation: [
            "Xuất sắc: Sáng tạo, trực quan, làm nổi bật thông điệp và rất hợp thị hiếu giới trẻ văn phòng.",
            "Đạt: Rõ ràng, đúng thông điệp và đối tượng.",
            "Không đạt: Mơ hồ, bố cục thiếu rõ ràng hoặc lệch đối tượng."
        ]
    },
    {
        id: "T_MKT_S3",
        roleKey: "MKT_STAFF",
        code: "Đề MKT-NV3",
        title: "Bài kiểm tra Nhân viên Marketing (Mẫu 3) — Lập kế hoạch quảng bá 1 tuần",
        duration: "45 phút",
        mode: "Lập bảng kế hoạch trên máy tính",
        data: [
            "Với ngân sách hạn chế, cần lập kế hoạch quảng bá sản phẩm ứng dụng sức khỏe mới trong 1 tuần."
        ],
        tasks: [
            "Xác định mục tiêu cụ thể (lượt tải, lượt tương tác...).",
            "Đề xuất kênh triển khai (Facebook, Instagram, Google Ads, TikTok...) kèm lý do lựa chọn.",
            "Phân bổ ngân sách chi tiết từng ngày và xác định 3 chỉ số KPI quan trọng nhất."
        ],
        evaluation: [
            "Xuất sắc: Mục tiêu rõ, chọn kênh chuẩn, phân bổ ngân sách hợp lý từng ngày, KPI đo lường thực tế.",
            "Đạt: Đủ 4 phần yêu cầu, có tính hợp lý.",
            "Không đạt: Mục tiêu, phân bổ ngân sách hoặc KPI mơ hồ, không liên quan."
        ]
    },
    {
        id: "T_MKT_L1",
        roleKey: "MKT_LEAD",
        code: "Đề MKT-LD1",
        title: "Bài kiểm tra Leader Marketing (Mẫu 1) — Xử lý bản thảo khẩn cấp",
        duration: "45 phút",
        mode: "Phân tích và soạn thảo trực tiếp",
        data: [
            "Nhận bản thảo cho chiến dịch quảng cáo lớn còn 24 giờ đến hạn nhưng nội dung chưa rõ, thông điệp mờ nhạt và bố cục thiếu logic."
        ],
        tasks: [
            "Đánh giá và liệt kê cụ thể các vấn đề trong bản thảo.",
            "Đề xuất phương án cải tiến nội dung rõ ràng, hiệu quả.",
            "Soạn email trao đổi chi tiết, thuyết phục và hợp tác với người phụ trách nội dung để kịp tiến độ."
        ],
        evaluation: [
            "Xuất sắc: Nhận diện 90–100% vấn đề, giải pháp sáng tạo, email chuyên nghiệp thúc đẩy tinh thần nhóm.",
            "Đạt: Nhận diện 70–89% vấn đề, phương án hợp lý, email lịch sự có tính hợp tác.",
            "Không đạt: Nhận diện dưới 70%, phương án mơ hồ hoặc email thiếu chuyên nghiệp."
        ]
    },
    {
        id: "T_MKT_L2",
        roleKey: "MKT_LEAD",
        code: "Đề MKT-LD2",
        title: "Bài kiểm tra Leader Marketing (Mẫu 2) — Tối ưu quy trình nội bộ",
        duration: "60 phút",
        mode: "Phân tích sơ đồ quy trình và lập kế hoạch",
        data: [
            "Quy trình triển khai chiến dịch Marketing hiện tại rườm rà, thường xuyên chậm tiến độ và hiệu quả thấp."
        ],
        tasks: [
            "Phân tích quy trình hiện tại và chỉ ra các bước dư thừa hoặc kém hiệu quả.",
            "Đề xuất quy trình mới rút ngắn thời gian xử lý nhưng vẫn giữ chất lượng.",
            "Lập kế hoạch áp dụng và dự đoán tỷ lệ thời gian tiết kiệm được."
        ],
        evaluation: [
            "Xuất sắc: Chỉ ra đủ điểm yếu, quy trình mới khoa học tiết kiệm ≥40% thời gian.",
            "Đạt: Quy trình mới hợp lý, tiết kiệm 20–39% thời gian.",
            "Không đạt: Phân tích mơ hồ, tiết kiệm dưới 20% thời gian."
        ]
    },
    {
        id: "T_MKT_L3",
        roleKey: "MKT_LEAD",
        code: "Đề MKT-LD3",
        title: "Bài kiểm tra Leader Marketing (Mẫu 3) — Đàm phán nội bộ dưới áp lực",
        duration: "60 phút",
        mode: "Lập phương án và kịch bản họp",
        data: [
            "Ngân sách Marketing bị giảm bất ngờ 25%, phòng Kinh doanh muốn rút ngắn tiến độ chiến dịch trong khi phòng Marketing lo ngại ảnh hưởng nghiêm trọng đến chất lượng."
        ],
        tasks: [
            "Xây kế hoạch đàm phán dung hòa lợi ích giữa Kinh doanh và Marketing.",
            "Lập bảng phân tích lợi ích – rủi ro của từng phương án đề xuất.",
            "Viết kịch bản chi tiết cho cuộc họp giải quyết xung đột trong 1 giờ."
        ],
        evaluation: [
            "Xuất sắc: Phương án dung hòa sáng tạo, bảng phân tích chi tiết, kịch bản họp linh hoạt giải quyết dứt điểm.",
            "Đạt: Phương án cân bằng khả thi, phân tích rõ, kịch bản giải quyết phần lớn vấn đề.",
            "Không đạt: Phương án thiếu thực tế, không hóa giải được xung đột."
        ]
    },
    {
        id: "T_PROD_STAFF",
        roleKey: "PROD_STAFF",
        code: "Đề SP-01",
        title: "Bài kiểm tra Nhân viên Sản phẩm — Phân tích sản phẩm & Đề xuất cải tiến",
        duration: "45–60 phút",
        mode: "Viết bài phân tích (thang 10 điểm, đạt ≥7/10)",
        data: [
            "Chọn 01 sản phẩm bất kỳ bạn từng sử dụng hoặc hiểu rõ (sách, mỹ phẩm, phần mềm học tập, ứng dụng đặt hàng, đồ gia dụng...)."
        ],
        tasks: [
            "Mô tả sản phẩm từ góc nhìn của người làm sản phẩm (không phải khách hàng thông thường).",
            "Phân tích nhóm người dùng chính và đặc điểm hành vi.",
            "Đánh giá 1 điểm mạnh, 1 điểm chưa tốt và đề xuất 1 cải tiến khả thi."
        ],
        evaluation: [
            "Hiểu bản chất sản phẩm đúng vai trò (2đ) • Phân tích người dùng logic có insight (2đ).",
            "Đánh giá điểm mạnh/yếu dựa trên hành vi thực tế (2đ) • Đề xuất cải tiến có căn cứ, áp dụng được ngay (2đ).",
            "Trình bày súc tích, có bố cục rõ ràng (2đ). Tổng ≥7/10 là Đạt."
        ]
    },
    {
        id: "T_PROD_LEAD",
        roleKey: "PROD_LEAD",
        code: "Đề SP-02",
        title: "Bài kiểm tra Leader Sản phẩm — Xử lý khủng hoảng cận ngày ra mắt",
        duration: "45–60 phút",
        mode: "Giải tình huống quản trị (thang 10 điểm, đạt ≥7/10)",
        data: [
            "Còn 10 ngày đến hạn phát hành sản phẩm mới nhưng: (1) Thiết kế quá tải chưa xong giao diện/bìa; (2) Nhân sự nội dung chủ lực xin nghỉ đột xuất; (3) Marketing chưa có bản mô tả sản phẩm đầy đủ."
        ],
        tasks: [
            "Liệt kê 3–5 bước xử lý tình huống này.",
            "Với vai trò Leader, bạn ưu tiên xử lý việc gì trước và vì sao?",
            "Nếu không thể hoàn thiện 100% kế hoạch ban đầu, bạn điều chỉnh theo hướng nào?"
        ],
        evaluation: [
            "Xác định đúng 3 vấn đề chồng chéo (2đ) • Phân tích ưu tiên biết giữ – điều chỉnh – loại bỏ (2đ).",
            "Hành động điều phối liên phòng ban cụ thể (2đ) • Giữ mục tiêu chất lượng và giảm thiểu rủi ro (2đ).",
            "Lập luận logic thể hiện bản lĩnh lãnh đạo (2đ). Tổng ≥7/10 là Đạt."
        ]
    },
    {
        id: "T_LOG_LEAD",
        roleKey: "LOG_LEAD",
        code: "Đề LOG-01",
        title: "Bài kiểm tra Quản lý Logistics — Điều phối khủng hoảng cao điểm Flash Sale",
        duration: "45–60 phút",
        mode: "Giải tình huống vận hành (thang 10 điểm, đạt ≥7/10)",
        data: [
            "Tuần cao điểm Flash Sale: (1) Đơn hàng tăng 200% nhưng kho vừa có nhân sự nghỉ đột xuất; (2) Phần mềm lỗi đồng bộ cập nhật chậm 3–4 tiếng; (3) Đối tác giao hàng quá tải báo chậm tuyến; (4) CSKH liên tục bị khách phản ánh vì không nắm tình trạng đơn."
        ],
        tasks: [
            "Liệt kê 3–5 bước hành động xử lý tình huống.",
            "Nếu không đảm bảo 100% giao đúng hạn, bạn ưu tiên mục tiêu nào?",
            "Bạn sẽ báo cáo và đề xuất gì với cấp trên để kiểm soát khủng hoảng?"
        ],
        evaluation: [
            "Xác định đúng 3 vấn đề cốt lõi: nhân sự – hệ thống – đối tác (2đ) • Ưu tiên chiến lược biết buông – giữ, chia ca/tuyến hợp lý (2đ).",
            "Hành động phân luồng kết nối Kho – Giao hàng – CSKH rõ ràng (2đ) • Kiểm soát rủi ro và truyền thông giảm căng thẳng nội bộ (2đ).",
            "Tư duy quản lý và báo cáo minh bạch, có tính hệ thống (2đ). Tổng ≥7/10 là Đạt."
        ]
    }
];

