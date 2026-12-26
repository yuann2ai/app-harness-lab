"use strict";
const $ = (id) => document.getElementById(id);
const esc = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (s) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[s],
  );
const won = (n) => Number(n).toLocaleString("ko-KR") + "원";
const time = (t) =>
  new Intl.DateTimeFormat("ko-KR", {
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(t));
const day = (t) =>
  new Intl.DateTimeFormat("ko-KR", { year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date(t));
const icons = {
  arrow: "M4 12h16m-6-6 6 6-6 6",
  up: "M12 20V4m-7 7 7-7 7 7",
  down: "m6 9 6 6 6-6",
  right: "m9 5 7 7-7 7",
  mini: "M6 18 18 6M7 6h11v11",
  book: "M12 6v15M3 4q5-2 9 2 4-4 9-2v15q-5-2-9 2-4-4-9-2Z",
  chat: "M21 12a9 9 0 0 1-13 8l-5 1 1-5A9 9 0 1 1 21 12M8 10h8m-8 4h5",
  folder: "M3 19V5a1 1 0 0 1 1-1h6l2.5 3H20a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1Z",
  docs: "M6 3h9l5 5v13H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Zm8 0v6h6M8 12h8m-8 4h6",
  grid: "M4 4h16v16H4ZM4 10h16M4 15h16M10 4v16",
  shield: "M12 2Q7 5 3.5 5v6q0 7 8.5 11 8.5-4 8.5-11V5Q17 5 12 2ZM8.5 12l2.5 2.5 5-5",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3m-4 5v2",
  key: "M15 11a5 5 0 1 1-2-2L3 19v3h4v-3h3v-3h2z",
  inbox: "m4 5-2 9v5a1 1 0 0 0 1 1h18a1 1 0 0 0 1-1v-5l-2-9a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1ZM2 13h6l2 3h4l2-3h6",
  heart: "M20 13 12 21 4 13C-3 5 7-1 12 7c5-8 15-2 8 6Z",
  search: "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5",
  pulse: "M2 12h5l3-9 4 18 3-9h5",
  plus: "M12 5v14M5 12h14",
  close: "m6 6 12 12M6 18 18 6",
  star: "m12 3 2.8 5.8 6.5.9-4.7 4.6 1.1 6.4-5.7-3-5.7 3 1.1-6.4-4.7-4.6 6.5-.9Z",
  check: "m5 12 4 4 10-10",
  menu: "M3 6h18M3 12h18M3 18h18",
  copy: "M9 9h12v12H9zM15 5V3H3v12h2",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  print: "M6 8V3h12v5m-12 9H3V8h18v9h-3M6 14h12v7H6zM17 11h1",
  edit: "m4 15 12-12 5 5-12 12-6 1 1-6ZM14 5l5 5",
  send: "M3 10 21 3l-7 18-3-8-8-3Zm8 3L21 3",
  bot: "M9 3q0 8-7 8 7 0 7 9 0-9 7-9-7 0-7-8ZM18 12q0 5-4 5 4 0 4 5 0-5 4-5-4 0-4-5ZM18 2v5m-2.5-2.5h5",
  clock: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 7v5l4 2",
  user: "M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 20a8 6 0 0 1 16 0",
  users: "M13 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM2 20a7 6 0 0 1 14 0m0-16a4 4 0 0 1 0 8m2 2q4 2 4 6",
  switch: "M3 8h17m-5-5 5 5-5 5M21 16H4l4 4",
  trash: "M3 6h18M6 6l1 15h10l1-15M9 6V3h6v3M10 10v7M14 10v7",
  refresh: "M4 10a8 8 0 0 1 15-2l1 2M20 5v5h-5M20 14a8 8 0 0 1-15 2l-1-2M4 19v-5h5",
  out: "M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5m0-9v.3",
};
function icon(k, size = 18) {
  return `<svg class="ic" aria-hidden="true" viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`;
}
function btn(a, html, cls = "btn", v = "", name = "", disabled = false) {
  return `<button type="button" data-a="${a}" data-v="${esc(v)}" class="${cls}" ${name ? 'aria-label="' + esc(name) + '" title="' + esc(name) + '"' : ""} ${disabled ? "disabled" : ""}>${html}</button>`;
}
const ib = (a, k, name, v = "", cls = "") => btn(a, icon(k, 18), "ib " + cls, v, name);
const option = (k, label, selected) =>
  `<option value="${esc(k)}" ${String(k) === String(selected) ? "selected" : ""}>${esc(label)}</option>`;
const chip = (text, kind = "") => `<span class="chip ${kind}">${esc(text)}</span>`;
const rights = { read: "사용 가능", edit: "편집 가능", owner: "소유자" };
const scopes = { organization: "사내 전체", team: "소속 팀", invited: "초대 전용" };
const nav = [
  ["ask", "chat", "업무 질문"],
  ["docs", "folder", "문서함"],
  ["requests", "inbox", "접근 요청"],
  ["grades", "shield", "보안 등급"],
];
const examples = [
  "오로라 출시 일정과 예산을 정리해 줘",
  "A+B",
  "한빛 물류 계약의 납기와 할인율은?",
  "상반기 성과평가 기준과 조정 회의가 궁금해",
  "국내 출장비 정산 기준 알려줘",
];
let st,
  view = "ask",
  answer = null,
  lib = [],
  requests = [],
  policy = null,
  pane = "table",
  preview,
  editor,
  dirty = false,
  filter = "",
  scopeFilter = "",
  savedOnly = false,
  chatBusy = false,
  ai = true,
  epoch = 0,
  toastId,
  polling = false;
const dialog = $("dialog");
const badge = (id) => chip(st.grades.find((g) => g.id === id)?.label || "–", "level");
const avatar = (p, big = "") =>
  `<span aria-hidden="true" class="avatar c${Math.abs(p.name.charCodeAt(0)) % 5} ${big}">${esc(p.name.slice(0, 1))}</span>`;
function toast(msg) {
  clearTimeout(toastId);
  $("toast").textContent = msg;
  $("toast").hidden = false;
  toastId = setTimeout(() => ($("toast").hidden = true), 3600);
}
async function call(url, data, method = data === undefined ? "GET" : "POST") {
  const initialEpoch = epoch;
  const headers = { "X-Scope": "1", "X-Workspace": st?.context || "" };
  if (data !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch("/api/" + url, {
    method,
    headers,
    cache: "no-store",
    body: data === undefined ? undefined : JSON.stringify(data),
  });
  const val = await res.json().catch(() => ({}));
  if (initialEpoch !== epoch) throw new DOMException("계정 전환", "AbortError");
  if (!res.ok) {
    const e = new Error(typeof val.detail === "string" ? val.detail : "요청을 처리하지 못했습니다.");
    e.status = res.status;
    throw e;
  }
  return val;
}
function modal(title, content, foot = "", wide = false) {
  dialog.className = wide ? "wide" : "";
  dialog.innerHTML = `<header class="between"><h2 id="modal-title">${esc(title)}</h2>${ib("close", "close", "닫기")}</header><div class="dialog-content">${content}<div id="dialog-error" role="alert"></div></div>${foot ? '<footer class="actions">' + foot + "</footer>" : ""}`;
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}
function dismiss() {
  if (dialog.open) dialog.close();
  dialog.innerHTML = "";
}
function userCards() {
  return st.personas
    .map((p) =>
      btn(
        "as",
        avatar(p) +
          `<span class="grow"><b>${esc(p.name)} <small>${esc(p.title)}</small></b><small>${esc(p.team)}</small></span>${p.id === st.me?.id ? icon("check") : icon("right", 15)}`,
        "actor " + (p.id === st.me?.id ? "current" : ""),
        p.id,
        "",
        p.id === st.me?.id,
      ),
    )
    .join("");
}
function account() {
  if (st.demo)
    modal(
      "체험 계정 전환",
      `<p class="faded">${st.visit_minutes ? "이 브라우저 전용 체험 공간입니다." : "가상 자료만 있는 로컬 체험 공간입니다."} 계정별로 질문 기록이 분리됩니다.</p><div class="actors">${userCards()}</div><p class="hint">체험 질문을 선택했다면 전환한 계정으로 같은 질문을 다시 검색합니다. 직접 작성한 질문은 옮기지 않습니다.</p>`,
    );
  else
    modal(
      "내 계정",
      `<div class="actor">${avatar(st.me)}<b>${esc(st.me.name)} · ${esc(st.me.title)}</b>${badge(st.me.grade_id)}</div><p>${esc(st.me.team)}</p>`,
      btn("logout", icon("out") + "로그아웃"),
    );
}
const brand = `<span class="brand"><img src="/static/mark.svg" alt="" width="34" height="34">Scope</span>`;
function signIn() {
  clearSensitive();
  $("app").innerHTML = `<main class="login"><section class="card">${brand}<h1>업무 공간 로그인</h1>
 ${st.demo ? userCards() : `<form id="login"><label>아이디<input name="login" autocomplete="username" required maxlength="64"></label><label>비밀번호<input type="password" name="password" autocomplete="current-password" required maxlength="256"></label><button class="btn primary" type="submit">로그인 ${icon("arrow")}</button></form>`}
 <p class="hint">${st.demo ? "가상 계정으로 권한별 답변을 체험하세요." : "등록된 사내 계정으로 로그인하세요."}</p></section></main>`;
}
function clearSensitive() {
  ++epoch;
  draft = confirmation = null;
  testUser = 2;
  testDoc = 3;
  chatBusy = false;
  answer = null;
  lib = [];
  requests = [];
  policy = null;
  editor = null;
  preview = null;
  dirty = false;
  filter = scopeFilter = "";
  pane = "table";
  savedOnly = false;
  dismiss();
  $("app").innerHTML = "";
  $("toast").hidden = true;
}
function historyList() {
  const groups = new Map();
  for (const r of st.history) {
    if (savedOnly && !r.pinned) continue;
    if (!groups.has(r.prompt)) groups.set(r.prompt, []);
    groups.get(r.prompt).push(r);
  }
  const rendered = [];
  for (const [q, rows] of groups) {
    rows.sort((a, b) => b.created.localeCompare(a.created));
    const recent = rows[0];
    const selected = rows.some((r) => r.id === answer?.id);
    const pinned = rows.some((r) => r.pinned);
    const title = btn(
      "history",
      icon(pinned ? "star" : "clock", 14) + `<span>${esc(q)}</span>`,
      "history-row",
      recent.id,
    );
    const more =
      rows.length > 1
        ? btn("versions", String(rows.length), "runs", recent.id, "같은 질문의 답변 " + rows.length + "건 보기")
        : "";
    rendered.push(`<div class="history-group ${selected ? "on" : ""}">${title}${more}</div>`);
  }
  return (
    rendered.join("") ||
    `<p class="muted">${savedOnly ? "저장한 질문이 없습니다." : "아직 질문이 없습니다."}</p>`
  );
}
function previousAnswers(id) {
  const q = st.history.find((r) => r.id === id)?.prompt;
  if (!q) return;
  const rows = st.history
    .filter((r) => r.prompt === q && (!savedOnly || r.pinned))
    .sort((a, b) => b.created.localeCompare(a.created));
  modal(
    "같은 질문의 이전 답변",
    `<p class="faded">${esc(q)}</p><div class="actors">${rows.map((r, i) => btn("history", icon(r.pinned ? "star" : "clock", 15) + `<span class="grow">${time(r.created)}</span>${i === 0 ? chip("최신", "good") : ""}${icon(r.id === answer?.id ? "check" : "right", 15)}`, "actor " + (r.id === answer?.id ? "current" : ""), r.id)).join("")}</div><p class="hint">이전 답변을 열 때도 현재 문서와 권한을 다시 확인합니다.</p>`,
  );
}
function topStatus() {
  const n = st.engine.nodes.filter((v) => v.ready).length;
  const on = st.engine.mode !== "off";
  return btn(
    "engine",
    `<i class="dot ${on && n !== 3 ? "amber" : ""}"></i><span>${on ? "로컬 AI" : "문서 검색"}</span>${on ? `<b>${n} / 3</b>` : ""}${icon("right", 14)}`,
    "engine",
  );
}
function frame(content) {
  const m = st.me;
  const menu = nav
    .map(([key, k, text]) =>
      btn(
        "nav",
        icon(k, 19) + esc(text) + (key === "requests" && st.pending ? `<b class="qty">${st.pending}</b>` : ""),
        "nav " + (view === key ? "active" : ""),
        key,
      ),
    )
    .join("");
  const heading = nav.find((x) => x[0] === view)[2];
  const remember = $("prompt")?.value || "";
  $("app").innerHTML =
    `<div class="layout"><button data-a="menu" class="veil" aria-label="메뉴 닫기"></button><aside class="side">
 <div class="side-top">${brand}${ib("menu", "close", "메뉴 닫기", "", "phone")}</div>
 ${btn("new", icon("plus", 19) + "새 질문<kbd>Alt N</kbd>", "new")}
 <nav aria-label="업무 메뉴">${menu}</nav>
 <div class="side-label between"><span>${savedOnly ? "저장한 질문" : "최근 질문"}</span>${ib("pins", "star", savedOnly ? "모든 질문 보기" : "저장한 질문만 보기", "", savedOnly ? "gold" : "")}</div>
 <div class="history-list">${historyList()}</div>
 <div class="side-bottom">${btn("help", icon("info", 16) + "사용 안내", "help")}<div id="engine-state">${topStatus()}</div></div>
 </aside><div class="window">
 <header class="top between"><div class="row trail">${ib("menu", "menu", "메뉴 열기", "", "phone")}<span>업무 공간</span>${icon("right", 14)}<b>${heading}</b></div>
 <div class="row">${st.visit_minutes ? btn("visit", icon("info", 14) + "<span>공개 체험</span>", "demo visit", "", "체험 안내 및 초기화") : st.demo ? '<span class="demo">체험 공간</span>' : ""}
 ${btn("account", avatar(m) + `<span class="account-name"><b>${esc(m.name)} · ${esc(m.title)}</b><small>${esc(m.team)} &nbsp; · &nbsp; ${esc(m.label)}</small></span>${icon("down", 15)}`, "account", "", st.demo ? "체험 계정 전환" : "내 계정")}</div></header>
 <main id="main" tabindex="-1" class="${view === "ask" ? "ask" : "page"}">${content}</main>
 </div></div>`;
  if ($("prompt")) $("prompt").value = remember;
}

function suggestionRows() {
  return examples
    .filter((q) => q !== answer?.question)
    .slice(0, 4)
    .map((s) =>
      btn("sample", `<span>${s === "A+B" ? "A+B" : esc(s)}</span>${icon("mini", 14)}`, "suggestion", s),
    )
    .join("");
}
function switchBox() {
  if (!st.demo) return "";
  const p = st.personas.find((m) => m.id === (st.me.id === "staff" ? "lead" : "staff"));
  return `<section class="try"><div class="row"><span class="switch-ico">${icon("switch", 16)}</span><h3>계정별 답변 비교</h3></div><p>${examples.includes(answer?.question) ? "같은 질문을 다른 권한으로 확인해 보세요." : "체험 계정의 표준 질문으로 비교합니다."}</p>${btn("as", avatar(p, "sm") + `<b>${esc(p.name)} ${esc(p.title)}으로 보기</b>${icon("arrow", 16)}`, "try-btn", p.id)}</section>`;
}
function citation(n, id) {
  return btn("doc", String(n), "cite", id, "근거 " + n + " 원문 보기");
}
function sourceRow(i) {
  const d = i.doc;
  return btn(
    "doc",
    `<span class="file-icon ${i.slot ? "cost" : ""}">${icon(i.slot ? "grid" : "docs", 20)}</span>
 <span class="grow"><b>${i.ref}. ${esc(d.title)}</b><small>${esc(d.team)} &nbsp;·&nbsp; ${esc(d.label)}<span class="paper-only"> · 버전 ${d.rev} · ${day(d.updated)}</span></small></span>${icon("right", 15)}`,
    "source",
    d.id,
  );
}
function composer() {
  const ready = st.engine.mode !== "off";
  return `<div class="composer-wrap"><form id="composer" class="composer">
 <textarea id="prompt" rows="2" name="question" maxlength="600" aria-label="질문 내용" placeholder="업무 문서에 대해 질문해 보세요" ${chatBusy ? "disabled" : ""} required></textarea>
 <div class="between bottom"><div class="row">${ready ? btn("ai", icon("bot", 16) + (ai ? "로컬 AI 검색" : "문서 바로 찾기") + icon("down", 13), "model-switch " + (ai ? "on" : ""), "", "검색 방식 선택", chatBusy) : '<span class="faded tiny">문서 바로 찾기</span>'}
 <small class="safe">${icon("shield", 13)} 내 권한으로 검색</small></div>
 <div class="row"><span class="enter">Enter로 전송</span><button class="send" aria-label="질문 보내기" type="submit" ${chatBusy ? "disabled" : ""}>${icon("up", 21)}</button></div></div>
 </form><div class="privacy">${st.visit_minutes ? "가상 자료 전용입니다. 개인정보나 실제 업무 자료는 입력하지 마세요." : "답변은 열람 가능한 게시 문서를 기준으로 작성합니다. 중요한 내용은 원문을 확인하세요."}</div></div>`;
}
function showAnswer() {
  if (!answer && !chatBusy) {
    return `<div class="start-ask"><div class="welcome"><img src="/static/mark.svg" width="52" height="52" alt=""><h1>${esc(st.me.name)}님, 무엇을 찾으세요?</h1>
 <p>${esc(st.me.team)} · ${esc(st.me.label)} 권한으로 사내 문서에서 답을 찾습니다.</p>
 ${composer()}
 ${st.demo ? `<div class="starter">${examples.map((s) => btn("sample", icon("mini", 15) + esc(s), "tag", s)).join("")}</div>` : btn("nav", icon("folder", 17) + "내 문서 살펴보기", "btn", "docs")}</div></div>`;
  }
  const busy = chatBusy;
  const results = answer?.items || [];
  const trace = answer?.trace;
  const title = busy || answer?.question;
  const items = results.filter((x) => !x.slot),
    values = results.filter((x) => x.slot);
  const entries = items
    .map(
      (i) =>
        `<section class="excerpt"><h3>${esc(i.doc.title)}${citation(i.ref, i.doc.id)}</h3><p>${esc(i.text)}</p></section>`,
    )
    .join("");
  const numbers = values
    .map(
      (v) =>
        `<div class="amount-row"><span class="letter">${v.slot}</span><span>${esc(v.metric)}${citation(v.ref, v.doc.id)}</span><strong>${won(v.amount)}</strong></div>`,
    )
    .join("");
  const totals = (answer?.totals || [])
    .map(
      (v) =>
        `<div class="amount-row total"><span>${esc(v.topic)} · A + B</span><strong>${won(v.amount)}</strong></div>`,
    )
    .join("");
  const note = answer?.rechecked ? "문서 또는 정책이 변경되어 현재 볼 수 있는 근거로 다시 구성했습니다." : "";
  const ok = trace?.spans.filter((s) => s.status === "ok").length;
  const meta =
    trace?.mode === "assisted"
      ? "로컬 AI 검색"
      : trace?.mode === "limited"
        ? ok
          ? `로컬 AI · ${ok}/${trace.spans.length} 응답`
          : "모델 대기 · 문서 검색"
        : trace?.mode === "rechecked"
          ? "권한 재확인"
          : "문서 바로 찾기";
  const standard = `<div class="between answer-top"><div class="row"><span class="spark">${icon("bot", 20)}</span><h2>Scope 답변</h2></div>${btn("trace", icon("shield", 14) + meta, "quiet-source")}</div>
 ${note ? `<p class="notice">${note}</p>` : ""}
 ${entries}
 ${
   values.length
     ? `<section class="excerpt"><h3>${values.length === 1 ? "확인한 비용" : "비용 내역"}</h3><div class="money">${numbers}${totals}</div>
 ${values.map((v) => `<p class="money-desc">${esc(v.text)}${citation(v.ref, v.doc.id)}</p>`).join("")}</section>`
     : ""
 }
 ${!results.length ? `<div class="nothing">${icon("search", 25)}<h3>일치하는 근거를 찾지 못했습니다</h3><p>프로젝트명이나 문서의 핵심 단어로 다시 질문하거나 담당자에게 열람을 요청하세요.</p></div>` : ""}
 <footer class="between answer-foot"><div class="row">${results.length ? ib("copy", "copy", "답변 복사") + ib("download", "download", "근거 포함 텍스트 저장") + ib("print", "print", "인쇄 또는 PDF 저장") : ""}${ib("again", "refresh", "다시 질문")}</div>${btn("request", icon("lock", 14) + "열람 요청", "text-btn")}</footer>`;
  return `<div class="ask-grid"><div class="chatmain">
 <div class="conversation"><header class="print-head"><strong>Scope</strong><span>${st.demo ? "가상 자료 · " : ""}${esc(st.me.team)} ${esc(st.me.title)} · ${esc(st.me.label)} · ${busy ? "" : day(answer.created)}</span></header><div class="between qmeta"><span class="row">${icon("chat", 15)}${busy ? "새 질문" : time(answer.created)}</span><div class="row">${busy ? "" : ib("pin", "star", answer.pinned ? "저장 해제" : "질문 저장", "", answer.pinned ? "gold" : "") + ib("delete", "trash", "질문 삭제")}</div></div>
 <h1>${esc(title)}</h1><article class="answer-card" aria-live="polite">${busy ? `<div class="progress">${icon("bot", 22)}<b>열람 가능한 근거를 찾고 있습니다</b><span class="loader"></span></div><p class="faded">${ai ? "모델 대기 상태에서는 첫 응답에 시간이 걸릴 수 있습니다." : "게시된 자료에서 일치하는 내용을 찾습니다."}</p>` : standard}</article></div>
 ${composer()}</div>
 <aside class="rail">
 ${results.length && !busy ? `<section class="evidence"><div class="between"><h3>답변 근거 <i class="num">${results.length}</i></h3>${btn("nav", "문서함 " + icon("right", 13), "text-btn", "docs")}</div>${results.map(sourceRow).join("")}</section><p class="paper-only print-tip">이 출력물에는 발급 시점의 열람 범위가 반영됩니다. 공유 전 수신자의 열람 권한을 확인하세요.</p>` : ""}
 ${!busy ? switchBox() : ""}
 ${st.demo && !busy ? `<section class="examples"><h3>추천 질문</h3>${suggestionRows()}</section>` : ""}
 </aside></div>`;
}
function traceModal() {
  const t = answer.trace;
  modal(
    "답변 구성",
    `<div class="trace-item"><b>현재 계정</b>${badge(st.me.grade_id)}<span>${esc(st.me.team)}</span></div>
 <div class="trace-item"><b>인용 가능한 문서</b><span>${answer.items.length}건</span></div>
 ${t.mode === "limited" ? '<p class="hint">일부 모델이 응답하지 않아 확인 가능한 근거만 표시했습니다.</p>' : ""}
 ${t.spans.map((s) => `<div class="trace-item"><b>${{ plan: "질문 분석", select: "근거 선택", check: "근거 검증" }[s.agent]}</b><span>${esc(s.model)}</span><small>${s.status === "ok" ? (s.duration_ms / 1000).toFixed(2) + "초" : "사용 불가"}</small></div>`).join("")}
 <p class="notice">${t.mode === "extract" ? "이 답변은 일치하는 문서에서 직접 발췌했습니다." : t.mode === "rechecked" ? "현재 권한으로 근거를 다시 확인했습니다." : "로컬 모델은 허용된 후보에서 관련 문서 번호만 고릅니다."} 같은 주제와 원 소유자의 A와 B가 모두 한 건씩 확인된 경우에만 합계를 계산합니다.</p>`,
  );
}
function engineModal() {
  const r = st.engine;
  modal(
    "검색 방식",
    `<div class="methods">
 ${r.mode !== "off" ? btn("select-mode", icon("bot", 21) + '<span class="grow"><b>로컬 AI 검색</b><small>문서 키워드와 모델의 의미 분석을 함께 사용합니다.</small></span>' + (ai ? icon("check") : ""), "actor " + (ai ? "current" : ""), "ai") : ""}
 ${btn("select-mode", icon("docs", 21) + '<span class="grow"><b>문서 바로 찾기</b><small>모델 호출 없이 문서 키워드와 등록된 항목을 조회합니다.</small></span>' + (!ai ? icon("check") : ""), "actor " + (!ai ? "current" : ""), "extract")}
 </div>${r.mode !== "off" ? "<h3>연결 상태</h3>" + r.nodes.map((n) => `<div class="trace-item"><b>${{ plan: "질문 분석", select: "근거 선택", check: "근거 검증" }[n.role]}</b><span>${esc(n.model)}</span>${chip(n.ready ? "준비됨" : "대기", n.ready ? "good" : "")}</div>`).join("") : ""}
 <p class="hint">선택한 방식은 다음 질문부터 적용됩니다. 모델을 사용할 수 없으면 확인 가능한 문서만 표시합니다.</p>`,
  );
}

function pageHeading(title, description, actions = "") {
  return `<div class="page-heading between"><div><h1>${esc(title)}</h1><p>${esc(description)}</p></div>${actions}</div>`;
}
const levelOptions = (lvl, items = st.grades) =>
  items.map((g) => option(g.id, g.label + " · 순위 " + g.priority, lvl)).join("");
const userOptions = (v = "", exclude = []) =>
  st.directory
    .filter((u) => !exclude.includes(u.id))
    .map((u) => option(u.id, u.name + " · " + u.team + " " + u.title, v))
    .join("");
const options = (obj, v) =>
  Object.entries(obj)
    .map(([k, text]) => option(k, text, v))
    .join("");
function docRows() {
  const shown = lib.filter(
    (d) =>
      (!scopeFilter || (scopeFilter === "draft" && !d.published) || d.permission === scopeFilter) &&
      [d.topic, d.title, d.keywords, d.body].join(" ").toLowerCase().includes(filter.toLowerCase().trim()),
  );
  return (
    shown
      .map((d) =>
        btn(
          "doc",
          `<span class="file-icon ${d.slot ? "cost" : ""}">${icon(d.slot ? "grid" : "docs", 22)}</span><span class="grow"><b>${esc(d.title)} ${d.published ? "" : chip("초안", "draft")}</b><small>${esc(d.topic)} · ${esc(d.owner_name)} · ${day(d.updated)}</small></span><span class="mini-role">${esc(scopes[d.access])}</span>${badge(d.grade_id)}<span class="mini-role">${rights[d.permission]}</span>${icon("right", 15)}`,
          "doc-row",
          d.id,
        ),
      )
      .join("") || '<div class="nothing">조건에 맞는 문서가 없습니다.</div>'
  );
}
function showLibrary() {
  return (
    pageHeading(
      "문서함",
      "현재 열람할 수 있는 문서와 직접 작성한 초안을 관리합니다.",
      btn("create-doc", icon("plus") + "문서 작성", "btn primary"),
    ) +
    `<div class="card">
 <div class="library-controls"><label class="input-icon">${icon("search")}<input id="doc-search" type="search" value="${esc(filter)}" aria-label="문서 검색" placeholder="제목, 본문, 주제로 찾기"></label>
 <select id="doc-filter" aria-label="내 역할 필터">${options({ "": "모든 문서", owner: "소유 문서", edit: "편집 가능", read: "사용 가능", draft: "초안" }, scopeFilter)}</select></div>
 <div id="docs-list">${docRows()}</div></div>`
  );
}
async function openDoc(id) {
  const d = await call("documents/" + id);
  editor = d;
  const editable = d.permission !== "read";
  modal(
    "문서 원문",
    `<div class="row">${badge(d.grade_id)}${chip(d.published ? "게시됨" : "초안", d.published ? "good" : "draft")}${chip(rights[d.permission])}</div>
 <h2 class="d-title">${esc(d.title)}</h2><p class="faded">${esc(d.topic)} · ${esc(d.owner_name)} · ${esc(d.team)}</p>
 <p class="hint">${time(d.updated)} · 버전 ${d.rev} · ${esc(scopes[d.access])}</p>
 ${d.slot ? `<div class="amount-row doc-amount"><span class="letter">${d.slot}</span><span>${esc(d.metric)}</span><strong>${won(d.amount)}</strong></div>` : ""}
 <div class="doc-body">${esc(d.body)}</div><div class="tags">${d.keywords
   .split(",")
   .filter(Boolean)
   .map((k) => chip(k))
   .join("")}</div>`,
    (d.permission === "owner" ? btn("share", icon("users", 16) + "공유 권한") : "") +
      (editable
        ? btn("edit-doc", icon("edit", 16) + "편집", "btn primary")
        : btn("close", "닫기", "btn primary")),
    true,
  );
}
function editDoc(d = null) {
  editor = d;
  const owner = !d || d.permission === "owner";
  modal(
    d ? "문서 편집" : "새 문서",
    `<form id="doc-form" class="form">
 <label>제목<input name="title" required maxlength="95" placeholder="문서 제목" value="${esc(d?.title)}"></label>
 <div class="fields"><label>주제 또는 프로젝트<input name="topic" required maxlength="56" placeholder="예시 · 신규 지점 오픈" value="${esc(d?.topic)}"></label>
 <label>키워드<input name="keywords" placeholder="쉼표로 구분" maxlength="300" value="${esc(d?.keywords)}"></label></div>
 <label>본문<textarea rows="5" name="body" required maxlength="8000" placeholder="같은 열람 범위의 내용만 한 문서에 작성하세요.">${esc(d?.body)}</textarea></label>
 <fieldset><legend>금액 집계</legend>
 <div class="fields triple"><label>항목<select name="slot" id="slot">${options({ "": "일반 문서", A: "A", B: "B" }, d?.slot || "")}</select></label>
 <label>항목명<input name="metric" maxlength="35" value="${esc(d?.metric)}" placeholder="예시 · 행사비"></label><label>금액 (원)<input type="number" name="amount" min="0" max="9999999999999" step="1" value="${esc(d?.amount)}"></label></div>
 <p class="hint">같은 원 소유자와 주제에서 항목 A와 B가 하나씩 보일 때만 합계를 제공합니다.</p></fieldset>
 <div class="fields triple">
 <label>일반 접근<select name="access" ${owner ? "" : "disabled"}>${options(scopes, d?.access || "invited")}</select></label>
 <label>열람 등급<select name="grade_id" ${owner ? "" : "disabled"}>${levelOptions(
   d?.grade_id || st.me.grade_id,
   st.grades.filter((g) => g.priority <= st.me.priority),
 )}</select></label>
 <label>상태<select name="published">${options({ 0: "초안", 1: "게시" }, d?.published ? "1" : "0")}</select></label></div>
 <p class="hint">초안은 소유자와 편집자만 볼 수 있으며 검색 답변에 사용되지 않습니다.</p></form>`,
    btn("close", "취소") + '<button type="submit" form="doc-form" class="btn primary">저장</button>',
    true,
  );
  toggleAmount();
}
function toggleAmount() {
  const el = $("doc-form").elements;
  for (const k of ["metric", "amount"]) {
    el[k].disabled = !el.slot.value;
    el[k].required = !!el.slot.value;
  }
}
function shares(d) {
  const exclude = [d.owner, st.me.id, ...d.shares.map((s) => s.person)];
  const names = (v) => st.directory.find((p) => p.id === v);
  modal(
    "공유 권한",
    `<p class="faded">${esc(d.title)} · ${esc(scopes[d.access])} · ${esc(d.label)}</p>
 <div class="share-row"><b>${esc(d.owner_name)}</b>${chip("원 소유자")}</div>
 ${d.shares.map((s) => `<div class="share-row"><b>${esc(names(s.person)?.name)}</b>${s.person === st.me.id ? chip(rights[s.permission]) : `<select data-grant="${esc(s.person)}" aria-label="개인별 권한">${options(rights, s.permission)}</select>${ib("unshare", "trash", "공유 해제", s.person)}`}</div>`).join("")}
 ${userOptions("", exclude) ? `<form id="share-form" class="share-new"><label>구성원<select name="recipient" required><option value="">구성원 선택</option>${userOptions("", exclude)}</select></label><label>권한<select name="permission">${options(rights, "read")}</select></label><button type="submit" class="btn primary">추가</button></form>` : ""}
 <div class="notice">보안등급 조건은 개인 공유에도 적용됩니다. 사용자는 게시 문서를 읽고, 편집자는 초안과 본문을 변경하고 게시할 수 있습니다. 소유자는 등급과 공유 권한까지 관리합니다. 개인 권한을 해제해도 사내·팀 공개 범위는 유지됩니다.</div>`,
    btn("doc", "원문으로", "btn", d.id) + btn("close", "완료", "btn primary"),
    true,
  );
}
async function setShare(recipient, permission) {
  const d = await call("documents/" + editor.id + "/grants", { version: st.version, recipient, permission });
  editor = d;
  await updateView();
  shares(d);
  toast(permission ? "공유 권한을 저장했습니다." : "개인 공유를 해제했습니다.");
}
function requestForm() {
  modal(
    "열람 요청",
    `<form id="req-form" class="form"><label>담당자<select required name="recipient"><option value="">문서 소유자 선택</option>${userOptions("", [st.me.id])}</select></label>
 <label>필요한 자료와 업무 목적<textarea required name="note" minlength="2" maxlength="300" rows="4" placeholder="예시 · 출시 준비를 위해 행사 운영안을 검토하려고 합니다."></textarea></label>
 <p class="hint">선택한 담당자의 앱 내 요청함에만 전달됩니다. 질문과 답변은 자동으로 첨부되지 않습니다.</p></form>`,
    btn("close", "취소") + '<button type="submit" class="btn primary" form="req-form">요청 보내기</button>',
  );
}
const reqStates = { pending: "대기 중", granted: "승인", declined: "반려", cancelled: "취소" };
function showRequests() {
  const sections = [
    ["recipient", "받은 요청"],
    ["creator", "보낸 요청"],
  ]
    .map(([k, title]) => {
      const rows = requests.filter((r) => r[k] === st.me.id);
      return `<section class="card request-group"><h2>${title} <i class="num">${rows.length}</i></h2>
 ${
   rows
     .map(
       (
         r,
       ) => `<article class="request"><div class="between"><b>${esc(k === "recipient" ? r.sender : r.receiver)}</b>${chip(reqStates[r.state], r.state === "pending" ? "draft" : r.state === "granted" ? "good" : "")}</div>
 <p>${esc(r.note)}</p><div class="between"><small>${time(r.created)}</small>${r.state === "pending" ? (k === "recipient" ? btn("resolve", "검토하기", "btn sm-btn", r.id) : btn("cancel-ticket", "요청 취소", "text-btn", r.id)) : ""}</div></article>`,
     )
     .join("") || '<p class="empty-note">표시할 요청이 없습니다.</p>'
 }</section>`;
    })
    .join("");
  return (
    pageHeading(
      "접근 요청",
      "사용자가 직접 작성한 요청만 전달합니다. 승인해도 보안등급은 그대로 유지됩니다.",
      btn("request", icon("plus") + "열람 요청", "btn primary"),
    ) + `<div class="request-grid">${sections}</div>`
  );
}
function resolveForm(id) {
  const r = requests.find((r) => r.id === id);
  const choices = lib.filter((d) => d.permission === "owner" && d.published);
  modal(
    "열람 요청 검토",
    `<b>${esc(r.sender)}</b><p class="doc-body">${esc(r.note)}</p>
 <label>공유할 문서<select id="grant-doc"><option value="">소유한 게시 문서 선택</option>${choices.map((d) => option(d.id, d.title + " · " + d.label)).join("")}</select></label><p class="hint">승인 시 선택한 문서에만 사용 권한을 부여합니다. 상대의 등급이 낮으면 승인할 수 없습니다.</p>`,
    btn("decline", "반려", "btn", id) + btn("grant-request", "사용 권한 승인", "btn primary", id),
  );
}

let draft = null,
  testUser = 2,
  testDoc = 3;
function policyDraft() {
  draft = {
    grades: policy.grades.map(({ id, label, priority }) => ({ id, label, priority })),
    assignments: Object.fromEntries(policy.members.map((m) => [m.id, m.grade_id])),
    version: policy.version,
  };
  dirty = false;
  preview = null;
}
const meetsRank = (user, doc) => user.priority >= doc.priority;

function gradeMatrix() {
  const grades = draft.grades;
  const heading = (g) => `<b>${esc(g.label || "–")}</b><small>순위 ${g.priority}</small>`;
  const cells = grades
    .map((u) => {
      const values = grades
        .map((d) => {
          const met = meetsRank(u, d);
          const name = `사용자 ${u.label} · 문서 ${d.label} · ${met ? "조건 충족" : "조건 미달"}`;
          const active = u.id === testUser && d.id === testDoc;
          return `<td>${btn(
            "grade-pair",
            icon(met ? "check" : "lock", 17),
            "pair" + (met ? " met" : "") + (active ? " chosen" : ""),
            u.id + "-" + d.id,
            name,
          )}</td>`;
        })
        .join("");
      return `<tr><th scope="row">${heading(u)}</th>${values}</tr>`;
    })
    .join("");
  modal(
    "등급별 열람 범위",
    `<p class="faded">행은 사용자 보안등급, 열은 문서 열람등급입니다. 칸을 선택하면 해당 조합을 미리 볼 수 있습니다.</p>
  <div class="matrix-key row">${icon("check", 15)} 조건 충족 ${icon("lock", 14)} 조건 미달</div>
  <div class="table-scroll"><table class="matrix" aria-label="사용자와 문서의 등급 조건">
  <thead><tr><th scope="col">사용자 ↓<br>문서 →</th>${grades.map((g) => `<th scope="col">${heading(g)}</th>`).join("")}</tr></thead>
  <tbody>${cells}</tbody></table></div>
  <p class="hint">${dirty ? "저장 전 편집값으로 계산합니다. " : ""}실제 열람에는 팀, 초대 여부와 게시 상태도 반영됩니다.</p>`,
    btn("close", "닫기", "btn primary"),
    true,
  );
}

function checkExample() {
  const a = draft.grades.find((g) => g.id === testUser),
    b = draft.grades.find((g) => g.id === testDoc);
  const pass = meetsRank(a, b);
  return `<div class="rule-check ${pass ? "pass" : ""}">
 <div class="between row">${icon(pass ? "check" : "lock", 20)}<b>${pass ? "등급 조건 충족" : "등급 조건 미달"}</b></div>
 <div class="compare-numbers"><span>${a.priority}</span><strong>${a.priority === b.priority ? "=" : pass ? "&gt;" : "&lt;"}</strong><span>${b.priority}</span></div>
 <div class="between"><small>사용자 순위</small><small>문서 순위</small></div>
 </div><p class="hint">${dirty ? "현재 편집 중인 값으로 계산합니다. " : ""}등급 조건을 충족해도 소속, 개인 공유와 게시 상태를 추가로 확인합니다.</p>`;
}
function mappingTable() {
  const admin = st.me.admin;
  return `<div class="policy-grid"><section class="card map-card"><header class="between"><h2>보안등급 매핑 테이블</h2>${chip(admin ? "관리자" : "읽기 전용", admin ? "good" : "")}</header>
 <div class="table-scroll"><table><thead><tr><th>ID (PK)</th><th>기존 표기</th><th>현재 표기</th><th>실제 권한 순위</th></tr></thead>
 <tbody>${draft.grades
   .map(
     (
       g,
     ) => `<tr class="${g.id === st.me.grade_id ? "you" : ""}"><td><span class="idbox">${g.id}</span></td><td class="old">${esc(policy.grades.find((x) => x.id === g.id).original)}</td>
 <td>${admin ? `<input class="grade-input" maxlength="16" data-label="${g.id}" aria-label="ID ${g.id} 표시명" value="${esc(g.label)}">` : badge(g.id)}</td>
 <td><div class="row">${admin ? `<select class="grade-priority" data-rank="${g.id}" aria-label="ID ${g.id} 권한 순위">${[1, 2, 3, 4, 5].map((x) => option(x, x, g.priority)).join("")}</select>` : `<b>${g.priority}</b>`}<span class="bars" aria-hidden="true">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= g.priority ? "fill" : ""}"></i>`).join("")}</span></div></td></tr>`,
   )
   .join("")}</tbody></table></div>
 <footer class="rule-foot"><div class="row">${icon("shield", 17)}<b>내 등급</b>${badge(st.me.grade_id)} · ID ${st.me.grade_id} · 현재 순위 ${st.me.priority}</div>
 <p class="hint">ID는 고정됩니다. 표시명은 권한에 영향을 주지 않습니다. ${admin ? "순위를 변경하면 기존 순위와 교환됩니다." : ""}</p></footer></section>
 <section class="card simulator"><h2>등급 판정 미리보기</h2>
 <label>사용자 보안등급<select id="test-user">${draft.grades.map((g) => option(g.id, "ID " + g.id + "　·　" + g.label, testUser)).join("")}</select></label>
 <label>문서 열람등급<select id="test-doc">${draft.grades.map((g) => option(g.id, "ID " + g.id + "　·　" + g.label, testDoc)).join("")}</select></label>
 <div id="compare">${checkExample()}</div>
 ${btn("matrix", icon("grid", 15) + "등급별 열람 범위", "btn matrix-btn")}</section></div>`;
}
function memberTable() {
  return `<section class="card roster"><h2>구성원 보안등급</h2><p class="hint">직책과 별도로 등급을 배정합니다. 관리자 설정은 이 화면에서 바뀌지 않습니다.</p>
 ${policy.members.map((m) => `<div class="share-row">${avatar(m)}<span class="grow"><b>${esc(m.name)}</b><small>${esc(m.team)} · ${esc(m.title)}</small></span><select aria-label="${esc(m.name)} 보안등급" data-person="${esc(m.id)}">${levelOptions(draft.assignments[m.id], draft.grades)}</select></div>`).join("")}</section>`;
}
function auditTable() {
  const names = {
    policy: "등급 정책 변경",
    document: "문서 저장",
    grant: "공유 권한 변경",
    request: "접근 요청 처리",
  };
  return `<section class="card roster"><h2>변경 이력</h2><p class="hint">최근 50건의 작업을 표시합니다. 문서 본문과 질문 내용은 기록하지 않습니다.</p>
 ${
   policy.audits
     .map(
       (
         x,
       ) => `<div class="audit"><div class="between"><b>${names[x.action]}</b><small>${time(x.created)}</small></div><span class="faded">${esc(x.name)} · 정책 버전 ${x.version}</span>
 ${
   x.action === "policy"
     ? `<details><summary>열람 추가 ${x.details.gained}건 · 회수 ${x.details.lost}건</summary><div class="audit-body">${x.details.before
         .map((prev) => {
           const next = x.details.after.find((g) => g.id === prev.id);
           return `<p>ID ${prev.id}　 ${esc(prev.label)} (${prev.priority}) → ${esc(next.label)} (${next.priority})</p>`;
         })
         .join(
           "",
         )}${x.details.assignments.map((ch) => `<p>${esc(st.directory.find((m) => m.id === ch.person)?.name)} · ID ${ch.from} → ${ch.to}</p>`).join("")}</div></details>`
     : ""
 }</div>`,
     )
     .join("") || '<p class="empty-note">변경 기록이 없습니다.</p>'
 }</section>`;
}
function showPolicy() {
  const admin = st.me.admin,
    canTry = st.demo && !admin;
  const actions = admin
    ? `<div class="row">${btn("reset-policy", "초기화", "btn", "", "변경사항 취소", !dirty)}${btn("preview", icon("shield", 16) + "변경 영향 확인", "btn primary", "", "", !dirty)}</div>`
    : canTry
      ? btn("as", icon("switch", 16) + "관리자로 체험", "btn", "admin")
      : "";
  const tabs = admin
    ? `<div class="nav-tabs">${[
        ["table", "등급 매핑"],
        ["members", "구성원 배정"],
        ["audit", "변경 이력"],
      ]
        .map(([v, k]) => btn("pane", k, "tab " + (pane === v ? "active" : ""), v))
        .join("")}</div>`
    : "";
  return (
    pageHeading("보안 등급", "사용자 순위가 문서 순위와 같거나 높아야 열람할 수 있습니다.", actions) +
    tabs +
    (pane === "table" || !admin ? mappingTable() : pane === "members" ? memberTable() : auditTable())
  );
}
function markEdit() {
  dirty = true;
  preview = null;
  document.querySelectorAll("[data-a=preview],[data-a=reset-policy]").forEach((b) => (b.disabled = false));
}
async function impactModal() {
  preview = await call("policy/preview", draft);
  const effect = preview.impact;
  const changes =
    draft.grades
      .map((g) => {
        const old = policy.grades.find((x) => x.id === g.id);
        return old.label === g.label && old.priority === g.priority
          ? ""
          : `<div class="between diff"><b>ID ${g.id}</b> <span>${esc(old.label)} · 순위 ${old.priority}</span>${icon("arrow", 15)}<b>${esc(g.label)} · 순위 ${g.priority}</b></div>`;
      })
      .join("") +
    policy.members
      .map((m) =>
        m.grade_id === draft.assignments[m.id]
          ? ""
          : `<div class="between diff"><b>${esc(m.name)}</b><span>ID ${m.grade_id} → ID ${draft.assignments[m.id]}</span></div>`,
      )
      .join("");
  modal(
    "변경 영향 확인",
    `<div class="impact"><div><span>영향받는 사람</span><b>${effect.people.length}명</b></div><div><span>열람 추가</span><b class="ok">${effect.gained}건</b></div><div><span>열람 회수</span><b class="danger">${effect.lost}건</b></div></div>
 <h3>적용할 변경</h3>${changes || '<p class="hint">기존 설정과 같습니다.</p>'}
 ${effect.people.map((p) => `<div class="between diff"><b>${esc(p.name)}</b><span class="ok">추가 ${p.gained}건</span><span class="danger">회수 ${p.lost}건</span></div>`).join("")}
 <p class="notice">적용하면 사용자와 문서 간 접근 권한이 즉시 바뀝니다. 기존 답변도 다시 열 때 현재 권한을 확인합니다.</p>`,
    btn("close", "취소") + btn("apply", "변경 적용", "btn primary", "", "", !changes),
  );
}

function draw() {
  if (!st?.me) {
    signIn();
    return;
  }
  frame(
    view === "ask"
      ? showAnswer()
      : view === "docs"
        ? showLibrary()
        : view === "requests"
          ? showRequests()
          : showPolicy(),
  );
}
function fail(e) {
  if (e.name === "AbortError") return;
  if ([401, 409].includes(e.status) && st?.me && /세션|계정이 변경|로그인 상태|체험 시간이 만료/.test(e.message)) {
    clearSensitive();
    st = null;
    init(false).catch(() => toast("연결을 확인하세요."));
    return;
  }
  if (dialog.open && $("dialog-error")) $("dialog-error").textContent = e.message || "요청을 확인하세요.";
  else toast(e.message || "연결을 확인하세요.");
}
async function sync() {
  const next = await call("state");
  if (st?.context && next.context !== st.context) {
    clearSensitive();
    st = next;
    await init(false);
    throw new DOMException("계정 변경", "AbortError");
  }
  st = next;
}
async function updateView() {
  await sync();
  if (!st.me) {
    signIn();
    return;
  }
  if (view === "docs" || view === "requests") {
    lib = (await call("documents")).items;
  }
  if (view === "requests") requests = await call("requests");
  if (view === "grades") {
    policy = await call("policy");
    policyDraft();
  }
  if (view === "ask" && answer && answer.version !== st.version) answer = await call("history/" + answer.id);
  draw();
}
async function go(to) {
  if (chatBusy) return;
  if (view === "grades" && dirty && to !== "grades" && !confirm("저장하지 않은 등급 변경을 취소할까요?"))
    return;
  if (view === "grades" && to === "grades" && dirty) {
    draw();
    return;
  }
  dismiss();
  view = to;
  dirty = false;
  filter = scopeFilter = "";
  pane = "table";
  await updateView();
  window.scrollTo(0, 0);
}
async function recall(id) {
  if (chatBusy) return;
  const result = await call("history/" + id);
  answer = result;
  view = "ask";
  dirty = false;
  draw();
  window.scrollTo(0, 0);
}
async function submitQuestion(q, withAI = ai) {
  if (!q?.trim() || chatBusy) return;
  const token = ++epoch;
  view = "ask";
  chatBusy = q.trim();
  answer = null;
  if ($("prompt")) $("prompt").value = "";
  draw();
  window.scrollTo(0, 0);
  try {
    const result = await call("ask", { question: q.trim(), ai: withAI });
    if (epoch !== token) return;
    await sync();
    if (epoch !== token) return;
    answer = result.version === st.version ? result : await call("history/" + result.id);
  } catch (err) {
    if (epoch === token) {
      chatBusy = false;
      draw();
      if ($("prompt")) $("prompt").value = q;
    }
    throw err;
  } finally {
    if (epoch === token) {
      chatBusy = false;
      draw();
    }
  }
}
async function chooseActor(person) {
  if (dirty && !confirm("편집 중인 등급 변경을 취소하고 전환할까요?")) return;
  const previous = view;
  const shared = examples.includes(answer?.question) ? answer.question : null;
  clearSensitive();
  st = null;
  try {
    await call("demo", { person });
    st = await call("state");
    if (previous === "grades") {
      await go("grades");
      return;
    }
    if (previous === "requests") {
      await go("requests");
      return;
    }
    if (previous === "docs") {
      await go("docs");
      return;
    }
    await home(shared || examples[0], Boolean(st.visit_minutes && shared && ai));
  } catch (err) {
    await init(false);
    throw err;
  }
}
async function home(example, withAI = false) {
  view = "ask";
  const last = example ? st.history.find((r) => r.prompt === example) : st.history[0];
  if (last && (!example || last.prompt === example)) {
    const record = await call("history/" + last.id);
    if (!example || (record.version === st.version && !record.rechecked)) {
      answer = record;
      draw();
      return;
    }
  }
  if (st.demo && example) {
    await submitQuestion(example, withAI);
    return;
  }
  draw();
}
async function init(auto = true) {
  st = await call("state");
  if (!st.me && st.demo && (auto || st.visit_minutes)) {
    await call("demo", { person: "staff" });
    st = await call("state");
  }
  if (!st.me) {
    signIn();
    return;
  }
  ai = st.engine.mode !== "off";
  await home(st.demo && !st.history.length ? examples[0] : null);
}
let confirmation = null;
function confirmModal(title, body, label, fn) {
  confirmation = fn;
  modal(title, `<p>${esc(body)}</p>`, btn("close", "취소") + btn("confirmed", label, "btn primary"));
}
async function onAction(a, v, t) {
  if (a === "close") {
    dismiss();
    return;
  }
  if (a === "confirmed") {
    const fn = confirmation;
    confirmation = null;
    dismiss();
    await fn?.();
    return;
  }
  if (a === "as") {
    await chooseActor(v);
    return;
  }
  if (!st?.me) return;
  if (a === "menu") {
    document.querySelector(".layout")?.classList.toggle("expanded");
    return;
  }
  if (a === "visit" && st.visit_minutes) {
    modal(
      "공개 체험 안내",
      `<div class="guide"><h3>같은 질문, 다른 권한</h3><p>사원과 팀장으로 전환하며 열람 가능한 문서와 금액을 비교하세요. 보안 등급 화면에서 관리자로 전환하면 등급 변경도 직접 확인할 수 있습니다.</p>
       <h3>이 브라우저만의 체험 공간</h3><p>이 브라우저의 탭들은 같은 가상 자료와 계정을 사용합니다. 질문 기록과 변경 내용은 ${esc(st.visit_minutes)}분간 사용하지 않거나 서버가 재시작되면 사라집니다.</p>
       <h3>입력 전 확인</h3><p>개인정보나 실제 회사 자료를 입력하지 마세요. 로컬 AI 검색을 쓰면 질문과 열람 가능한 문서의 일부를 운영자의 사설 GPU에서 처리합니다. 문서 바로 찾기는 모델을 호출하지 않습니다.</p></div>`,
      btn("reset-visit", icon("refresh", 16) + "체험 초기화") + btn("close", "확인", "btn primary"),
    );
    return;
  }
  if (a === "reset-visit" && st.visit_minutes) {
    confirmModal(
      "체험 공간을 초기화할까요?",
      "이 브라우저의 질문 기록과 문서, 권한 변경을 모두 지우고 사원 계정으로 다시 시작합니다.",
      "초기화",
      async () => {
        await call("demo/reset", {});
        clearSensitive();
        st = null;
        await init();
        toast("새 체험 공간을 열었습니다.");
      },
    );
    return;
  }
  if (a === "account") {
    account();
    return;
  }
  if (a === "logout") {
    await call("logout", {});
    clearSensitive();
    st = null;
    await init(false);
    return;
  }
  if (a === "help") {
    modal(
      "Scope 사용 안내",
      `<div class="guide"><h3>업무 질문</h3><p>프로젝트명과 필요한 내용을 함께 적으세요. 번호를 누르면 답변에 사용된 원문을 열 수 있습니다.</p><h3>금액과 합계</h3><p>같은 주제의 A와 B가 모두 확인될 때만 합계를 보여줍니다. 열람할 수 없는 자료는 모델에 보내지 않습니다.</p><h3>보안 등급</h3><p>표시명이나 ID의 크기와 관계없이 실제 권한 순위를 비교합니다. 문서의 공개 범위와 개인 공유도 확인합니다.</p>
 ${st.demo ? "<h3>체험 공간</h3><p>가상 데이터 전용입니다. 실제 회사 문서나 개인정보를 입력하지 마세요. 우측 상단에서 계정을 바꿀 수 있습니다.</p>" : ""}</div>`,
      btn("close", "확인", "btn primary"),
    );
    return;
  }
  if (a === "engine" || a === "ai") {
    engineModal();
    return;
  }
  if (a === "select-mode") {
    ai = v === "ai";
    dismiss();
    draw();
    return;
  }
  if (a === "trace") {
    traceModal();
    return;
  }
  if (chatBusy) {
    toast("현재 질문을 처리 중입니다.");
    return;
  }
  if (a === "nav") return go(v);
  if (a === "new") {
    await go("ask");
    if (view !== "ask" || !$("prompt")) return;
    answer = null;
    draw();
    $("prompt").value = "";
    $("prompt").focus();
    return;
  }
  if (a === "sample") return submitQuestion(v);
  if (a === "again") return submitQuestion(answer.question);
  if (a === "versions") return previousAnswers(v);
  if (a === "history") {
    if (dirty && !confirm("저장하지 않은 변경사항을 취소할까요?")) return;
    dismiss();
    return recall(v);
  }
  if (a === "pin") {
    await call("history/" + answer.id, { pinned: !answer.pinned }, "PUT");
    answer.pinned = !answer.pinned;
    await updateView();
    toast(answer.pinned ? "저장한 질문에 추가했습니다." : "저장을 해제했습니다.");
    return;
  }
  if (a === "pins") {
    savedOnly = !savedOnly;
    draw();
    return;
  }
  if (a === "delete") {
    const id = answer.id;
    confirmModal(
      "질문 삭제",
      "본인의 질문과 이 질문의 검색 기록이 삭제됩니다. 원본 문서는 유지됩니다.",
      "삭제",
      async () => {
        await call("history/" + id, {}, "DELETE");
        answer = null;
        await updateView();
      },
    );
    return;
  }
  if (a === "copy" || a === "download" || a === "print") {
    const fresh = await call("history/" + answer.id);
    if (view !== "ask" || fresh.id !== answer?.id) return;
    if (fresh.version !== answer.version) {
      answer = fresh;
      await updateView();
      toast("권한이 변경되어 답변을 갱신했습니다. 다시 확인하세요.");
      return;
    }
    if (a === "print") {
      answer = fresh;
      draw();
      window.print();
    } else if (a === "copy") {
      await navigator.clipboard.writeText(fresh.text);
      toast("답변과 근거를 복사했습니다.");
    } else {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(
        new Blob(["\uFEFF" + fresh.question + "\n\n" + fresh.text], { type: "text/plain;charset=utf-8" }),
      );
      link.download = "scope-" + fresh.id.slice(0, 8) + ".txt";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1500);
    }
    return;
  }
  if (a === "doc") return openDoc(v);
  if (a === "create-doc") {
    editDoc();
    return;
  }
  if (a === "edit-doc") {
    editDoc(editor);
    return;
  }
  if (a === "share") {
    shares(editor);
    return;
  }
  if (a === "unshare") {
    confirmModal(
      "개인 공유 해제",
      "이 구성원의 개별 권한을 해제합니다. 일반 공개 범위는 유지됩니다.",
      "해제",
      () => setShare(v, null),
    );
    return;
  }
  if (a === "request") {
    requestForm();
    return;
  }
  if (a === "resolve") {
    resolveForm(v);
    return;
  }
  if (["cancel-ticket", "decline", "grant-request"].includes(a)) {
    const decision = { "cancel-ticket": "cancelled", decline: "declined", "grant-request": "granted" }[a];
    const doc = $("grant-doc")?.value;
    if (decision === "granted" && !doc) throw Error("승인할 문서를 선택하세요.");
    await call("requests/" + v, { decision, doc: doc || null, version: st.version });
    dismiss();
    await updateView();
    toast("요청을 처리했습니다.");
    return;
  }
  if (a === "matrix") return gradeMatrix();
  if (a === "grade-pair") {
    [testUser, testDoc] = v.split("-").map(Number);
    dismiss();
    $("test-user").value = testUser;
    $("test-doc").value = testDoc;
    $("compare").innerHTML = checkExample();
    return;
  }
  if (a === "pane") {
    pane = v;
    draw();
    return;
  }
  if (a === "reset-policy") {
    policyDraft();
    draw();
    return;
  }
  if (a === "preview") return impactModal();
  if (a === "apply") {
    await call("policy/apply", { proposal: preview.proposal });
    dismiss();
    await updateView();
    toast("정책을 적용했습니다.");
    return;
  }
}
document.addEventListener("click", async (e) => {
  const t = e.target.closest("[data-a]");
  if (!t || t.disabled) return;
  try {
    await onAction(t.dataset.a, t.dataset.v, t);
  } catch (err) {
    fail(err);
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.target;
  const data = Object.fromEntries(new FormData(form));
  const button = e.submitter;
  if (button) button.disabled = true;
  try {
    if (form.id === "composer") {
      await submitQuestion(data.question);
      return;
    }
    if (form.id === "login") {
      await call("login", data);
      form.reset();
      await init(false);
      return;
    }
    if (form.id === "doc-form") {
      const body = {
        ...data,
        grade_id: Number(data.grade_id || editor?.grade_id),
        access: data.access || editor?.access,
        slot: data.slot || null,
        amount: data.slot ? Number(data.amount) : null,
        metric: data.slot ? data.metric : "",
        published: data.published === "1",
        version: st.version,
      };
      const doc = await call(editor ? "documents/" + editor.id : "documents", body, editor ? "PUT" : "POST");
      dismiss();
      await updateView();
      await openDoc(doc.id);
      toast("문서를 저장했습니다.");
      return;
    }
    if (form.id === "share-form") {
      if (
        data.permission === "owner" &&
        !confirm("이 구성원에게 등급과 공유 설정까지 관리하는 소유자 권한을 부여할까요?")
      )
        return;
      await setShare(data.recipient, data.permission);
      return;
    }
    if (form.id === "req-form") {
      await call("requests", data);
      dismiss();
      await go("requests");
      toast("열람을 요청했습니다.");
    }
  } catch (err) {
    fail(err);
  } finally {
    if (button) button.disabled = false;
  }
});
document.addEventListener("input", (e) => {
  const x = e.target;
  if (x.id === "doc-search") {
    filter = x.value;
    $("docs-list").innerHTML = docRows();
  }
  if (x.dataset.label) {
    draft.grades.find((g) => g.id === Number(x.dataset.label)).label = x.value.trim();
    markEdit();
  }
});
document.addEventListener("change", async (e) => {
  const x = e.target;
  try {
    if (x.id === "doc-filter") {
      scopeFilter = x.value;
      $("docs-list").innerHTML = docRows();
    }
    if (x.id === "slot") toggleAmount();
    if (x.dataset.grant) {
      const old = editor.shares.find((s) => s.person === x.dataset.grant).permission;
      if (x.value === "owner" && !confirm("이 구성원에게 소유자 권한을 부여할까요?")) {
        x.value = old;
        return;
      }
      try {
        await setShare(x.dataset.grant, x.value);
      } catch (err) {
        x.value = old;
        throw err;
      }
    }
    if (x.dataset.rank) {
      const item = draft.grades.find((g) => g.id === Number(x.dataset.rank)),
        other = draft.grades.find((g) => g.priority === Number(x.value));
      [item.priority, other.priority] = [other.priority, item.priority];
      markEdit();
      draw();
    }
    if (x.dataset.person) {
      draft.assignments[x.dataset.person] = Number(x.value);
      markEdit();
    }
    if (x.dataset.label) {
      for (const id of ["test-user", "test-doc"]) {
        const select = $(id);
        for (const opt of select.options) {
          const g = draft.grades.find((g) => g.id === Number(opt.value));
          opt.textContent = "ID " + g.id + "　·　" + g.label;
        }
      }
    }
    if (x.id === "test-user" || x.id === "test-doc") {
      testUser = Number($("test-user").value);
      testDoc = Number($("test-doc").value);
      $("compare").innerHTML = checkExample();
    }
  } catch (err) {
    fail(err);
  }
});
document.addEventListener("keydown", (e) => {
  if (e.isComposing || e.keyCode === 229) return;
  if (e.key === "Enter" && !e.shiftKey && e.target.id === "prompt") {
    e.preventDefault();
    $("composer").requestSubmit();
  }
  if (e.altKey && e.key.toLowerCase() === "n" && !dialog.open && st?.me) {
    e.preventDefault();
    onAction("new").catch(fail);
  }
  if (e.key === "Escape") document.querySelector(".layout")?.classList.remove("expanded");
});
async function poll() {
  if (!st?.me || polling || document.hidden) return;
  polling = true;
  try {
    const update = await call("status");
    if (update.version !== st.version) {
      const current = view,
        rid = answer?.id;
      clearSensitive();
      await sync();
      view = current;
      if (current === "ask" && rid) answer = await call("history/" + rid);
      await updateView();
      toast("권한 또는 문서 변경을 반영했습니다.");
      return;
    }
    if (JSON.stringify(update.engine) !== JSON.stringify(st.engine)) {
      st.engine = update.engine;
      if ($("engine-state")) $("engine-state").innerHTML = topStatus();
    }
    const inboxChanged = ["pending", "requests", "resolved"].some((k) => update[k] !== st[k]);
    if (inboxChanged && !chatBusy && !dirty && !dialog.open) await updateView();
  } catch (err) {
    if (err.name !== "AbortError" && [401, 409].includes(err.status)) {
      clearSensitive();
      st = null;
      await init(false);
    }
  } finally {
    polling = false;
  }
}
setInterval(() => poll().catch(fail), 4500);
document.addEventListener("visibilitychange", () => poll().catch(fail));
window.addEventListener("pageshow", (e) => {
  if (e.persisted) {
    clearSensitive();
    init(false).catch(fail);
  }
});
init().catch((e) => {
  $("app").innerHTML = '<div class="boot"></div>';
  $("app").firstElementChild.textContent = e.status === 429 || e.status === 503
    ? e.message
    : "서비스에 연결하지 못했습니다. 새로고침해 주세요.";
  fail(e);
});
