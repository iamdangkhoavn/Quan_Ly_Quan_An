# Hệ thống quản lý quán ăn – bản nâng cấp

## 1. Cài đặt
Mở Terminal/CMD tại thư mục dự án và chạy:

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

## 2. Chạy chương trình

```bash
streamlit run app.py
```

## 3. Tài khoản mặc định lần đầu
- Tên đăng nhập: `admin`
- Mật khẩu: `admin123`

**Lưu ý:** Đăng nhập xong, vào tab **Đổi mật khẩu** để đổi mật khẩu mặc định ngay.

## 4. Chức năng
### Khách hàng
- Xem thực đơn theo danh mục, tìm kiếm món.
- Xem ảnh, mô tả và giá món ăn.
- Chọn số lượng, giỏ hàng, tính tổng tiền.
- Đặt món, nhập thông tin, phương thức thanh toán và ghi chú.
- Tra cứu đơn bằng mã đơn + số điện thoại.
- Yêu cầu hủy đơn khi đơn còn ở trạng thái Chờ xử lý.

### Chủ quán / Nhân viên
- Đăng nhập, đăng xuất, đổi mật khẩu.
- Quản lý đơn hàng, lọc theo trạng thái và ngày.
- Cập nhật trạng thái đơn và trạng thái thanh toán.
- Thêm/sửa/ẩn món ăn, cập nhật giá, mô tả và ảnh.
- Thống kê doanh thu, món bán chạy, tải CSV.
- Chủ quán tạo tài khoản nhân viên/chủ quán và khóa/mở tài khoản.

## 5. Hình ảnh món ăn
- Một số món có ảnh minh họa từ Unsplash.
- Chủ quán có thể nhập URL ảnh hoặc tải ảnh JPG/PNG/WEBP lên.
- Ảnh tải lên được lưu trong thư mục `uploads`.

## 6. Cơ sở dữ liệu
Ứng dụng tự tạo `quan_an.db` khi chạy. Nếu đang có database cũ, chương trình bổ sung các cột mới bằng migration, không chủ động xóa dữ liệu cũ.

## 7. Lưu ý khi triển khai
Đây là bản đồ án/demo. Trước khi đưa lên Internet cần bổ sung HTTPS, quản lý bí mật cấu hình, giới hạn đăng nhập sai, sao lưu database và kiểm thử phân quyền.
