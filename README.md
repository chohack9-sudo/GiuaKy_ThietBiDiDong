# Reading Studio · TOEIC Reading

Website giảng viên nhập Word, sửa bản nháp, xuất bản và xem thống kê. Ứng dụng sinh viên Flutter chạy trên Android hoặc iOS. Website cũng có giao diện sinh viên thích ứng với màn hình nhỏ. Cả hai dùng FastAPI và Microsoft SQL Server.

## Chạy project

1. Tạo database `toeic` trên SQL Server. Trên Mac Apple Silicon, có thể dùng SQL Server từ máy Windows, máy chủ x86-64 hoặc máy ảo đã có sẵn. Microsoft hỗ trợ ảnh container SQL Server trên máy chủ Intel/AMD x86-64. [Microsoft Learn](https://learn.microsoft.com/sql/linux/sql-server-linux-setup)
2. File [.env.example](.env.example) mô tả các giá trị cần đặt trong `.env` tại thư mục gốc. Dùng `DATABASE_URL=mssql+pymssql://USER:PASSWORD@SERVER:1433/toeic`, mã hóa URL các ký tự đặc biệt trong mật khẩu. `FIRST_SUPERUSER` và `FIRST_SUPERUSER_PASSWORD` thiết lập tài khoản giảng viên khi khởi tạo. Sinh viên tự đăng ký trên website hoặc ứng dụng.
3. Từ thư mục gốc, chạy:

```sh
uv sync --locked --package app
cd backend
uv run --with "pymssql>=2.3,<3" python -m app.toeic.init_db
uv run --with "pymssql>=2.3,<3" uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Mở [website giảng viên](http://localhost:8000/reading/) và [OpenAPI](http://localhost:8000/docs). Website Reading được phục vụ từ `frontend/reading`, dùng chung origin với API và có thể chạy ngay khi FastAPI hoạt động.

Với database PostgreSQL có sẵn từ template, chạy `uv run alembic upgrade head` trong `backend` để thêm bảng Reading. Môi trường nộp bài dùng SQL Server.

## Chạy trên máy ảo

Từ thư mục gốc, mở một Android Emulator rồi chạy bằng Flutter SDK với Dart 3.14 trở lên.

```sh
cd frontend/mobile
flutter pub get
flutter run --dart-define=API_URL=http://10.0.2.2:8000
```

Trong iOS Simulator, dùng `--dart-define=API_URL=http://localhost:8000`. Đăng nhập bằng tài khoản sinh viên. Lượt thi được lưu ở máy chủ và tiếp tục được sau khi đăng nhập lại.

## Thiết kế cơ sở dữ liệu

```mermaid
erDiagram
    USER ||--o{ READING_ATTEMPT : makes
    READING_EXAM ||--|{ READING_SECTION : contains
    READING_SECTION ||--|{ READING_QUESTION : groups
    READING_EXAM ||--o{ READING_ATTEMPT : receives
    READING_EXAM {
        uuid id PK
        string title
        boolean published
        int revision
    }
    READING_SECTION {
        uuid id PK
        uuid exam_id FK
        int position
        int part
        text passage
    }
    READING_QUESTION {
        uuid id PK
        uuid section_id FK
        int number
        text prompt
        json options
        string correct
        text hint
        boolean shuffle_questions
        boolean shuffle_options
    }
    READING_ATTEMPT {
        uuid id PK
        uuid exam_id FK
        uuid user_id FK
        bigint deadline
        bigint submitted_at
        int revision
        json order_data
        json answers
    }
```

Part 5 gộp các câu độc lập trong một nhóm không có bài đọc. Part 6 và 7 tạo một nhóm cho mỗi bài đọc. Lựa chọn và thứ tự hiển thị được lưu theo số câu và mã lựa chọn gốc, nên chấm điểm chính xác kể cả khi đã hoán vị. Hoán vị câu trong phạm vi nhóm và giữ nguyên vị trí của câu tắt cờ. Cấu hình Word mẫu bật hoán vị câu Part 5 và hoán vị lựa chọn ở cả ba Part. Mỗi tài khoản sinh viên có một lượt cho mỗi đề. Sau khi xuất bản, bản đề đã mở được khóa để giữ nhất quán kết quả. Điểm hiển thị là số câu đúng trên 100.

## Hồ sơ nộp bài

[Xem file Word, mô hình thiết kế Figma và kịch bản quay demo](submission/README.md).

Thư mục được cung cấp chưa có kho Git. Khi đưa lên tài khoản của bạn, khởi tạo repo trong thư mục gốc và kiểm tra danh sách tệp trước khi commit. `.env`, môi trường cài đặt và dữ liệu chạy cục bộ đã được thêm vào `.gitignore`. Repo này chứa nội dung đề và đáp án Word, nên chọn quyền hiển thị phù hợp khi nộp.

---

# Full Stack FastAPI Template

<a href="https://github.com/fastapi/full-stack-fastapi-template/actions?query=workflow%3A%22Test+Docker+Compose%22" target="_blank"><img src="https://github.com/fastapi/full-stack-fastapi-template/workflows/Test%20Docker%20Compose/badge.svg" alt="Test Docker Compose"></a>
<a href="https://github.com/fastapi/full-stack-fastapi-template/actions?query=workflow%3A%22Test+Backend%22" target="_blank"><img src="https://github.com/fastapi/full-stack-fastapi-template/workflows/Test%20Backend/badge.svg" alt="Test Backend"></a>
<a href="https://coverage-badge.samuelcolvin.workers.dev/redirect/fastapi/full-stack-fastapi-template" target="_blank"><img src="https://coverage-badge.samuelcolvin.workers.dev/fastapi/full-stack-fastapi-template.svg" alt="Coverage"></a>

## Technology Stack and Features

- ⚡ [**FastAPI**](https://fastapi.tiangolo.com) for the Python backend API.
  - 🧰 [SQLModel](https://sqlmodel.tiangolo.com) for the Python SQL database interactions (ORM).
  - 🔍 [Pydantic](https://docs.pydantic.dev), used by FastAPI, for the data validation and settings management.
  - 💾 [PostgreSQL](https://www.postgresql.org) as the SQL database.
- 🚀 [React](https://react.dev) for the frontend.
  - 🧩 Built into the backend application and served by FastAPI on the same domain as the API.
  - 💃 Using TypeScript, hooks, [Vite](https://vitejs.dev), and other parts of a modern frontend stack.
  - 🎨 [Tailwind CSS](https://tailwindcss.com) and [shadcn/ui](https://ui.shadcn.com) for the frontend components.
  - 🤖 An automatically generated frontend client.
  - 🧪 [Playwright](https://playwright.dev) for End-to-End testing.
  - 🦇 Dark mode support.
- ☁️ [FastAPI Cloud](https://fastapicloud.com) for deployment.
- 🐋 [Docker Compose](https://www.docker.com) for local services and self-hosted deployment.
  - 📞 [Traefik](https://traefik.io) as a reverse proxy with automatic HTTPS.
- 🔒 Secure password hashing by default.
- 🔑 JWT (JSON Web Token) authentication.
- 📫 Email based password recovery.
- 📬 [Mailcatcher](https://mailcatcher.me) for local email testing during development.
- ✅ Tests with [Pytest](https://pytest.org).
- 🚢 Deployment with FastAPI Cloud or self-hosting with Docker Compose and Traefik.
- 🏭 CI (continuous integration) and CD (continuous deployment) based on GitHub Actions.

### Dashboard Login

[![Dashboard login screenshot](img/login.png)](https://github.com/fastapi/full-stack-fastapi-template)

### Dashboard - Admin

[![Admin dashboard screenshot](img/dashboard.png)](https://github.com/fastapi/full-stack-fastapi-template)

### Dashboard - Items

[![Items dashboard screenshot](img/dashboard-items.png)](https://github.com/fastapi/full-stack-fastapi-template)

### Dashboard - Dark Mode

[![Dark mode dashboard screenshot](img/dashboard-dark.png)](https://github.com/fastapi/full-stack-fastapi-template)

### Interactive API Documentation

[![API docs](img/docs.png)](https://github.com/fastapi/full-stack-fastapi-template)

## How To Use It

You can **just fork or clone** this repository and use it as is.

✨ It just works. ✨

### How to Use a Private Repository

If you want to have a private repository, GitHub won't allow you to simply fork it as it doesn't allow changing the visibility of forks.

But you can do the following:

- Create a new GitHub repo, for example `my-full-stack`.
- Clone this repository manually, set the name with the name of the project you want to use, for example `my-full-stack`:

```bash
git clone git@github.com:fastapi/full-stack-fastapi-template.git my-full-stack
```

- Enter into the new directory:

```bash
cd my-full-stack
```

- Set the new origin to your new repository, copy it from the GitHub interface, for example:

```bash
git remote set-url origin git@github.com:octocat/my-full-stack.git
```

- Add this repo as another "remote" to allow you to get updates later:

```bash
git remote add upstream git@github.com:fastapi/full-stack-fastapi-template.git
```

- Push the code to your new repository:

```bash
git push -u origin master
```

### Update From the Original Template

After cloning the repository, and after doing changes, you might want to get the latest changes from this original template.

- Make sure you added the original repository as a remote, you can check it with:

```bash
git remote -v

origin    git@github.com:octocat/my-full-stack.git (fetch)
origin    git@github.com:octocat/my-full-stack.git (push)
upstream    git@github.com:fastapi/full-stack-fastapi-template.git (fetch)
upstream    git@github.com:fastapi/full-stack-fastapi-template.git (push)
```

- Pull the latest changes without merging:

```bash
git pull --no-commit upstream master
```

This will download the latest changes from this template without committing them, that way you can check everything is right before committing.

- If there are conflicts, solve them in your editor.

- Once you are done, commit the changes:

```bash
git merge --continue
```

### Configure

You can update the local settings in the `.env` file. Before deploying, configure the environment variables and secrets described in the [FastAPI Cloud deployment guide](./deployment.md) or the [Docker Compose deployment guide](./deployment-docker-compose.md). Never deploy with the default `changethis` values.

### Generate Secret Keys

Some environment variables in the `.env` file have a default value of `changethis`.

You have to change them with a secret key, to generate secret keys you can run the following command:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copy the content and use that as password / secret key. And run that again to generate another secure key.

## Backend Development

Backend docs: [backend/README.md](./backend/README.md).

## Frontend Development

Frontend docs: [frontend/README.md](./frontend/README.md).

## Deployment

Deployment docs: [deployment.md](./deployment.md).

Docker Compose deployment: [deployment-docker-compose.md](./deployment-docker-compose.md).

## Development

General development docs: [development.md](./development.md).

This includes the local FastAPI and Vite workflow, Docker Compose services, `.env` configuration, and more.

## Release Notes

Check the file [release-notes.md](./release-notes.md).

## License

The Full Stack FastAPI Template is licensed under the terms of the MIT license.
