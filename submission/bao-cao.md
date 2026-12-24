# BÁO CÁO GIỮA KỲ
## Phân tích và xây dựng ứng dụng thi TOEIC Reading

Sinh viên · [Họ và tên]
Mã số sinh viên · [MSSV]
Lớp · [Lớp]

## 1. Mục tiêu
Ứng dụng quản lý một đề Reading gồm 100 câu từ Reading v02.pdf. Part 5 gồm 30 câu độc lập, Part 6 gồm 16 câu điền chỗ trống và Part 7 gồm 54 câu đọc hiểu. Giảng viên chuẩn bị đề trên website. Sinh viên làm bài trên ứng dụng di động Flutter.

## 2. Chuẩn hóa nội dung Word
Mỗi thẻ có tiền tố mã sinh viên. TITLE khai báo tên đề, PART khai báo phần thi, PASSAGE chứa văn bản của nhóm câu. QUESTION chứa số và nội dung câu hỏi. A, B, C, D chứa lựa chọn. ANSWER và HINT cung cấp đáp án và gợi ý. SHUFFLE_QUESTIONS và SHUFFLE_OPTIONS bật hoặc tắt hoán vị. Các chỗ trống trong Part 6 mang số câu tương ứng, ví dụ [131].
Hệ thống kiểm tra toàn bộ tệp trước khi mở giao dịch ghi dữ liệu. Lỗi được hiển thị để giảng viên sửa và nhập lại. Tệp mẫu kèm theo chứa đáp án và gợi ý được giải từ đề PDF.

## 3. Phân tích và thiết kế cơ sở dữ liệu
Microsoft SQL Server lưu người dùng, đề thi, nhóm bài đọc, câu hỏi và lượt làm. Khóa ngoại liên kết đề với nhóm, nhóm với câu hỏi, và lượt làm với người dùng và đề. Một người học có tối đa một lượt cho mỗi đề.
ReadingExam lưu tên đề, trạng thái xuất bản và phiên bản chỉnh sửa. ReadingSection lưu Part, thứ tự và bài đọc. ReadingQuestion lưu số câu, nội dung, bốn lựa chọn, đáp án, gợi ý và cờ hoán vị. ReadingAttempt lưu hạn nộp, phiên bản ghi, thứ tự hiển thị và lựa chọn theo số câu. Mô hình và sơ đồ ERD nằm trong README.
Các lựa chọn và thứ tự hiển thị trong một lượt là ảnh chụp dữ liệu được lưu cùng lượt làm. Cập nhật đáp án kiểm tra phiên bản và hạn nộp để tránh ghi đè hoặc chấp nhận thao tác ngoài thời gian. Đề đã mở được khóa chỉnh sửa để bảo toàn bài làm và điểm.

## 4. Chức năng giảng viên
Đăng nhập bằng tài khoản giảng viên. Nhập file Word và xem thông báo nếu dữ liệu sai. Mở bản nháp, chọn Part để rà soát, chỉnh tên đề, đoạn đọc, câu hỏi, lựa chọn, đáp án và gợi ý. Lưu và xuất bản đề khi sẵn sàng. Màn thống kê hiển thị số lượt hoàn tất, điểm trung bình trên 100 và tối đa mười câu có nhiều lượt trả lời sai nhất.

## 5. Chức năng sinh viên
Đăng ký và đăng nhập để chọn đề đã mở. Ứng dụng hiển thị thời lượng và số câu trước khi bắt đầu. Máy chủ đặt hạn 75 phút. Ứng dụng hiển thị thời gian, trạng thái từng câu và cảnh báo ở năm phút cuối. Sinh viên được đổi hoặc bỏ chọn đáp án. Khi nộp, ứng dụng báo số câu chưa làm. Máy chủ khóa ghi theo hạn nộp và chấm từ dữ liệu đã lưu. Kết quả hiển thị số đúng, sai, bỏ qua và gợi ý cho từng câu.

## 6. Kịch bản kiểm thử
Nhập Word hợp lệ và kiểm tra đề mới xuất hiện ở bản nháp. Nhập Word bỏ thẻ ANSWER để xác nhận có lỗi và số lượng đề không tăng. Đổi tên đề, lưu và mở lại. Kiểm tra sinh viên chỉ thấy đề đã xuất bản. Chọn, đổi và bỏ đáp án, thoát ra danh sách, rồi mở lại để kiểm tra tiến độ. Nộp khi còn câu bỏ trống. So sánh số đúng, sai, bỏ qua với nội dung đã chọn, sau đó kiểm tra thống kê ở tài khoản giảng viên.
Kiểm tra hết giờ bằng cách rút ngắn hạn nộp trong dữ liệu kiểm thử. Hệ thống phải khóa lựa chọn và trả kết quả từ đáp án đã lưu.

## 7. Thiết kế giao diện
### 7.1. Giảng viên
Thiết kế giảng viên gồm danh sách và nhập Word, xem trước và xuất bản, và thống kê. Các màn hình sử dụng bố cục máy tính với khu vực nhập đề và danh sách bản nháp.
[FIGMA_GIANG_VIEN]

### 7.2. Học viên
Thiết kế học viên gồm danh sách đề đang mở, phòng thi có đồng hồ đếm ngược, và kết quả kèm giải thích. Các màn hình dùng bố cục điện thoại.
[FIGMA_HOC_VIEN]

## 8. Minh chứng nộp bài
[Kho GitHub đích · GiuaKy_ThietBiDiDong](https://github.com/chohack9-sudo/GiuaKy_ThietBiDiDong)
Video toàn màn hình · [Liên kết Google Drive]
