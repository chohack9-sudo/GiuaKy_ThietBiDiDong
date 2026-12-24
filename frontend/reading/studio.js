const main = document.querySelector("#studio")
const account = document.querySelector("#account")
const feedback = document.querySelector("#feedback")
const confirmation = document.querySelector("#confirmation")
let user
let token = sessionStorage.getItem("reading-token")
let exams = []
let draft
let attempt
let index = 0
let deadline = 0
let saving = false
let autoSubmitAfter = 0
let feedbackTimer
let teacherTab = "list"

const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]
))
const letters = ["A", "B", "C", "D"]
const button = (text, action, secondary = false, attributes = "") =>
  `<button type="button" data-action="${action}" ${secondary ? 'class="secondary"' : ""} ${attributes}>${text}</button>`
const hero = (label, title, description) =>
  `<section class="hero"><p class="kicker">${label}</p><h1>${title}</h1><p>${description}</p></section>`
const show = (message, error = false) => {
  clearTimeout(feedbackTimer)
  feedback.textContent = message
  feedback.className = error ? "error" : ""
  feedback.hidden = false
  feedbackTimer = setTimeout(() => { feedback.hidden = true }, error ? 12000 : 3500)
}

async function api(path, method = "GET", body) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {}
  if (body && !(body instanceof FormData) && !(body instanceof URLSearchParams)) {
    headers["Content-Type"] = "application/json"
    body = JSON.stringify(body)
  }
  const response = await fetch(`/api/v1${path}`, { method, headers, body })
  const data = await response.json()
  if (!response.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((item) => item.msg).join(" · ") : data.detail
    const error = new Error(detail || "Yêu cầu chưa thực hiện được.")
    error.status = response.status
    throw error
  }
  return data
}

function login(register = false) {
  account.innerHTML = ""
  main.innerHTML = `<section class="auth">${hero("TOEIC Reading", register ? "Tạo tài khoản" : "Đăng nhập",
    register ? "Tài khoản dành cho sinh viên." : "Vào phòng thi hoặc quản lý đề thi.")}<form class="card" id="auth">
    ${register ? '<label>Họ và tên<input name="name" autocomplete="name" required></label>' : ""}
    <label>Email<input type="email" name="email" autocomplete="email" required></label>
    <label>Mật khẩu<input type="password" name="password" autocomplete="${register ? "new-password" : "current-password"}" required ${register ? 'minlength="8"' : ""}></label>
    <div class="actions"><button>${register ? "Đăng ký" : "Đăng nhập"}</button>
    ${button(register ? "Về đăng nhập" : "Đăng ký sinh viên", register ? "login" : "register", true)}</div>
    </form></section>`
  main.querySelector("form").onsubmit = async (event) => {
    event.preventDefault()
    const submit = event.currentTarget.querySelector("button")
    submit.disabled = true
    const data = new FormData(event.currentTarget)
    try {
      if (register) await api("/users/signup", "POST", {
        email: data.get("email"), password: data.get("password"), full_name: data.get("name"),
      })
      const credentials = new URLSearchParams({ username: data.get("email"), password: data.get("password") })
      token = (await api("/login/access-token", "POST", credentials)).access_token
      sessionStorage.setItem("reading-token", token)
      await load()
    } catch (error) {
      show(error.message, true)
      submit.disabled = false
    }
  }
}

async function load() {
  user = await api("/users/me")
  account.innerHTML = `<span>${escape(user.full_name || user.email)}</span>${button("Đăng xuất", "logout", true)}`
  await list()
}

async function list() {
  exams = await api("/reading/exams")
  attempt = null
  draft = null
  teacherTab = "list"
  if (user.is_superuser) {
    main.innerHTML = hero("Giảng viên", "Quản lý đề thi", "Nhập đề Word, rà soát nội dung và theo dõi kết quả.") +
      `<div class="grid"><section><h2>Danh sách đề</h2>${examCards()}</section>
      <aside class="card"><h2>Nhập đề Word</h2><form id="import"><label>Tệp đề thi (.docx)
      <input type="file" name="file" accept=".docx" required></label>
      <p class="muted">Tệp tối đa 5 MB. Đề hợp lệ sẽ được lưu dưới dạng bản nháp.</p>
      <button>Nhập đề</button></form></aside></div>`
    main.querySelector("form").onsubmit = async (event) => {
      event.preventDefault()
      const form = event.currentTarget
      const submit = form.querySelector("button")
      submit.disabled = true
      try {
        const exam = await api("/reading/exams/import", "POST", new FormData(form))
        await preview(exam.id)
        show("Đã nhập đề Word.")
      } catch (error) {
        show(error.message, true)
        submit.disabled = false
      }
    }
  } else {
    main.innerHTML = hero("Sinh viên · Luyện thi", "TOEIC Reading", "Part 5, 6 và 7 · Làm bài và xem giải thích sau khi nộp.") +
      `<section><h2>Đề đang mở</h2>${examCards()}</section>`
  }
}

function examCards() {
  return exams.map((exam, position) => {
    const label = user.is_superuser ? (exam.published ? "Đã xuất bản" : "Bản nháp") :
      ({ new: "Sẵn sàng", in_progress: "Đang làm", completed: "Đã nộp" }[exam.status])
    const action = user.is_superuser ? "Rà soát đề" :
      ({ new: "Bắt đầu", in_progress: "Làm tiếp", completed: "Xem kết quả" }[exam.status])
    return `<article class="card exam"><div><span class="tag ${!exam.published ? "draft" : ""}">${label}</span>
      <h3>${escape(exam.title)}</h3><p class="muted">${exam.duration} phút · ${exam.question_count} câu</p></div>
      ${button(action, user.is_superuser ? "preview" : "start", false, `data-index="${position}"`)}</article>`
  }).join("") || '<p class="card muted">Chưa có đề thi.</p>'
}

async function preview(id) {
  draft = await api(`/reading/exams/${id}`)
  teacherTab = "editor"
  renderDraft()
}

function renderDraft() {
  const disabled = draft.published ? "disabled" : ""
  main.innerHTML = `<div class="toolbar">${button("‹ Danh sách", "list", true)}<div class="actions">
    ${button("Thống kê", "stats", true)}
    ${draft.published ? '<span class="tag">Đã xuất bản</span>' : button("Xuất bản", "publish")}</div></div>
    <h1>Rà soát đề</h1><form id="edit" class="card"><label>Tên đề<input name="title" value="${escape(draft.title)}" maxlength="200" required ${disabled}></label>
    <label>Phần thi<select id="part"><option>5</option><option>6</option><option>7</option></select></label>
    <div id="editor-fields" class="editor-passages"></div>
    ${draft.published ? "" : '<button>Lưu chỉnh sửa</button>'}</form>`
  const title = main.querySelector('[name="title"]')
  title.oninput = () => { draft.title = title.value }
  const part = main.querySelector("#part")
  part.onchange = () => renderSections(Number(part.value))
  renderSections(Number(part.value))
  main.querySelector("form").onsubmit = async (event) => {
    event.preventDefault()
    try {
      await saveDraft()
      show("Đã lưu nội dung đề.")
    } catch (error) {
      show(error.message, true)
    }
  }
}

function renderSections(part) {
  const locked = draft.published ? "disabled" : ""
  const fields = main.querySelector("#editor-fields")
  fields.innerHTML = draft.sections.map((section, si) => section.part !== part ? "" : `
    <section class="card" data-section="${si}">
      ${section.passage ? `<label>Bài đọc · Câu ${section.questions[0].number}–${section.questions.at(-1).number}
      <textarea data-field="passage" ${locked}>${escape(section.passage)}</textarea></label>` : ""}
      ${section.questions.map((q, qi) => `<details class="question-editor" data-question="${qi}">
      <summary>Câu ${q.number} · ${escape(q.prompt)}</summary><div class="editor-fields">
      ${section.part === 6 ? "" : `<label>Nội dung<textarea data-field="prompt" ${locked}>${escape(q.prompt)}</textarea></label>`}
      ${letters.map((key) => `<label>Lựa chọn ${key}<input data-option="${key}" value="${escape(q.options[key])}" ${locked}></label>`).join("")}
      <label>Đáp án đúng<select data-field="correct" ${locked}>${letters.map((key) =>
        `<option ${key === q.correct ? "selected" : ""}>${key}</option>`).join("")}</select></label>
      <label>Gợi ý<textarea data-field="hint" ${locked}>${escape(q.hint)}</textarea></label>
      <label><input type="checkbox" data-field="shuffle_questions" ${q.shuffle_questions ? "checked" : ""} ${locked}> Hoán vị câu hỏi</label>
      <label><input type="checkbox" data-field="shuffle_options" ${q.shuffle_options ? "checked" : ""} ${locked}> Hoán vị lựa chọn</label>
      </div></details>`).join("")}</section>`).join("")
  fields.oninput = ({ target }) => {
    const section = draft.sections[Number(target.closest("[data-section]").dataset.section)]
    const item = target.closest("[data-question]")
    if (item) {
      const q = section.questions[Number(item.dataset.question)]
      if (target.dataset.option) q.options[target.dataset.option] = target.value
      else if (target.dataset.field) q[target.dataset.field] = target.type === "checkbox" ? target.checked : target.value
    } else if (target.dataset.field === "passage") {
      section.passage = target.value
    }
  }
}

async function saveDraft() {
  draft.title = main.querySelector('[name="title"]').value.trim()
  const saved = await api(`/reading/exams/${draft.id}`, "PUT", draft)
  draft.revision = saved.revision
}

async function statistics() {
  const stats = await api(`/reading/exams/${draft.id}/statistics`)
  teacherTab = "statistics"
  main.innerHTML = `<div class="toolbar">${button("‹ Rà soát đề", "editor", true)}${button("Danh sách đề", "list", true)}</div>
    ${hero("Giảng viên", "Thống kê kết quả", escape(draft.title))}
    <section class="card"><h2>Tổng quan</h2><div class="stats">
    <div class="stat"><strong>${stats.attempts}</strong>Lượt hoàn tất</div>
    <div class="stat"><strong>${stats.average ?? "—"}</strong>Điểm TB / 100</div></div></section>
    <section class="card"><h2>Top 10 câu sai nhiều nhất</h2>
    ${stats.top_wrong.length ? `<ol class="ranking">${stats.top_wrong.map((q) =>
      `<li><span>Câu ${q.number}</span><strong>${q.wrong} lượt sai</strong></li>`).join("")}</ol>` :
      '<p class="muted">Chưa ghi nhận câu trả lời sai.</p>'}</section>`
}

const questions = () => attempt.sections.flatMap((section) => section.questions.map((q) => ({ section, q })))

function openAttempt(data) {
  attempt = data
  deadline = Date.now() + data.remaining * 1000
  autoSubmitAfter = 0
  index = Math.min(index, questions().length - 1)
  renderAttempt()
}

function renderAttempt() {
  const all = questions()
  const { section, q } = all[index]
  const answer = attempt.answers[q.number]
  const result = attempt.result
  const selectedCount = Object.keys(attempt.answers).length
  const number = result ? q.number : index + 1
  const displayChoice = (choice) => letters[q.options.findIndex((option) => option.id === choice)]
  main.innerHTML = `<div class="exam-bar"><div class="toolbar">
    ${button("‹ Danh sách", "list", true)}<strong>${result ? "Đã kết thúc" : `${selectedCount}/${all.length} đã trả lời`}</strong>
    ${result ? "" : `<span id="clock" class="timer"></span>${button("Nộp bài", "confirm")}`}</div></div>
    ${result ? hero("Kết quả Reading", `${result.correct} / ${all.length}`, escape(attempt.title)) : ""}
    ${result ? `<div class="card stats"><div class="stat"><strong>${result.correct}</strong>Đúng</div>
    <div class="stat"><strong>${result.wrong}</strong>Sai</div><div class="stat"><strong>${result.skipped}</strong>Bỏ qua</div></div>` : ""}
    <div class="grid"><section>
    ${section.passage ? `<details class="card" open><summary>Bài đọc · Part ${section.part}</summary><div class="passage" tabindex="0">${escape(section.passage)}</div></details>` : ""}
    <article class="card"><div class="toolbar"><span class="tag">Part ${section.part}</span><span class="muted">${index + 1} / ${all.length}</span></div>
    <h2>Câu ${section.part === 6 ? q.number : number}</h2>
    ${section.part === 6 ? "" : `<p>${escape(q.prompt)}</p>`}
    ${q.options.map((option, position) => `<button type="button" class="option" data-action="answer" data-choice="${option.id}"
      aria-pressed="${answer === option.id}" ${result || saving ? "disabled" : ""}><b>${letters[position]}</b>${escape(option.text)}</button>`).join("")}
    ${result ? `<p class="hint"><strong>${answer === q.correct ? "Đúng" : answer ? "Sai" : "Bỏ qua"}. Đáp án ${displayChoice(q.correct)}.</strong>
    ${escape(q.hint)}</p>` : answer ? button("Bỏ lựa chọn", "answer", true, saving ? "disabled" : "") : ""}
    <div class="question-nav">${button("‹ Câu trước", "previous", true, index === 0 ? "disabled" : "")}
    ${button("Câu tiếp ›", "next", true, index === all.length - 1 ? "disabled" : "")}</div></article></section>
    <aside class="card"><h2>Danh sách câu</h2><div class="digits">${all.map(({ q }, position) =>
      `<button type="button" class="secondary ${attempt.answers[q.number] ? "answered" : ""}" data-action="jump"
      data-index="${position}" aria-current="${position === index}">${position + 1}</button>`).join("")}</div></aside></div>`
  updateClock()
}

function updateClock() {
  const timer = document.querySelector("#clock")
  if (!timer || !attempt || attempt.result) return
  const seconds = Math.max(0, Math.ceil((deadline - Date.now()) / 1000))
  timer.textContent = `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`
  timer.classList.toggle("warning", seconds <= 300)
  timer.setAttribute("aria-label", seconds <= 300 ? "Sắp hết thời gian làm bài" : "Thời gian còn lại")
  if (!seconds) {
    main.querySelectorAll('[data-action="answer"]').forEach((item) => { item.disabled = true })
    if (!saving && autoSubmitAfter < Date.now()) {
      autoSubmitAfter = Date.now() + 5000
      if (confirmation.open) confirmation.close()
      void submitAttempt().catch((error) => show(error.message, true))
    }
  }
}

async function submitAttempt() {
  if (saving || !attempt || attempt.result) return
  saving = true
  const id = attempt.id
  try {
    const data = await api(`/reading/attempts/${id}/submit`, "POST")
    if (attempt?.id === id) openAttempt(data)
  } finally {
    saving = false
  }
}

async function answer(choice) {
  if (saving || !attempt || attempt.result || Date.now() >= deadline) return
  saving = true
  const active = attempt
  const number = questions()[index].q.number
  main.querySelectorAll('[data-action="answer"]').forEach((item) => { item.disabled = true })
  try {
    Object.assign(active, await api(`/reading/attempts/${active.id}/answer`, "PUT", {
      number, choice: active.answers[number] === choice ? null : choice, revision: active.revision,
    }))
  } catch (error) {
    if (error.status === 409 && attempt === active) {
      openAttempt(await api(`/reading/attempts/${active.id}`))
    }
    throw error
  } finally {
    saving = false
    if (attempt?.id === active.id) renderAttempt()
  }
}

async function act(control) {
  const { action, index: position, choice } = control.dataset
  switch (action) {
    case "login": return login()
    case "register": return login(true)
    case "logout":
      token = null
      user = null
      draft = null
      attempt = null
      sessionStorage.removeItem("reading-token")
      return login()
    case "list": return list()
    case "preview": return preview(exams[position].id)
    case "editor": return renderDraft()
    case "stats": return statistics()
    case "publish":
      if (!window.confirm("Lưu nội dung và mở đề cho sinh viên?")) return
      control.disabled = true
      try {
        if (teacherTab === "editor") await saveDraft()
        await api(`/reading/exams/${draft.id}/publish?revision=${draft.revision}`, "POST")
        return await preview(draft.id)
      } finally {
        control.disabled = false
      }
    case "start":
      control.disabled = true
      try {
        index = 0
        return openAttempt(await api(`/reading/exams/${exams[position].id}/attempt`, "POST"))
      } finally {
        control.disabled = false
      }
    case "answer": return answer(choice ?? null)
    case "previous": index--; break
    case "next": index++; break
    case "jump": index = Number(position); break
    case "confirm": {
      if (saving) return
      const remaining = questions().length - Object.keys(attempt.answers).length
      document.querySelector("#confirmation-text").textContent =
        remaining ? `Bạn còn ${remaining} câu chưa trả lời. Bạn có muốn nộp bài?` : "Bạn đã trả lời tất cả các câu."
      confirmation.returnValue = ""
      confirmation.showModal()
      return
    }
    default: return
  }
  renderAttempt()
  window.scrollTo(0, 0)
}

confirmation.addEventListener("close", () => {
  if (confirmation.returnValue === "submit") void submitAttempt().catch((error) => show(error.message, true))
})
document.addEventListener("click", (event) => {
  const control = event.target.closest("[data-action]")
  if (control) void act(control).catch((error) => show(error.message, true))
})
setInterval(updateClock, 250)
if (token) load().catch((error) => {
  if ([401, 403, 404].includes(error.status)) sessionStorage.removeItem("reading-token")
  token = null
  login()
  show(error.message, true)
})
else login()
