from datetime import date
from typing import Any, Dict, List, Tuple

from app.db import DEFAULT_COMPANY_ID, compute_contract_status, exec_batch, log_audit
from app.normalizer import normalize_date_value, normalize_employee_fields

# Danh sách nhân sự & hợp đồng gốc Công ty Cổ phần Đầu tư Ô tô Đông Nam (DN001 - DN067)
_RAW_MASTER_ROWS: List[Dict[str, Any]] = [
    {"code": "DN001", "full_name": "Nguyễn Thị Thu Chang", "gender": "Nữ", "dob": "32197.0", "address": "Dục Nội, Việt Hùng, Đông Anh, Hà Nội", "cccd": "001188024650", "cccd_date": "44402.0", "cccd_place": "Cục CS ĐKQL", "position": "Phụ trách kế toán", "base_salary": 5300000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN002", "full_name": "Chu Thị Thanh Tâm", "gender": "Nữ", "dob": "32779.0", "address": "Xuân Bách, Nội Bài, Hà Nội", "cccd": "001189022157", "position": "HCNS", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN003", "full_name": "Bùi Thị Mỹ Linh", "gender": "Nữ", "dob": "05/08/1988", "address": "Xóm 5, Nại Châu, Mê Linh, Hà Nội", "cccd": "212558653", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN004", "full_name": "Lưu Thị Thu Trang", "gender": "Nữ", "dob": "32025.0", "address": "Kim Nỗ, Đông Anh, Hà Nội", "cccd": "012422790", "cccd_date": "44305.0", "cccd_place": "CA Hà Nội", "position": "Nhân viên kế toán", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN005", "full_name": "Trần Thị Hoa Lan", "gender": "Nữ", "dob": "32498.0", "address": "Hương Gia, Phú Cường, Sóc Sơn, Hà Nội", "cccd": "001188022437", "cccd_date": "43623.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kế toán", "prob_salary": 7000000, "base_salary": 4730000, "c_tv": ("44690.0", "44750.0"), "c_1y": ("44563.0", "44927.0")},
    {"code": "DN006", "full_name": "Nguyễn Thị Huyền", "gender": "Nữ", "dob": "30426.0", "address": "Cảnh Hưng, Tiên Du, Bắc Ninh", "cccd": "027183000577", "cccd_date": "44317.0", "cccd_place": "Cục CSQL", "position": "HCNS", "prob_salary": 6000000, "base_salary": 5300000, "c_tv": ("44611.0", "44638.0"), "c_1y": ("44639.0", "45003.0")},
    {"code": "DN007", "full_name": "Hoàng Thị Hương Thi", "gender": "Nữ", "dob": "28712.0", "address": "TT Quang Minh, Mê Linh, Tp Hà Nội.", "cccd": "013693540", "cccd_date": "41714.0", "cccd_place": "Hà Nội", "position": "Tạp vụ", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN008", "full_name": "Nguyễn Văn Nữa", "gender": "Nam", "dob": "22693.0", "address": "Tổ dân phố số 7, TT Quang Minh, Mê Linh, Hà Nội", "cccd": "010979567", "cccd_date": "40611.0", "cccd_place": "CA Hà Nội", "position": "Bảo vệ", "base_salary": 4730000, "notes": "Không đóng BHXH xem lại", "c_1y": ("44562.0", "44926.0")},
    {"code": "DN009", "full_name": "Nguyễn Công Định", "gender": "Nam", "dob": "25297.0", "address": "Hương Gia, Phú Cường, Sóc Sơn, Hà Nội", "cccd": "012246689", "cccd_date": "40810.0", "cccd_place": "CA Hà Nội", "position": "Bảo vệ", "base_salary": 4730000, "notes": "Không đóng BHXH xem lại", "c_1y": ("44562.0", "44926.0")},
    {"code": "DN010", "full_name": "Nguyễn Thị Phượng", "gender": "Nữ", "dob": "30545.0", "address": "Thất Hùng, Kinh Môn, Hải Dương", "cccd": "030183015788", "cccd_date": "44557.0", "cccd_place": "Cục CS ĐKQL", "position": "Nhân viên Hành chính - Kế toán", "base_salary": 4730000, "notes": "Tháng 1 không BHXH", "c_1y": ("44562.0", "44926.0")},
    {"code": "DN011", "full_name": "Lại Minh Công", "gender": "Nam", "dob": "22987.0", "address": "Số 10, Ngô Sỹ Liên, Nam Định", "cccd": "161371360", "cccd_date": "41753.0", "cccd_place": "CA Nam Định", "position": "Kho", "base_salary": 4730000, "notes": "Không đóng BHXH xem lại", "c_1y": ("44652.0", "45016.0")},
    {"code": "DN012", "full_name": "Nguyễn Thị Hồng", "gender": "Nữ", "dob": "23256.0", "address": "Vĩnh Hồng, Bình Giang, Hải Dương", "cccd": "142774040", "cccd_date": "40980.0", "cccd_place": "CA Hải Dương", "position": "Bếp", "base_salary": 4730000, "notes": "Không đóng BHXH xem lại", "c_1y": ("44652.0", "45016.0")},
    {"code": "DN013", "full_name": "Lê Văn Phú", "gender": "Nam", "dob": "32365.0", "address": "Hải Sơn, Hải Hậu, Nam Định", "cccd": "036089000884", "cccd_date": "42324.0", "cccd_place": "Cục CS ĐKQL", "position": "Phụ trách kinh doanh", "base_salary": 5300000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN014", "full_name": "Nguyễn Thị Mến", "gender": "Nữ", "dob": "28/01/1989", "address": "Tổ 7, Gia Trung, Quang Minh, Mê Linh, HN - Bãi Bằng, Phù Ninh, T.Phú Thọ", "cccd": "025189001286", "cccd_date": "03/10/2019", "cccd_place": "Phú Thọ", "position": "Phụ trách kinh doanh", "base_salary": 5300000, "notes": "CMND cũ: 131682961", "c_1y": ("44562.0", "44926.0")},
    {"code": "DN015", "full_name": "Nguyễn Quang Hiệp", "gender": "Nam", "dob": "31770.0", "address": "Tổ 8, Việt Hưng, Long Biên, Hà Nội", "cccd": "012619653", "cccd_date": "40540.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN016", "full_name": "Dương Thúy Vân", "gender": "Nữ", "dob": "34608.0", "address": "Do Hạ, Tiền Phong, Mê Linh, Hà Nội", "cccd": "026194001617", "cccd_date": "42919.0", "cccd_place": "Cục CS ĐKQL", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN017", "full_name": "Phùng Ngọc Luyện", "gender": "Nam", "dob": "35375.0", "address": "Hương Sơn, Lạng Giang, Bắc Giang", "cccd": "122247990", "cccd_date": "41702.0", "cccd_place": "CA Bắc Giang", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN018", "full_name": "Tống Văn Trung", "gender": "Nam", "dob": "34566.0", "address": "TT. Hậu Lộc, Hậu Lộc, Thanh Hóa - Đại Mạch, Đông Anh", "cccd": "174221645", "cccd_date": "40676.0", "cccd_place": "CA Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN019", "full_name": "Đinh Văn Kính", "gender": "Nam", "dob": "35645.0", "address": "Liêm Hải, Trực Ninh, Nam Định", "cccd": "163450743", "cccd_date": "42076.0", "cccd_place": "CA Nam Định", "position": "Nhân viên Marketing", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN020", "full_name": "Ngô Xuân Thắng", "gender": "Nam", "dob": "32816.0", "address": "Thôn Vệ, Nam Hồng, Đông Anh, Hà Nội", "cccd": "001089015202", "cccd_date": "42790.0", "cccd_place": "CA Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN021", "full_name": "Nguyễn Thị Thu Hà", "gender": "Nữ", "dob": "34769.0", "address": "Bắc Vọng, Bắc Phú, Sóc Sơn", "cccd": "013334700", "cccd_date": "41103.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN022", "full_name": "Phạm Thùy Linh", "gender": "Nữ", "dob": "34720.0", "address": "Xuân Lai, Yên Bình, Yên Bái", "cccd": "015195003660", "cccd_date": "44438.0", "cccd_place": "Yên Bái", "position": "Nhân viên Hành chính", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN023", "full_name": "Nguyễn Doãn Hiệp", "gender": "Nam", "dob": "36045.0", "address": "Tiên Dương, Đông Anh, Hà Nội", "cccd": "013637687", "cccd_date": "42149.0", "cccd_place": "CA Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN024", "full_name": "Dương Thị Thủy Chung", "gender": "Nữ", "dob": "35141.0", "address": "Thôn Đoài, Nam Hồng, Đông Anh, Hà Nội", "cccd": "184199961", "cccd_date": "41065.0", "cccd_place": "CA Hà Tĩnh", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_dt": ("44562.0", "44712.0"), "c_1y": ("44713.0", "45077.0")},
    {"code": "DN025", "full_name": "Nguyễn Đức Hưởng", "gender": "Nam", "dob": "33470.0", "address": "Mai Động, Mai Đình, Sóc Sơn, Hà Nội", "cccd": "001091014507", "cccd_date": "42655.0", "cccd_place": "Cục CS QLHC", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44742.0"), "c_tv": ("44743.0", "44804.0"), "c_1y": ("44805.0", "45169.0")},
    {"code": "DN026", "full_name": "Đồng Quốc Toản", "gender": "Nam", "dob": "32766.0", "address": "Kim Thành, Hải Phòng", "cccd": "030089007782", "position": "Nhân viên", "base_salary": 4730000},
    {"code": "DN027", "full_name": "Phùng Văn Huỳnh", "gender": "Nam", "dob": "36115.0", "address": "Tân Hưng, Chí Tâm, Khoái Châu, Hưng Yên", "cccd": "033098001678", "cccd_date": "42972.0", "cccd_place": "Cục trưởng cục cảnh sát", "position": "Nhân viên", "base_salary": 4730000},
    {"code": "DN028", "full_name": "Nguyễn Ngọc Điệp", "gender": "Nam", "dob": "31178.0", "address": "Môn Tự, Tân Dân, Sóc Sơn, Hà Nội", "cccd": "001085009324", "cccd_date": "42303.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44712.0"), "c_tv": ("44713.0", "44773.0"), "c_1y": ("44774.0", "45138.0")},
    {"code": "DN029", "full_name": "Đoàn Thị Hồng Minh", "gender": "Nữ", "dob": "32249.0", "address": "Thôn Đường 2, Mai Đình, Sóc Sơn, HN", "cccd": "013615142", "cccd_date": "41305.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44803.0")},
    {"code": "DN030", "full_name": "Đỗ Xuân Cường", "gender": "Nam", "dob": "30090.0", "address": "Thọ Xuân, Thanh Hóa - Tổ 15, Vĩnh Hưng, Hoàng Mai, Hà Nội", "cccd": "013489145", "cccd_date": "40875.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 5300000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN031", "full_name": "Vũ Ngọc Thanh", "gender": "Nam", "dob": "31263.0", "address": "Ninh Thắng, Hoa Lư, Ninh Bình", "cccd": "0370850001842", "cccd_date": "44570.0", "cccd_place": "Cục CS ĐKQL", "position": "Nhân viên kinh doanh", "base_salary": 5300000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN032", "full_name": "Nguyễn Văn Triệu", "gender": "Nam", "dob": "30049.0", "address": "Sơn Đồng, Tiên Phương, Chương Mỹ, Hà Nội", "cccd": "001082008557", "cccd_date": "42157.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN033", "full_name": "Vương Nam Thắng", "gender": "Nam", "dob": "26855.0", "address": "Tổ 15, Chiến Thắng, Xuân Mai, Chương Mỹ, Hà Nội", "cccd": "001073006942", "cccd_date": "42324.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44803.0")},
    {"code": "DN034", "full_name": "Trần Mỹ Hậu", "gender": "Nam", "dob": "32919.0", "address": "Thôn 2, Đồng Thủy, Nhân Thịnh, Lý Nhân, HN", "cccd": "035090001344", "cccd_date": "43815.0", "cccd_place": "Cục CS", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN035", "full_name": "Trần Thị Thanh", "gender": "Nữ", "dob": "34919.0", "address": "Tiến Phối, Thanh Bình, Chương Mỹ, Hà Nội", "cccd": "001195016555", "cccd_date": "43921.0", "cccd_place": "Cục CS", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN036", "full_name": "Đỗ Xuân Cường", "gender": "Nam", "dob": "34561.0", "address": "Thọ Xuân, Thanh Hóa, Tổ 15, Vĩnh Hưng, Hoàng Mai, Hà Nội", "cccd": "013489145", "cccd_date": "40875.0", "cccd_place": "Hà Nội", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN038", "full_name": "Nguyễn Thị Liên", "gender": "Nữ", "dob": "36525.0", "address": "Thôn Giữa, Tốt Động, Chương Mỹ, Hà Nội", "cccd": "001199011716", "cccd_date": "44387.0", "cccd_place": "Cục CSQL", "position": "Nhân viên", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44681.0"), "c_tv": ("44682.0", "44742.0"), "c_1y": ("44743.0", "45107.0")},
    {"code": "DN039", "full_name": "Nguyễn Văn Hùng", "gender": "Nam", "dob": "32643.0", "address": "Việt Hưng, Văn Lâm, Hưng Yên", "cccd": "033089005668", "cccd_date": "44325.0", "cccd_place": "Cục CS QLHC", "position": "Giám đốc chi nhánh", "base_salary": 5300000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN040", "full_name": "Phạm Văn Khiên", "gender": "Nam", "dob": "34466.0", "address": "Bình Cách, Bình Giang, Hải Dương", "cccd": "030094010287", "cccd_date": "44454.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_dt": ("44562.0", "44681.0"), "c_1y": ("44682.0", "45046.0")},
    {"code": "DN041", "full_name": "Nguyễn Đình Duy", "gender": "Nam", "dob": "35891.0", "address": "Số 21/23 Ngọc Uyên, Khu 14, TP Hải Dương, Hải Dương", "cccd": "142952748", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN042", "full_name": "Nguyễn Thị Tuyết", "gender": "Nữ", "dob": "30870.0", "address": "Bình Phiên, Ngọc Liên, Cẩm Giàng, Hải Dương", "cccd": "038184042038", "cccd_date": "44420.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN043", "full_name": "Phạm Trung Hiếu", "gender": "Nam", "dob": "36421.0", "address": "Hồng Phong, Ninh Giang, Hải Dương", "cccd": "030099006289", "cccd_date": "43972.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_tv": ("44593.0", "44621.0")},
    {"code": "DN044", "full_name": "Hà Văn Quỳnh", "gender": "Nam", "dob": "30478.0", "address": "Lương Điền, Cẩm Giàng, Hải Dương", "cccd": "148153922", "cccd_date": "39332.0", "cccd_place": "Hải Dương", "position": "Nhân viên", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44682.0")},
    {"code": "DN045", "full_name": "Đỗ Văn Linh", "gender": "Nam", "dob": "34333.0", "address": "Đức Lý, Lý Nhân, Hà Nam", "cccd": "168390513", "cccd_date": "39729.0", "cccd_place": "CA Hải Dương", "position": "Phó giám đốc KD", "prob_salary": 9000000, "base_salary": 9000000, "c_dt": ("44562.0", "44773.0"), "c_tv": ("44774.0", "44834.0")},
    {"code": "DN046", "full_name": "Lê Thế Huy", "gender": "Nam", "dob": "35856.0", "address": "Bình Minh, Tĩnh Gia, Thanh Hóa", "cccd": "038098009976", "cccd_date": "43620.0", "cccd_place": "Thanh Hóa", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_dt": ("44593.0", "44804.0"), "c_1y": ("44805.0", "45169.0")},
    {"code": "DN047", "full_name": "Nguyễn Xuân Nam", "gender": "Nam", "dob": "37595.0", "address": "Khu 11, Phú Lộc, Phù Ninh, Phú Thọ", "cccd": "025202011984", "cccd_date": "44379.0", "cccd_place": "Phú Thọ", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44621.0", "44742.0")},
    {"code": "DN048", "full_name": "Vũ Đình Hải", "gender": "Nam", "dob": "33012.0", "address": "Thiệu Quang, Thiệu Hóa, Thanh Hóa", "cccd": "173786783", "cccd_date": "40637.0", "cccd_place": "Thanh Hóa", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44621.0", "44926.0")},
    {"code": "DN049", "full_name": "Trịnh Xuân Tùng", "gender": "Nam", "address": "Khu 10, Tử Đà, Phù Ninh, Phú Thọ", "cccd": "132438954", "cccd_date": "43003.0", "cccd_place": "Phú Thọ", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44621.0", "44804.0"), "c_tv": ("44805.0", "44865.0")},
    {"code": "DN050", "full_name": "Trần Mạnh Linh", "gender": "Nam", "position": "Nhân viên kinh doanh", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44743.0", "44926.0")},
    {"code": "DN051", "full_name": "Nguyễn Trường Sơn", "gender": "Nam", "dob": "31793.0", "address": "Thôn 2, Thạch Đà, Mê Linh, Hà Nội", "cccd": "001087006385", "cccd_date": "42151.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_dt": ("44774.0", "2022-11-30"), "c_1y": ("44896.0", "45260.0")},
    {"code": "DN052", "full_name": "Trần Trung Long", "gender": "Nam", "dob": "36874.0", "address": "Tiền Phong, Mê Linh, Hà Nội", "cccd": "001200034337", "cccd_date": "44301.0", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "base_salary": 4730000, "c_dt": ("44774.0", "44926.0")},
    {"code": "DN053", "full_name": "Trần Hữu Trọng", "gender": "Nam", "dob": "32817.0", "address": "Xóm 5, Xã Hải Phương, Huyện Hải Hậu, Tỉnh Nam Định", "cccd": "036089008773", "cccd_date": "07/05/2023", "cccd_place": "Cục CSQL", "position": "Nhân viên kinh doanh", "prob_salary": 5300000, "base_salary": 5300000, "c_tv": ("44866.0", "44926.0"), "c_1y": ("45017.0", "45382.0")},
    {"code": "DN054", "full_name": "Nguyễn Văn Tiệp", "gender": "Nam", "dob": "30534.0", "address": "Lý Hải, Phú Xuân, Bình Xuyên, T.Vĩnh Phúc", "cccd": "026083003615", "cccd_date": "41332.0", "cccd_place": "Cục CS ĐKQL", "position": "Kỹ thuật", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN055", "full_name": "Nguyễn Triết Học", "gender": "Nam", "dob": "27068.0", "address": "Thạch Lỗi, Thanh Xuân, Sóc Sơn, Hà Nội", "cccd": "012044392", "cccd_date": "38112.0", "cccd_place": "CA Hà Nội", "position": "Lái xe", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN056", "full_name": "Lê Anh Tùng", "gender": "Nam", "dob": "30737.0", "address": "Dược Thượng, Sóc Sơn, Hà Nội", "cccd": "038084012112", "position": "Nhân viên", "base_salary": 4730000, "c_1y": ("44562.0", "44926.0")},
    {"code": "DN058", "full_name": "Chu Quang Thùy", "gender": "Nam", "dob": "30941.0", "address": "Quán Mỹ, Tân Dân, Sóc Sơn, Hà Nội", "cccd": "001084007665", "position": "Kỹ thuật", "base_salary": 4730000, "c_dt": ("44562.0", "2022-11-30"), "c_1y": ("44896.0", "45260.0")},
    {"code": "DN059", "full_name": "Nguyễn Huy Phong", "gender": "Nam", "dob": "25885.0", "address": "Phù Mã, Phù Linh, Sóc Sơn, Hà Nội", "cccd": "93030709", "cccd_date": "15/01/2018", "position": "Nhân viên", "prob_salary": 4730000, "base_salary": 4730000, "c_dt": ("44562.0", "44681.0")},
    {"code": "DN060", "full_name": "Lê Thanh Toàn", "gender": "Nam", "dob": "30423.0", "address": "Yên Thượng, An Hòa, Tam Dương, Vĩnh Phúc", "cccd": "026083003944", "cccd_date": "43588.0", "cccd_place": "Cục Cảnh sát", "position": "Kỹ thuật", "base_salary": 4730000, "c_1y": ("44652.0", "45016.0")},
    {"code": "DN061", "full_name": "Lê Văn Kim", "gender": "Nam", "dob": "20501.0", "address": "Tổ dân phố số 5, TT Chi Đông, Mê Linh, Hà Nội", "cccd": "001056003771", "cccd_date": "44305.0", "cccd_place": "Cục Cảnh sát", "position": "Nhân viên", "base_salary": 4730000},
    {"code": "DN062", "full_name": "Lê Văn Gương", "gender": "Nam", "dob": "27672.0", "address": "Tổ 7, TT Quang Minh, Mê Linh, Hà Nội", "cccd": "001075029735", "cccd_date": "44305.0", "cccd_place": "Cục Cảnh sát", "position": "Bảo vệ", "base_salary": 4730000, "c_1y": ("45444.0", "45808.0")},
    {"code": "DN063", "full_name": "Nguyễn Thị Thanh Thúy", "gender": "Nữ", "dob": "27711.0", "address": "Tự Khoát, Thanh Trì, Hà Nội", "cccd": "037175012304", "position": "Phó giám đốc KD", "base_salary": 9000000, "c_1y": ("44986.0", "45351.0")},
    {"code": "DN064", "full_name": "Hoàng Thị Thanh Huyền", "gender": "Nữ", "dob": "27785.0", "address": "Tổ 23, Định Công, Thành Phố Hà Nội", "cccd": "036176019750", "position": "Phó giám đốc KD", "base_salary": 9000000, "c_1y": ("45017.0", "45382.0")},
    {"code": "DN065", "full_name": "Vũ Văn Tuyên", "gender": "Nam", "dob": "33355.0", "address": "Xã Nam Ninh, Ninh Bình", "cccd": "036081017164", "position": "Nhân viên", "base_salary": 4730000},
    {"code": "DN066", "full_name": "Nguyễn Văn Tỉnh", "gender": "Nam", "dob": "32066.0", "address": "Thôn Bồng Mạc, Xã Liên Mạc, Huyện Mê Linh, TP. Hà Nội", "cccd": "001087041988", "cccd_date": "06/03/2024", "cccd_place": "Cục Cảnh sát", "position": "Kỹ thuật", "base_salary": 4730000, "c_1y": ("45047.0", "45412.0")},
    {"code": "DN067", "full_name": "Trần Phào", "gender": "Nam", "dob": "27934.0", "address": "Giáp Thượng 2, Hương Văn, Hương Trà, TT Huế", "cccd": "046076014303", "cccd_date": "44781.0", "cccd_place": "Cục Cảnh sát", "position": "Kỹ thuật", "base_salary": 4730000, "c_1y": ("45108.0", "45473.0")},
]


def _infer_dept(pos: str, addr: str) -> str:
    pl = (pos or "").lower()
    al = (addr or "").lower()
    if "kế toán" in pl:
        return "Phòng Kế toán"
    if "hcns" in pl or "hành chính" in pl:
        return "Phòng HCNS"
    if "marketing" in pl:
        return "Phòng Marketing"
    if "phó giám đốc" in pl:
        return "Ban Giám đốc"
    if "kỹ thuật" in pl or "lái xe" in pl or "bảo vệ" in pl or "tạp vụ" in pl or "bếp" in pl or "kho" in pl:
        return "CN Mê Linh"
    if "thanh trì" in al:
        return "CN Thanh Trì"
    if "chương mỹ" in al:
        return "CN Chương Mỹ"
    if "nam định" in al:
        return "CN Nam Định"
    return "CN Mê Linh"


def import_dong_nam_master(
    conn: Any,
    update_existing: bool = True,
    company_id: int = DEFAULT_COMPANY_ID,
) -> Dict[str, int]:
    """Import/upsert Auto Đông Nam master roster (DN001-DN067) and their contracts."""
    cid = int(company_id)
    existing_emps = {
        str(r["code"]).strip().upper(): dict(r)
        for r in conn.execute("SELECT * FROM employees WHERE company_id=?", (cid,)).fetchall()
    }
    existing_contracts = {
        str(r["contract_no"]).strip().upper(): dict(r)
        for r in conn.execute("SELECT * FROM contracts WHERE company_id=?", (cid,)).fetchall()
    }

    emp_created = 0
    emp_updated = 0
    emp_stmts: List[Tuple[str, tuple]] = []

    for row in _RAW_MASTER_ROWS:
        code = row["code"]
        dept = _infer_dept(row.get("position", ""), row.get("address", ""))
        norm = normalize_employee_fields({
            "full_name": row["full_name"],
            "gender": row.get("gender", "Nam"),
            "dob": row.get("dob", ""),
            "cccd": row.get("cccd", ""),
            "cccd_date": row.get("cccd_date", ""),
            "cccd_place": row.get("cccd_place", "") or "Cục Cảnh sát QLHC về TTXH",
            "address": row.get("address", ""),
            "department": dept,
            "position": row.get("position", "Nhân viên"),
            "notes": row.get("notes", ""),
        })

        join_candidates = []
        for k in ("c_dt", "c_tv", "c_1y"):
            if row.get(k) and row[k][0]:
                join_candidates.append(normalize_date_value(row[k][0]))
        join_date = min(join_candidates) if join_candidates else date.today().isoformat()
        base_sal = int(row.get("base_salary") or row.get("prob_salary") or 4730000)

        ex = existing_emps.get(code.upper())
        if ex:
            if update_existing:
                emp_stmts.append((
                    """
                    UPDATE employees SET
                        full_name=?, gender=?, dob=?, cccd=?, cccd_date=?, cccd_place=?,
                        address=?, department=?, position=?, join_date=?, base_salary=?, notes=?
                    WHERE id=? AND company_id=?
                    """,
                    (
                        norm["full_name"], norm["gender"], norm["dob"] or ex["dob"],
                        row.get("cccd", "") or ex["cccd"],
                        norm["cccd_date"] or ex["cccd_date"],
                        norm["cccd_place"] or ex["cccd_place"],
                        norm["address"] or ex["address"],
                        norm["department"], norm["position"],
                        join_date or ex["join_date"], base_sal,
                        norm.get("notes", "") or ex["notes"], ex["id"], cid,
                    ),
                ))
                emp_updated += 1
        else:
            emp_stmts.append((
                """
                INSERT INTO employees (
                    company_id, code, full_name, gender, dob, cccd, cccd_date, cccd_place,
                    address, department, position, join_date, status, base_salary, allowance, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Đang làm việc', ?, 1500000, ?)
                """,
                (
                    cid, code, norm["full_name"], norm["gender"], norm["dob"],
                    row.get("cccd", ""), norm["cccd_date"], norm["cccd_place"],
                    norm["address"], norm["department"], norm["position"],
                    join_date, base_sal, norm.get("notes", ""),
                ),
            ))
            emp_created += 1

    if emp_stmts:
        exec_batch(conn, emp_stmts)

    emp_id_by_code = {
        str(r["code"]).strip().upper(): r["id"]
        for r in conn.execute("SELECT id, code FROM employees WHERE company_id=?", (cid,)).fetchall()
    }
    con_created = 0
    con_stmts: List[Tuple[str, tuple]] = []

    for row in _RAW_MASTER_ROWS:
        emp_id = emp_id_by_code.get(row["code"].upper())
        if not emp_id:
            continue
        specs = [
            ("c_dt", "Đào tạo nghề", "HĐĐT", int(row.get("prob_salary") or row.get("base_salary") or 4730000)),
            ("c_tv", "Thử việc", "HĐTV", int(row.get("prob_salary") or row.get("base_salary") or 4730000)),
            ("c_1y", "XĐTH 1 năm", "HĐLĐ", int(row.get("base_salary") or 4730000)),
        ]
        for key, ctype, suffix, sal in specs:
            span = row.get(key)
            if not span:
                continue
            s_date = normalize_date_value(span[0])
            e_date = normalize_date_value(span[1])
            if not s_date:
                continue
            cno = f"{row['code']}/{suffix}"
            if cno.upper() in existing_contracts:
                continue
            st = compute_contract_status(e_date, "Đang hiệu lực")
            con_stmts.append((
                """
                INSERT INTO contracts (company_id, contract_no, employee_id, contract_type, signed_date, start_date, end_date, salary, status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Nạp từ danh sách gốc Auto Đông Nam')
                """,
                (cid, cno, emp_id, ctype, s_date, s_date, e_date, sal, st),
            ))
            existing_contracts[cno.upper()] = {"contract_no": cno}
            con_created += 1

    if con_stmts:
        exec_batch(conn, con_stmts)

    log_audit(
        conn,
        "admin",
        "import_dong_nam_master",
        "system",
        "",
        f"emp_created={emp_created}, emp_updated={emp_updated}, contracts_created={con_created}",
        company_id=cid,
    )
    conn.commit()
    return {
        "employees_created": emp_created,
        "employees_updated": emp_updated,
        "contracts_created": con_created,
    }
