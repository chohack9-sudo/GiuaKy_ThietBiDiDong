import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:material_ui/material_ui.dart';

const server = String.fromEnvironment(
  'API_URL',
  defaultValue: 'http://10.0.2.2:8000',
);

typedef Json = Map<String, dynamic>;

void main() => runApp(const ReadingApp());

class ReadingApp extends StatelessWidget {
  const ReadingApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Reading Studio',
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff185748)),
      scaffoldBackgroundColor: const Color(0xfff4f4ed),
      inputDecorationTheme: const InputDecorationTheme(
        border: OutlineInputBorder(),
      ),
    ),
    home: const StudentScreen(),
  );
}

class ApiException implements Exception {
  const ApiException(this.status, this.message);
  final int status;
  final String message;

  @override
  String toString() => message;
}

class ReadingApi {
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 10);
  String? token;

  Future<dynamic> request(
    String path, {
    String method = 'GET',
    Json? data,
    bool form = false,
  }) async {
    final uri = Uri.parse('$server/api/v1$path');
    final req = await client.openUrl(method, uri);
    if (token != null) {
      req.headers.set(HttpHeaders.authorizationHeader, 'Bearer $token');
    }
    if (data != null) {
      req.headers.contentType = form
          ? ContentType(
              'application',
              'x-www-form-urlencoded',
              charset: 'utf-8',
            )
          : ContentType.json;
      req.write(form ? Uri(queryParameters: data).query : jsonEncode(data));
    }
    final res = await req.close().timeout(const Duration(seconds: 15));
    final body = jsonDecode(
      await res
          .transform(utf8.decoder)
          .join()
          .timeout(const Duration(seconds: 15)),
    );
    if (res.statusCode >= 400) {
      final detail = (body as Json)['detail'];
      throw ApiException(
        res.statusCode,
        detail is String ? detail : 'Kiểm tra lại dữ liệu đã nhập.',
      );
    }
    return body;
  }
}

class StudentScreen extends StatefulWidget {
  const StudentScreen({super.key});

  @override
  State<StudentScreen> createState() => _StudentScreenState();
}

class _StudentScreenState extends State<StudentScreen> {
  final api = ReadingApi();
  final email = TextEditingController();
  final password = TextEditingController();
  late final Timer timer;
  DateTime? deadline;
  DateTime retryAt = DateTime.fromMillisecondsSinceEpoch(0);
  bool busy = false;
  bool register = false;
  String? error;
  List<Json> exams = [];
  Json? attempt;
  int position = 0;

  @override
  void initState() {
    super.initState();
    timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (attempt == null || attempt!['result'] != null) return;
      setState(() {});
      if (seconds == 0 && !busy && DateTime.now().isAfter(retryAt)) {
        retryAt = DateTime.now().add(const Duration(seconds: 5));
        unawaited(run(submit));
      }
    });
  }

  @override
  void dispose() {
    timer.cancel();
    api.client.close(force: true);
    email.dispose();
    password.dispose();
    super.dispose();
  }

  int get seconds => deadline == null
      ? 0
      : ((deadline!.difference(DateTime.now()).inMilliseconds + 999) ~/ 1000)
            .clamp(0, 4500);
  String get time =>
      '${(seconds ~/ 60).toString().padLeft(2, '0')}:${(seconds % 60).toString().padLeft(2, '0')}';

  Future<void> run(Future<void> Function() operation) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await operation();
    } on ApiException catch (e) {
      error = e.message;
    } on Exception {
      error = 'Kết nối máy chủ thất bại. Hãy thử lại.';
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> login() async {
    final address = email.text.trim();
    if (!address.contains('@') || password.text.length < 8) {
      throw const ApiException(
        422,
        'Nhập email và mật khẩu tối thiểu 8 ký tự.',
      );
    }
    if (register) {
      await api.request(
        '/users/signup',
        method: 'POST',
        data: {'email': address, 'password': password.text},
      );
      register = false;
    }
    final session = await api.request(
      '/login/access-token',
      method: 'POST',
      form: true,
      data: {'username': address, 'password': password.text},
    ) as Json;
    api.token = session['access_token'] as String;
    try {
      final user = await api.request('/users/me') as Json;
      if (user['is_superuser'] == true) {
        throw const ApiException(
          403,
          'Dùng tài khoản sinh viên trên ứng dụng này.',
        );
      }
      await loadExams();
      password.clear();
    } catch (_) {
      api.token = null;
      rethrow;
    }
  }

  Future<void> loadExams() async {
    exams = (await api.request('/reading/exams') as List).cast<Json>();
    attempt = null;
  }

  void open(Json data) {
    attempt = data;
    deadline = DateTime.now().add(Duration(seconds: data['remaining'] as int));
  }

  Future<void> start(Json exam) async {
    position = 0;
    open(
      await api.request('/reading/exams/${exam['id']}/attempt', method: 'POST')
          as Json,
    );
  }

  Future<void> choose(int number, String? value) async {
    if (seconds == 0 || attempt!['result'] != null) return;
    final id = attempt!['id'];
    try {
      attempt!.addAll(
        await api.request(
          '/reading/attempts/$id/answer',
          method: 'PUT',
          data: {
            'number': number,
            'choice': value,
            'revision': attempt!['revision'],
          },
        ) as Json,
      );
    } on ApiException catch (e) {
      if (e.status != 409) rethrow;
      open(await api.request('/reading/attempts/$id') as Json);
      if (attempt!['result'] == null) rethrow;
    }
  }

  Future<void> submit() async {
    if (attempt == null || attempt!['result'] != null) return;
    open(
      await api.request(
        '/reading/attempts/${attempt!['id']}/submit',
        method: 'POST',
      ) as Json,
    );
  }

  Future<void> confirm(int skipped) async {
    final agreed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Xác nhận nộp bài'),
        content: Text(
          skipped == 0
              ? 'Bạn đã trả lời tất cả các câu.'
              : 'Còn $skipped câu chưa trả lời.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Làm tiếp'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Nộp bài'),
          ),
        ],
      ),
    );
    if (agreed == true && mounted) await run(submit);
  }

  @override
  Widget build(BuildContext context) {
    final loggedIn = api.token != null;
    final timing = attempt != null && attempt!['result'] == null;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Reading Studio'),
        foregroundColor: Colors.white,
        backgroundColor: const Color(0xff132e2c),
        leading: attempt == null
            ? null
            : IconButton(
                onPressed: busy ? null : () => run(loadExams),
                tooltip: 'Danh sách đề',
                icon: const Icon(Icons.arrow_back),
              ),
        actions: [
          if (timing)
            Semantics(
              label: seconds <= 300 ? 'Sắp hết giờ' : 'Thời gian còn lại',
              child: Text(
                time,
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: seconds <= 300
                      ? const Color(0xffffd492)
                      : Colors.white,
                ),
              ),
            ),
          if (loggedIn)
            IconButton(
              tooltip: 'Đăng xuất',
              onPressed: busy
                  ? null
                  : () => setState(() {
                      api.token = null;
                      attempt = null;
                      exams = [];
                      error = null;
                    }),
              icon: const Icon(Icons.logout),
            ),
        ],
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (busy) const LinearProgressIndicator(),
            if (error != null)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Text(
                  error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ),
            if (!loggedIn)
              ...loginFields()
            else if (attempt == null)
              ...examList()
            else
              ...room(),
          ],
        ),
      ),
    );
  }

  Widget banner(String title, String subtitle) => Card(
    color: const Color(0xff132e2c),
    child: Padding(
      padding: const EdgeInsets.all(22),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 25,
              color: Colors.white,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 5),
          Text(subtitle, style: const TextStyle(color: Color(0xffd7e99f))),
        ],
      ),
    ),
  );

  List<Widget> loginFields() => [
    banner(register ? 'Đăng ký sinh viên' : 'TOEIC Reading', 'Part 5, 6 và 7'),
    const SizedBox(height: 16),
    TextField(
      controller: email,
      keyboardType: TextInputType.emailAddress,
      decoration: const InputDecoration(labelText: 'Email'),
    ),
    const SizedBox(height: 12),
    TextField(
      controller: password,
      obscureText: true,
      decoration: const InputDecoration(labelText: 'Mật khẩu'),
    ),
    const SizedBox(height: 12),
    FilledButton(
      onPressed: busy ? null : () => run(login),
      child: Text(register ? 'Đăng ký' : 'Đăng nhập'),
    ),
    TextButton(
      onPressed: busy
          ? null
          : () => setState(() {
              register = !register;
              error = null;
            }),
      child: Text(register ? 'Quay lại đăng nhập' : 'Tạo tài khoản'),
    ),
  ];

  List<Widget> examList() => [
    banner('Đề đang mở', 'Chọn đề để bắt đầu hoặc tiếp tục làm bài.'),
    if (exams.isEmpty) const ListTile(title: Text('Chưa có đề thi.')),
    for (final exam in exams)
      Card(
        child: ListTile(
          title: Text(exam['title'] as String),
          subtitle: Text(
            '${exam['duration']} phút · ${exam['question_count']} câu',
          ),
          trailing: TextButton(
            onPressed: busy ? null : () => run(() => start(exam)),
            child: Text(switch (exam['status']) {
              'completed' => 'Kết quả',
              'in_progress' => 'Làm tiếp',
              _ => 'Bắt đầu',
            }),
          ),
        ),
      ),
  ];

  List<Widget> room() {
    final data = attempt!;
    final result = data['result'] as Json?;
    final answers = data['answers'] as Json;
    final items = [
      for (final section in (data['sections'] as List).cast<Json>())
        for (final q in (section['questions'] as List).cast<Json>())
          (section: section, question: q),
    ];
    final item = items[position];
    final q = item.question;
    final part = item.section['part'];
    final number = q['number'] as int;
    final selected = answers['$number'];
    final options = (q['options'] as List).cast<Json>();
    final correct = options.indexWhere(
      (option) => option['id'] == q['correct'],
    );
    final passage = item.section['passage'] as String?;
    const letters = ['A', 'B', 'C', 'D'];
    return [
      if (result != null)
        banner(
          '${result['correct']} / ${items.length} câu đúng',
          "${result['wrong']} sai · ${result['skipped']} bỏ qua",
        )
      else
        Wrap(
          spacing: 16,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Text('${answers.length}/${items.length} đã trả lời'),
            FilledButton(
              onPressed: busy
                  ? null
                  : () => confirm(items.length - answers.length),
              child: const Text('Nộp bài'),
            ),
          ],
        ),
      if (passage != null)
        Card(
          child: ExpansionTile(
            key: ValueKey(passage),
            initiallyExpanded: true,
            title: Text('Bài đọc · Part $part'),
            childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
            children: [SelectableText(passage)],
          ),
        ),
      ListTile(
        title: Text('Part $part · Câu ${part == 6 ? number : position + 1}'),
        subtitle: part == 6 ? null : Text(q['prompt'] as String),
      ),
      for (var i = 0; i < options.length; i++)
        Card(
          child: ListTile(
            selected: selected == options[i]['id'],
            leading: CircleAvatar(child: Text(letters[i])),
            title: Text(options[i]['text'] as String),
            onTap: busy || seconds == 0 || result != null
                ? null
                : () => run(
                    () => choose(
                      number,
                      selected == options[i]['id']
                          ? null
                          : options[i]['id'] as String,
                    ),
                  ),
          ),
        ),
      if (result != null)
        Card(
          child: ListTile(
            title: Text(
              correct < 0 ? 'Giải thích' : 'Đáp án ${letters[correct]}',
            ),
            subtitle: Text(q['hint'] as String),
          ),
        ),
      if (selected != null && result == null)
        TextButton(
          onPressed: busy || seconds == 0
              ? null
              : () => run(() => choose(number, null)),
          child: const Text('Bỏ lựa chọn'),
        ),
      Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          OutlinedButton(
            onPressed: position == 0 ? null : () => setState(() => position--),
            child: const Text('Câu trước'),
          ),
          OutlinedButton(
            onPressed: position == items.length - 1
                ? null
                : () => setState(() => position++),
            child: const Text('Câu tiếp'),
          ),
        ],
      ),
      ExpansionTile(
        title: const Text('Danh sách câu'),
        children: [
          Wrap(
            spacing: 6,
            runSpacing: 3,
            children: [
              for (var i = 0; i < items.length; i++)
                ChoiceChip(
                  label: Text('${i + 1}'),
                  selected: i == position,
                  avatar: answers.containsKey('${items[i].question['number']}')
                      ? const Icon(Icons.check, size: 14)
                      : null,
                  onSelected: (_) => setState(() => position = i),
                ),
            ],
          ),
        ],
      ),
    ];
  }
}
