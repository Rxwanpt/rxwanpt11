"use strict";

/* =====================================================================
   CẤU HÌNH KẾT NỐI BACKEND PYTHON & SAO LƯU TÙY CHỌN
   ===================================================================== */
const APP_CONFIG = {
    // Tên hiển thị trên tiêu đề (để trống để giữ "HỆ THỐNG TUYỂN DỤNG")
    companyName: "",

    // Bật lưu trữ tập trung qua Python FastAPI + SQLite (khuyên dùng)
    usePythonBackend: true,

    // Địa chỉ Backend Python khi mở file HTML trực tiếp (để tự động khi chạy qua /tuyen-dung/)
    hrEndpoint: "http://127.0.0.1:8090",

    // Kho lưu trữ Firebase tùy chọn (chỉ dùng nếu người dùng nhập thủ công trong mục Khôi phục)
    cloudEndpoint: "",

    // Đường dẫn workspace dự phòng nếu dùng Firebase
    workspaceId: "cong-ty-cua-ban"
};
