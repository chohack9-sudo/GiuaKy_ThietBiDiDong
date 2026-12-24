const palette = {
  canvas: "#f4f4ed", ink: "#132e2c", accent: "#185748", lime: "#d7e99f",
  paper: "#ffffff", line: "#dce1d5", muted: "#515f57", pale: "#edf3e7",
}
const regular = { family: "Inter", style: "Regular" }
const bold = { family: "Inter", style: "Bold" }

function paint(hex) {
  const number = parseInt(hex.slice(1), 16)
  return [{ type: "SOLID", color: { r: (number >> 16) / 255, g: ((number >> 8) & 255) / 255, b: (number & 255) / 255 } }]
}

function box(parent, name, x, y, width, height, fill, radius = 0, stroke) {
  const node = figma.createFrame()
  node.name = name
  node.resize(width, height)
  node.fills = paint(fill)
  node.cornerRadius = radius
  node.clipsContent = false
  if (stroke) node.strokes = paint(stroke)
  parent.appendChild(node)
  node.x = x
  node.y = y
  return node
}

function label(parent, line, x, y, size, color = palette.ink, weight = regular) {
  const node = figma.createText()
  node.fontName = weight
  node.fontSize = size
  node.characters = line
  node.fills = paint(color)
  parent.appendChild(node)
  node.x = x
  node.y = y
  return node
}

function cta(parent, title, x, y, width, alternate = false) {
  const button = box(parent, title, x, y, width, 42,
    alternate ? palette.paper : palette.accent, 10, alternate ? palette.line : undefined)
  const text = label(button, title, 0, 0, 14, alternate ? palette.ink : palette.paper, bold)
  text.x = (width - text.width) / 2
  text.y = (42 - text.height) / 2
  return button
}

function screen(title, x, width, height) {
  const frame = box(figma.currentPage, title, x, 0, width, height, palette.canvas)
  const header = box(frame, "Thanh điều hướng", 0, 0, width, 64, palette.ink)
  const mark = box(header, "Biểu trưng", 18, 15, 35, 35, palette.lime, 9)
  label(mark, "R", 11, 7, 17, palette.ink, bold)
  label(header, "Reading Studio", 65, 20, 20, palette.paper, bold)
  label(header, "Đăng xuất", width - 92, 23, 13, palette.paper)
  return frame
}

function hero(parent, title, description, role, margin, width, height, size) {
  const frame = box(parent, title, margin, 86, width, height, palette.ink, 20)
  label(frame, role, 22, 18, 12, palette.lime, bold)
  label(frame, title, 22, 40, size, palette.paper, bold)
  label(frame, description, 22, height - 35, 14, palette.paper)
  return frame
}

function entry(parent, title, hint, x, y, width) {
  const frame = box(parent, title, x, y, width, 47, palette.paper, 8, palette.line)
  label(frame, hint, 12, 14, 15)
  return frame
}

function teacher() {
  const home = screen("01 · Danh sách và nhập Word", 0, 1120, 720)
  hero(home, "Quản lý đề thi", "Nhập đề Word, rà soát nội dung và theo dõi kết quả.", "GIẢNG VIÊN", 24, 1072, 152, 45)
  label(home, "Danh sách đề", 24, 260, 23, palette.ink, bold)
  const exam = box(home, "Đề Reading v02", 24, 300, 672, 134, palette.paper, 16, palette.line)
  label(exam, "Bản nháp", 20, 17, 13, palette.accent, bold)
  label(exam, "TOEIC Reading · Test 2", 20, 46, 22, palette.ink, bold)
  label(exam, "75 phút · 100 câu", 20, 82, 15, palette.muted)
  cta(exam, "Rà soát đề", 515, 55, 131)
  const form = box(home, "Nhập đề Word", 715, 261, 381, 245, palette.paper, 16, palette.line)
  label(form, "Nhập đề Word", 20, 19, 22, palette.ink, bold)
  label(form, "Tệp đề thi (.docx)", 20, 62, 15)
  entry(form, "Chọn tệp", "Chọn tệp Word", 20, 86, 340)
  label(form, "Tệp tối đa 5 MB.", 20, 145, 14, palette.muted)
  cta(form, "Nhập đề", 20, 184, 120)

  const edit = screen("02 · Xem trước và xuất bản", 1180, 1120, 720)
  cta(edit, "‹ Danh sách", 24, 88, 125, true)
  cta(edit, "Thống kê", 842, 88, 115, true)
  cta(edit, "Xuất bản", 970, 88, 126)
  label(edit, "Rà soát đề", 24, 152, 39, palette.ink, bold)
  const fields = box(edit, "Nội dung bản nháp", 24, 215, 1072, 440, palette.paper, 16, palette.line)
  label(fields, "Tên đề", 20, 18, 14, palette.ink, bold)
  entry(fields, "Tên đề", "TOEIC Reading · Test 2", 20, 43, 1032)
  label(fields, "Phần thi", 20, 110, 14, palette.ink, bold)
  entry(fields, "Part", "5", 20, 133, 1032)
  label(fields, "Câu 101 · Ms. Carpenter will be attending the conference…", 20, 206, 18, palette.ink, bold)
  entry(fields, "Đáp án", "B · her", 20, 254, 1032)
  entry(fields, "Gợi ý", "Cần tính từ sở hữu đứng trước “marketing team”.", 20, 313, 1032)
  cta(fields, "Lưu chỉnh sửa", 20, 377, 153)

  const stats = screen("03 · Thống kê", 2360, 1120, 720)
  hero(stats, "Thống kê kết quả", "TOEIC Reading · Test 2", "GIẢNG VIÊN", 24, 1072, 152, 45)
  const summary = box(stats, "Tổng quan", 24, 261, 1072, 142, palette.paper, 16, palette.line)
  label(summary, "Tổng quan", 20, 18, 23, palette.ink, bold)
  for (const [i, [value, title]] of [["14", "Lượt hoàn tất"], ["66,8", "Điểm TB / 100"]].entries()) {
    const stat = box(summary, title, 20 + 250 * i, 56, 231, 66, palette.pale, 10)
    label(stat, value, 12, 12, 24, palette.ink, bold)
    label(stat, title, 73, 22, 14, palette.muted)
  }
  const ranking = box(stats, "Câu sai nhiều nhất", 24, 420, 1072, 222, palette.paper, 16, palette.line)
  label(ranking, "Top 10 câu sai nhiều nhất", 20, 18, 23, palette.ink, bold)
  for (const [i, number] of [175, 160, 187].entries()) {
    label(ranking, `Câu ${number}`, 20, 64 + 43 * i, 16)
    label(ranking, `${9 - i} lượt sai`, 955, 64 + 43 * i, 15)
  }
  return [home, edit, stats]
}

function student() {
  const list = screen("01 · Danh sách đề", 0, 390, 844)
  hero(list, "Đề đang mở", "Chọn đề để bắt đầu hoặc làm tiếp.", "TOEIC READING", 16, 358, 138, 31)
  const exam = box(list, "Đề Reading v02", 16, 244, 358, 128, palette.paper, 16, palette.line)
  label(exam, "TOEIC Reading · Test 2", 16, 20, 19, palette.ink, bold)
  label(exam, "75 phút · 100 câu", 16, 58, 14, palette.muted)
  cta(exam, "Bắt đầu", 240, 70, 98)

  const room = screen("02 · Phòng thi", 430, 390, 844)
  label(room, "74:56", 16, 90, 24, palette.ink, bold)
  label(room, "1/100 đã trả lời", 92, 97, 14)
  cta(room, "Nộp bài", 279, 81, 95)
  const question = box(room, "Câu hỏi", 16, 143, 358, 380, palette.paper, 16, palette.line)
  label(question, "Part 5 · Câu 1", 16, 20, 19, palette.ink, bold)
  label(question, "Ms. Carpenter will be attending the\nconference with ------- marketing team.", 16, 58, 15)
  for (const [i, text] of ["A     she", "B     her", "C     hers", "D     herself"].entries()) {
    const option = box(question, text, 16, 121 + i * 55, 326, 46,
      i === 1 ? palette.pale : palette.paper, 9, i === 1 ? palette.accent : palette.line)
    label(option, text, 12, 13, 15)
  }
  label(question, "Bỏ lựa chọn", 22, 344, 14, palette.accent, bold)
  cta(room, "Câu tiếp ›", 247, 542, 127, true)
  label(room, "Danh sách câu", 16, 607, 19, palette.ink, bold)

  const result = screen("03 · Kết quả", 860, 390, 844)
  hero(result, "78 / 100 câu đúng", "18 sai · 4 bỏ qua", "KẾT QUẢ READING", 16, 358, 138, 29)
  const review = box(result, "Xem lại câu hỏi", 16, 244, 358, 240, palette.paper, 16, palette.line)
  label(review, "Part 5 · Câu 1", 16, 18, 19, palette.ink, bold)
  label(review, "Ms. Carpenter will be attending the\nconference with ------- marketing team.", 16, 63, 15)
  label(review, "Đáp án B · her", 16, 134, 17, palette.accent, bold)
  label(review, "Cần tính từ sở hữu đứng trước\n“marketing team”.", 16, 172, 15)
  cta(result, "‹ Danh sách", 16, 505, 125, true)
  return [list, room, result]
}

function combine() {
  const page = figma.currentPage
  const startX = Math.max(0, ...page.children.map((node) => node.x + node.width)) + 100
  const groups = [
    { title: "Giảng viên · Website", y: 0, width: 3528, height: 816, frames: teacher() },
    { title: "Học viên · Ứng dụng di động", y: 896, width: 1298, height: 940, frames: student() },
  ]
  return groups.map(({ title, y, width, height, frames }) => {
    const group = box(page, title, startX, y, width, height, palette.pale, 20)
    label(group, title, 24, 20, 24, palette.ink, bold)
    for (const frame of frames) {
      const x = frame.x
      group.appendChild(frame)
      frame.x = x + 24
      frame.y = 72
    }
    return group
  })
}

async function draw() {
  await Promise.all([figma.loadFontAsync(regular), figma.loadFontAsync(bold)])
  const frames = figma.command === "teacher" ? teacher() :
    figma.command === "student" ? student() : combine()
  figma.currentPage.selection = frames
  figma.viewport.scrollAndZoomIntoView(frames)
  figma.closePlugin()
}

draw().catch((error) => figma.closePlugin(String(error)))
