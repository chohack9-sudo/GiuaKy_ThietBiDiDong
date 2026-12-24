# Reading Studio cho sinh viên

Ứng dụng Flutter dùng API của FastAPI. Từ thư mục này, chạy `flutter pub get` rồi dùng một trong hai lệnh sau với máy ảo đã mở.

```sh
flutter run --dart-define=API_URL=http://10.0.2.2:8000
flutter run --dart-define=API_URL=http://localhost:8000
```

Dòng đầu dành cho Android Emulator và dòng sau dành cho iOS Simulator. Tài khoản được tạo bằng chức năng đăng ký sinh viên. Lựa chọn của từng lượt thi được lưu thông qua API.

[Xem cách khởi tạo SQL Server và FastAPI](../../README.md).
