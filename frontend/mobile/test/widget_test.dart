import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/widgets.dart';
import 'package:reading_studio/main.dart';

void main() {
  testWidgets('Student can open registration from login', (tester) async {
    await tester.pumpWidget(const ReadingApp());
    expect(find.text('TOEIC Reading'), findsOneWidget);
    await tester.tap(find.text('Tạo tài khoản'));
    await tester.pump();
    expect(find.text('Đăng ký sinh viên'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
