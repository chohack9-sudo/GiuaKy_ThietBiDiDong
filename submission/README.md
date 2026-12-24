# Hồ sơ giữa kỳ TOEIC Reading

- `TOEIC_Reading_0000000000.docx` là Word 100 câu đã qua kiểm tra nhập liệu. `0000000000` là mã tạm.
- `Bao_cao_TOEIC_0000000000.docx` là báo cáo có thể chỉnh sửa. Báo cáo dùng bố cục tự soạn và có các ô điền minh chứng.
- `reading-v02.json` chứa dữ liệu được chuẩn hóa từ đề giảng viên cung cấp. Các bản Word được tạo từ dữ liệu này và `bao-cao.md`.
- `figma/` tạo các frame có thể chỉnh sửa cho hai luồng trên Figma Desktop.

## Cập nhật thông tin sinh viên

Chạy từ thư mục gốc rồi nộp hai file mang đúng mã sinh viên.

```sh
python3 scripts/reading_documents.py --student-id MA_SINH_VIEN --name "Họ và tên" --class-name "Lớp"
```

Đặt cùng mã trong `TOEIC_STUDENT_ID` ở `.env` để máy chủ kiểm tra tiền tố lúc nhập Word.

## Hai nhóm thiết kế trong một file Figma

1. Trong một file Figma Design trên Figma Desktop, chọn **Plugins → Development → Import plugin from manifest** rồi chọn `figma/manifest.json`. [Figma Help Center](https://help.figma.com/hc/en-us/articles/360042786733-Create-a-classic-plugin-for-development)
2. Trong file Figma cần dùng, chạy mục **Gộp giảng viên và học viên**. Plugin tạo hai nhóm, mỗi nhóm có ba màn hình.
3. Chọn từng nhóm và dùng **Copy link to selection** để lấy liên kết mở trực tiếp vào nhóm đó. [Figma Help Center](https://help.figma.com/hc/en-us/articles/35281350665623-Figma-MCP-collection-How-to-set-up-the-Figma-remote-MCP-server)
4. Word đã gắn link file chung ở từng mục. Khi có link từng nhóm, truyền thêm `--figma-teacher URL_GIANG_VIEN --figma-student URL_HOC_VIEN` vào lệnh tạo Word để thay bằng hai link trực tiếp.

## Kịch bản quay demo toàn màn hình

1. Mở website và đăng nhập bằng tài khoản giảng viên.
2. Nhập một bản Word sai định dạng. Chiếu lỗi và kiểm tra danh sách đề trước và sau.
3. Nhập bản hợp lệ. Mở bản nháp, xem câu của Part 5, 6, 7, đổi tên hoặc sửa một gợi ý rồi lưu.
4. Mở ứng dụng trên Android Emulator hoặc iOS Simulator. Đăng nhập bằng tài khoản sinh viên và cho thấy bản nháp chưa xuất hiện.
5. Xuất bản từ website, tải lại danh sách trong ứng dụng, bắt đầu làm bài rồi chọn, đổi và bỏ một đáp án. Mở lại bài để minh họa lưu tiến độ.
6. Nộp khi còn câu bỏ qua, xác nhận và mở giải thích ở màn kết quả. Quay thống kê trên website giảng viên sau khi có kết quả.
7. Thêm link video Drive, hai link Figma và link GitHub vào báo cáo.

## Đối chiếu tiêu chí chấm

| Mục | Minh chứng trong project | Việc cần xác minh khi nộp |
| --- | --- | --- |
| Word TOEIC · 1 điểm | 100 câu, 4 đáp án, gợi ý và thẻ hoán vị | Điền đúng MSSV |
| Thiết kế CSDL · 1 điểm | ERD và mô hình SQLModel | Chạy trên SQL Server để có minh chứng |
| Nhập Word và kích hoạt · 1,5 điểm | Website giảng viên | Quay cả trường hợp nhập sai và thành công |
| Chỉnh sửa · 0,5 điểm | Biên tập bản nháp theo Part | Quay thay đổi được lưu |
| Danh sách và thống kê · 1 điểm | App sinh viên và website giảng viên | Tạo ít nhất một lượt thi |
| Thi và thiết kế · 3 điểm | App Flutter, đếm giờ, lưu lựa chọn, bộ frame Figma | Hai link Figma và demo từ máy ảo |
| Kết quả · 1 điểm | Chấm đúng, sai, bỏ qua và xem giải thích | Quay kết quả sau khi nộp |
| Giao diện · 1 điểm | Website và app dùng chung bộ màu và phân cấp nội dung | Quay màn hình trên thiết bị phù hợp |
