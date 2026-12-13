/* Сынама — фронтенд без фреймворков: один файл, ~20 КБ, работает на недорогом Android.
 *
 * Экраны (адрес после #):
 *   #/              — выбор интереса, класса и времени (первая польза без регистрации)
 *   #/results       — 3 подобранные пробы с объяснением «почему»
 *   #/request/:id   — запрос взрослому: только ник и класс (…/qr — пришёл по QR-плакату)
 *   #/card/:token   — статус, что делать, ответ взрослого, «получилось?»
 *   #/mine          — мои пробы (хранятся только на этом телефоне)
 */
"use strict";

var API = window.SYNAMA_API || "";
var STORE_KEY = "synama.v1";

// ---------- тексты ----------
var I18N = {
  ru: {
    lang_switch: "Қазақша",
    city: "Уральск",
    tagline: "Попробуй профессию у взрослого из своего города",
    lead: "Выбери, что интересно, — подберём короткую пробу и отправим запрос взрослому. Без регистрации.",
    q_interest: "Что тебе интересно попробовать?",
    grade: "Твой класс",
    time: "Сколько времени есть?",
    time_1: "До 1 часа", time_3: "До 3 часов", time_any: "Неважно",
    find: "Подобрать пробы",
    need_interest: "Выбери, что тебе интересно.",
    need_grade: "Выбери свой класс.",
    test_data: "Сейчас в базе тестовые пробы для демонстрации. Реальные пробы появятся после согласия взрослых.",
    results_title: "Пробы для тебя",
    results_sub: "Подобрали по твоему выбору. Сверху — самые подходящие.",
    alt_label: "Тоже может подойти",
    empty: "Подходящих проб сейчас нет. Попробуй другой интерес или больше времени.",
    change: "Изменить выбор",
    want: "Хочу попробовать",
    test_badge: "тестовая",
    what: "Что сделать", success: "Что считается успехом", question: "Вопрос, который стоит задать",
    who: "Кто взрослый", where: "Где и когда", adult_reply: "Ответ взрослого",
    request_title: "Запрос взрослому",
    request_sub: "Мы отправим взрослому короткое сообщение с твоим ником и классом. Он подтвердит или откажется.",
    nick: "Как тебя назвать?",
    nick_hint: "Имя или ник. Не пиши телефон, фамилию и адрес.",
    send: "Отправить запрос", sending: "Отправляем…",
    sent: "Запрос отправлен взрослому! Ответ появится здесь.",
    sent_manual: "Заявка принята. Команда «Сынамы» передаст её взрослому — ответ появится здесь.",
    nav_home: "Подбор", nav_mine: "Мои пробы",
    mine_title: "Мои пробы",
    mine_empty: "Здесь появятся пробы, на которые ты отправишь запрос.",
    passport_title: "Паспорт проб",
    passport_note: "Каждая пройденная проба, подтверждённая наставником, — запись с QR-кодом. Покажи её в школе, колледже или родителям.",
    passport_open: "Открыть запись с QR",
    passport_by_adult: "Подтвердил наставник",
    passport_by_student: "Встречу подтвердил наставник",
    adult_feedback: "Отзыв наставника",
    from_qr: "Ты открыл пробу по QR-плакату организации.",
    mine_note: "Список хранится только на этом телефоне.",
    refresh: "Обновить статус",
    offline: "Нет интернета — показана сохранённая версия.",
    cancel: "Отменить запрос", cancel_confirm: "Точно отменить запрос?",
    waiting: "Обычно взрослые отвечают в течение дня. Загляни сюда позже.",
    waiting_manual: "Взрослый пока не подключил Telegram, поэтому заявку ему передаёт команда. Обычно это занимает до суток.",
    result_q: "Получилось пройти пробу?",
    yes: "Да", no: "Нет",
    liked_q: "Понравилось направление?",
    liked_yes: "Да, хочу ещё", liked_no: "Не моё",
    feedback: "Пара слов о пробе",
    feedback_hint: "Необязательно. Без телефонов и ссылок.",
    save: "Сохранить",
    saved: "Спасибо! Вот что можно попробовать дальше.",
    next_title: "Что попробовать дальше",
    another: "Подобрать другую пробу",
    erase: "Удалить мои данные",
    erase_confirm: "Удалить ник и отзыв с сервера? Это нельзя отменить.",
    erased: "Данные удалены.",
    install: "Установить",
    grade_suffix: "класс",
    not_found: "Проба не найдена.",
    err: {
      probe_full: "На эту пробу уже нет мест — выбери другую.",
      grade_not_allowed: "Эта проба не для твоего класса.",
      no_personal_data: "Не пиши телефон, почту или ссылки — это небезопасно.",
      too_many_requests: "Слишком много запросов с этой сети. Подожди 10 минут.",
      probe_busy: "На эту пробу сейчас много запросов. Попробуй через час или выбери другую.",
      transition_not_allowed: "Это действие сейчас недоступно — обнови статус.",
      contact_not_found: "Запрос не найден.",
      probe_not_found: "Проба не найдена.",
      validation: "Проверь поле: ник от 2 до 30 символов.",
      network: "Нет связи с сервером. Проверь интернет.",
      generic: "Что-то пошло не так. Попробуй ещё раз."
    }
  },
  kk: {
    lang_switch: "Русский",
    city: "Орал",
    tagline: "Мамандықты өз қалаңдағы ересекпен бірге байқап көр",
    lead: "Не қызық екенін таңда — қысқа сынама іріктеп, ересекке сұраныс жібереміз. Тіркелусіз.",
    q_interest: "Не істеп көргің келеді?",
    grade: "Сыныбың",
    time: "Қанша уақытың бар?",
    time_1: "1 сағатқа дейін", time_3: "3 сағатқа дейін", time_any: "Маңызды емес",
    find: "Сынама іріктеу",
    need_interest: "Саған не қызық екенін таңда.",
    need_grade: "Сыныбыңды таңда.",
    test_data: "Қазір базада көрсетуге арналған сынақ сынамалар бар. Нақты сынамалар ересектер келіскен соң қосылады.",
    results_title: "Саған арналған сынамалар",
    results_sub: "Таңдауың бойынша іріктедік. Ең сәйкестері жоғарыда.",
    alt_label: "Бұл да сай келуі мүмкін",
    empty: "Қазір сай сынама жоқ. Басқа қызығушылықты не көбірек уақытты таңдап көр.",
    change: "Таңдауды өзгерту",
    want: "Байқап көргім келеді",
    test_badge: "сынақ",
    what: "Не істеу керек", success: "Сәттілік неде", question: "Қоюға тұрарлық сұрақ",
    who: "Ересек кім", where: "Қайда және қашан", adult_reply: "Ересектің жауабы",
    request_title: "Ересекке сұраныс",
    request_sub: "Ересекке лақап атың мен сыныбың жазылған қысқа хабарлама жібереміз. Ол растайды немесе бас тартады.",
    nick: "Сені қалай атайық?",
    nick_hint: "Атың немесе лақап атың. Телефон, тегің мен мекенжайыңды жазба.",
    send: "Сұраныс жіберу", sending: "Жіберілуде…",
    sent: "Сұраныс ересекке жіберілді! Жауабы осында шығады.",
    sent_manual: "Өтінім қабылданды. «Сынама» командасы оны ересекке жеткізеді — жауабы осында шығады.",
    nav_home: "Іріктеу", nav_mine: "Сынамаларым",
    mine_title: "Менің сынамаларым",
    mine_empty: "Сұраныс жіберген сынамаларың осында көрінеді.",
    passport_title: "Сынамалар паспорты",
    passport_note: "Тәлімгер растаған әр өткен сынама — QR-коды бар жазба. Оны мектепте, колледжде немесе ата-анаңа көрсет.",
    passport_open: "QR-коды бар жазбаны ашу",
    passport_by_adult: "Тәлімгер растады",
    passport_by_student: "Кездесуді тәлімгер растады",
    adult_feedback: "Тәлімгердің пікірі",
    from_qr: "Сен сынаманы ұйымның QR-плакаты арқылы аштың.",
    mine_note: "Тізім тек осы телефонда сақталады.",
    refresh: "Мәртебені жаңарту",
    offline: "Интернет жоқ — сақталған нұсқа көрсетілді.",
    cancel: "Сұранысты болдырмау", cancel_confirm: "Сұранысты шынымен болдырмайсың ба?",
    waiting: "Әдетте ересектер бір күн ішінде жауап береді. Кейінірек қара.",
    waiting_manual: "Ересек әлі Telegram-ды қоспаған, сондықтан өтінімді оған команда жеткізеді. Әдетте бір тәулікке дейін.",
    result_q: "Сынамадан өте алдың ба?",
    yes: "Иә", no: "Жоқ",
    liked_q: "Бағыт ұнады ма?",
    liked_yes: "Иә, тағы қалаймын", liked_no: "Менікі емес",
    feedback: "Сынама туралы бірер сөз",
    feedback_hint: "Міндетті емес. Телефон мен сілтемесіз.",
    save: "Сақтау",
    saved: "Рахмет! Әрі қарай мынаны байқап көруге болады.",
    next_title: "Әрі қарай не байқап көруге болады",
    another: "Басқа сынама іріктеу",
    erase: "Деректерімді жою",
    erase_confirm: "Лақап атың мен пікіріңді серверден жою керек пе? Мұны қайтару мүмкін емес.",
    erased: "Деректер жойылды.",
    install: "Орнату",
    grade_suffix: "сынып",
    not_found: "Сынама табылмады.",
    err: {
      probe_full: "Бұл сынамада орын қалмады — басқасын таңда.",
      grade_not_allowed: "Бұл сынама сенің сыныбыңа арналмаған.",
      no_personal_data: "Телефон, пошта не сілтеме жазба — бұл қауіпті.",
      too_many_requests: "Бұл желіден сұраныс тым көп. 10 минут күте тұр.",
      probe_busy: "Бұл сынамаға қазір сұраныс көп. Бір сағаттан кейін қайтала немесе басқасын таңда.",
      transition_not_allowed: "Бұл әрекет қазір қолжетімсіз — мәртебені жаңарт.",
      contact_not_found: "Сұраныс табылмады.",
      probe_not_found: "Сынама табылмады.",
      validation: "Өрісті тексер: лақап ат 2–30 таңба.",
      network: "Сервермен байланыс жоқ. Интернетті тексер.",
      generic: "Бірдеңе дұрыс болмады. Қайталап көр."
    }
  }
};

var INTERESTS = [
  { id: "hands", ru: ["Сделать руками", "еда, ремонт, мастерские"], kk: ["Қолмен жасау", "тамақ, жөндеу, шеберханалар"],
    icon: '<svg viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#fbf0d6"/><path d="M13 27l9-9m-2-5l7 7-3 3-7-7z" stroke="#b07a00" stroke-width="2.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>' },
  { id: "tech", ru: ["Разобраться в технике", "сайты, данные, теплицы"], kk: ["Техниканы түсіну", "сайттар, деректер, жылыжайлар"],
    icon: '<svg viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#e3f0ec"/><rect x="11" y="13" width="18" height="12" rx="2" stroke="#1f6f5c" stroke-width="2.6" fill="none"/><path d="M16 29h8" stroke="#1f6f5c" stroke-width="2.6" stroke-linecap="round"/></svg>' },
  { id: "people", ru: ["Поговорить с людьми", "медицина, события, сервис"], kk: ["Адамдармен сөйлесу", "медицина, іс-шаралар, қызмет"],
    icon: '<svg viewBox="0 0 40 40"><rect width="40" height="40" rx="12" fill="#f3e6ef"/><path d="M11 14h14a3 3 0 013 3v5a3 3 0 01-3 3h-7l-5 4v-4h-2a3 3 0 01-3-3v-5a3 3 0 013-3z" stroke="#8a3d6e" stroke-width="2.4" fill="none" stroke-linejoin="round"/></svg>' }
];

// ---------- хранилище на телефоне ----------
function loadStore() {
  var base = { lang: null, grade: null, maxHours: null, nick: "", contacts: [], cache: {}, tried: [] };
  try { var s = JSON.parse(localStorage.getItem(STORE_KEY) || "{}"); for (var k in s) base[k] = s[k]; } catch (e) {}
  return base;
}
var store = loadStore();
function save() { try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); } catch (e) {} }
if (!store.lang) store.lang = /^kk/i.test(navigator.language || "") ? "kk" : "ru";

// Состояние текущего сеанса (не сохраняется).
var ui = { interest: null, results: null, probes: {}, next: {}, flash: null, offline: false };

function tr(key) { var d = I18N[store.lang]; return (d && d[key]) || I18N.ru[key] || key; }
function errText(code) { return I18N[store.lang].err[code] || I18N[store.lang].err.generic; }
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
  });
}

// ---------- сеть ----------
function api(path, opts) {
  opts = opts || {};
  var init = { method: opts.method || "GET", headers: { "Content-Type": "application/json" } };
  if (opts.body) init.body = JSON.stringify(opts.body);
  return fetch(API + path, init).then(function (res) {
    ui.offline = res.headers.get("X-Synama-Offline") === "1";
    return res.json().catch(function () { return null; }).then(function (data) {
      if (!res.ok) {
        var code = (data && data.error) || (res.status === 422 ? "validation" : "generic");
        throw { code: code };
      }
      return data;
    });
  }, function () { throw { code: "network" }; });
}

function remember(items) { (items || []).forEach(function (p) { ui.probes[p.id] = p; }); }

// ---------- отрисовка ----------
var app = document.getElementById("app");

function setView(html, focus) {
  app.innerHTML = html;
  if (focus !== false) { window.scrollTo(0, 0); app.focus({ preventScroll: true }); }
  document.documentElement.lang = store.lang;
  document.getElementById("lang").textContent = tr("lang_switch");
  var page = location.hash.indexOf("#/mine") === 0 || location.hash.indexOf("#/card") === 0 ? "mine" : "home";
  var navs = document.querySelectorAll("[data-nav]");
  for (var i = 0; i < navs.length; i++) {
    var n = navs[i], isMine = n.getAttribute("data-nav") === "mine";
    n.innerHTML = esc(tr(isMine ? "nav_mine" : "nav_home")) +
      (isMine && store.contacts.length ? ' <span class="count">' + store.contacts.length + "</span>" : "");
    if ((isMine ? "mine" : "home") === page) n.setAttribute("aria-current", "page"); else n.removeAttribute("aria-current");
  }
}

function spinner() { setView('<div class="spinner" role="status" aria-label="…"></div>', false); }

function probeCard(p, opts) {
  opts = opts || {};
  var reasons = (p.reasons || []).map(function (r) { return "<li>" + esc(r) + "</li>"; }).join("");
  return '<article class="probe">' +
    '<div class="pills"><span class="pill">' + esc(p.format_label) + " · " + esc(p.duration_label) + "</span>" +
    '<span class="pill">' + esc(p.district_label) + "</span>" +
    (p.is_test ? '<span class="pill test">' + esc(tr("test_badge")) + "</span>" : "") + "</div>" +
    "<h2>" + esc(p.title) + "</h2>" +
    '<p class="who">' + esc(p.adult_role) + " · " + esc(p.org) + "</p>" +
    '<p class="what">' + esc(p.what_to_do) + "</p>" +
    (reasons ? '<ul class="reasons">' + reasons + "</ul>" : "") +
    (opts.noButton ? "" : '<a class="btn" href="#/request/' + encodeURIComponent(p.id) + '">' + esc(tr("want")) + "</a>") +
    "</article>";
}

// #/ — первый экран
function viewHome() {
  var L = store.lang;
  var interests = INTERESTS.map(function (it) {
    return '<button type="button" class="interest" data-interest="' + it.id + '" aria-pressed="' + (ui.interest === it.id) + '">' +
      it.icon + "<span><b>" + esc(it[L][0]) + "</b><small>" + esc(it[L][1]) + "</small></span></button>";
  }).join("");
  var grades = [7, 8, 9, 10, 11, 12].map(function (g) {
    return '<button type="button" class="chip" data-grade="' + g + '" aria-pressed="' + (store.grade === g) + '">' + g + "</button>";
  }).join("");
  var times = [[1, "time_1"], [3, "time_3"], [null, "time_any"]].map(function (t) {
    return '<button type="button" class="chip" data-hours="' + (t[0] || "") + '" aria-pressed="' + (store.maxHours === t[0]) + '">' + esc(tr(t[1])) + "</button>";
  }).join("");
  setView(
    '<section class="hero"><p class="eyebrow">' + esc(tr("city")) + "</p><h1>" + esc(tr("tagline")) + '</h1><p class="lead">' + esc(tr("lead")) + "</p></section>" +
    '<form id="pick" novalidate>' +
    "<fieldset><legend>" + esc(tr("q_interest")) + '</legend><div class="interests">' + interests + "</div></fieldset>" +
    "<fieldset><legend>" + esc(tr("grade")) + '</legend><div class="chips">' + grades + "</div></fieldset>" +
    "<fieldset><legend>" + esc(tr("time")) + '</legend><div class="chips">' + times + "</div></fieldset>" +
    '<p class="error" role="alert" id="pick-error"></p>' +
    '<button class="cta" type="submit">' + esc(tr("find")) + "</button></form>" +
    '<p class="note">' + esc(tr("test_data")) + "</p>"
  );
}

function findProbes() {
  var err = document.getElementById("pick-error");
  if (!ui.interest) { err.textContent = tr("need_interest"); return; }
  if (!store.grade) { err.textContent = tr("need_grade"); return; }
  var q = "?interest=" + ui.interest + "&grade=" + store.grade + "&lang=" + store.lang +
    (store.maxHours ? "&max_hours=" + store.maxHours : "") +
    (store.tried.length ? "&exclude=" + encodeURIComponent(store.tried.join(",")) : "");
  ui.lastQuery = q;
  spinner();
  api("/api/probes" + q).then(function (data) {
    ui.results = data.items; remember(data.items);
    location.hash = "#/results";
  }, function (e) { viewHome(); document.getElementById("pick-error").textContent = errText(e.code); });
}

// #/results
function viewResults() {
  if (!ui.results) { location.hash = "#/"; return; }
  var primary = ui.results.filter(function (p) { return p.match === "primary"; });
  var alt = ui.results.filter(function (p) { return p.match !== "primary"; });
  var html = '<h1 class="section-title">' + esc(tr("results_title")) + '</h1><p class="muted">' + esc(tr("results_sub")) + "</p>";
  if (!ui.results.length) html += '<p class="empty">' + esc(tr("empty")) + "</p>";
  html += primary.map(function (p) { return probeCard(p); }).join("");
  if (alt.length) html += '<p class="group-label">' + esc(tr("alt_label")) + "</p>" + alt.map(function (p) { return probeCard(p); }).join("");
  html += '<a class="btn secondary" href="#/">' + esc(tr("change")) + "</a>";
  setView(html);
}

// #/request/:id
function viewRequest(id) {
  var p = ui.probes[id];
  if (!p) {
    spinner();
    api("/api/probes/" + encodeURIComponent(id) + "?lang=" + store.lang).then(function (d) {
      ui.probes[id] = d; viewRequest(id);
    }, function (e) { setView('<p class="error">' + esc(errText(e.code)) + '</p><a class="btn secondary" href="#/">' + esc(tr("change")) + "</a>"); });
    return;
  }
  var grades = "";
  if (!store.grade) {
    grades = "<fieldset><legend>" + esc(tr("grade")) + '</legend><div class="chips">' + [7, 8, 9, 10, 11, 12].map(function (g) {
      return '<button type="button" class="chip" data-grade="' + g + '" aria-pressed="false">' + g + "</button>";
    }).join("") + "</div></fieldset>";
  }
  setView(
    '<h1 class="section-title">' + esc(tr("request_title")) + '</h1><p class="muted">' + esc(tr("request_sub")) + "</p>" +
    (ui.source === "qr" ? '<p class="note">' + esc(tr("from_qr")) + "</p>" : "") +
    probeCard(p, { noButton: true }) +
    '<form id="request" class="panel" data-id="' + esc(id) + '" novalidate>' +
    '<label class="field" for="nick">' + esc(tr("nick")) + '<span class="hint">' + esc(tr("nick_hint")) + "</span></label>" +
    '<input id="nick" type="text" maxlength="30" minlength="2" autocomplete="nickname" required value="' + esc(store.nick) + '">' +
    (store.grade ? '<p class="muted" style="margin-top:8px">' + store.grade + " " + esc(tr("grade_suffix")) + "</p>" : grades) +
    '<p class="error" role="alert" id="req-error"></p>' +
    '<button class="cta" type="submit">' + esc(tr("send")) + "</button></form>"
  );
}

function sendRequest(form) {
  var id = form.getAttribute("data-id");
  var nick = document.getElementById("nick").value.trim();
  var err = document.getElementById("req-error");
  if (nick.length < 2) { err.textContent = errText("validation"); return; }
  if (!store.grade) { err.textContent = tr("need_grade"); return; }
  var btn = form.querySelector("button[type=submit]");
  btn.disabled = true; btn.textContent = tr("sending");
  api("/api/contacts", { method: "POST", body: { probe_id: id, nickname: nick, grade: store.grade, lang: store.lang, source: ui.source === "qr" ? "qr" : "app" } })
    .then(function (d) {
      store.nick = nick;
      store.contacts.unshift({ token: d.student_token, probeId: id, title: d.probe.title, created: Date.now() });
      store.cache[d.student_token] = d;
      if (store.tried.indexOf(id) < 0) store.tried.push(id);
      save();
      ui.flash = d.notify_channel === "telegram" ? tr("sent") : tr("sent_manual"); ui.source = null;
      location.hash = "#/card/" + d.student_token;
    }, function (e) {
      err.textContent = errText(e.code); btn.disabled = false; btn.textContent = tr("send");
    });
}

// #/card/:token
function viewCard(token, fresh) {
  var c = store.cache[token];
  if (!c && !fresh) { spinner(); }
  if (c) renderCard(token, c, false, true);  // флеш сохраняем до свежего ответа сервера
  if (!fresh) refreshCard(token);
}

function refreshCard(token) {
  api("/api/contacts/" + encodeURIComponent(token) + "?lang=" + store.lang).then(function (d) {
    store.cache[token] = d; updateTitle(token, d); save();
    if (location.hash === "#/card/" + token) renderCard(token, d, true);
  }, function (e) {
    if (e.code === "network") { ui.offline = true; if (store.cache[token]) renderCard(token, store.cache[token], true); else setView('<p class="error">' + esc(errText("network")) + "</p>"); }
    else setView('<p class="error">' + esc(errText(e.code)) + "</p>");
  });
}

function updateTitle(token, d) {
  store.contacts.forEach(function (c) { if (c.token === token && d.probe) { c.title = d.probe.title; c.status = d.status; c.statusLabel = d.status_label; } });
}

function infoRow(label, value) { return value ? "<div><dt>" + esc(label) + "</dt><dd>" + esc(value) + "</dd></div>" : ""; }

function choice(name, value, label) {
  var id = name + "-" + value;
  return '<input class="choice" type="radio" id="' + id + '" name="' + name + '" value="' + value + '">' +
    '<label class="chip" for="' + id + '">' + esc(label) + "</label>";
}

function renderCard(token, d, keepScroll, keepFlash) {
  var p = d.probe || {};
  var s = d.status;
  var html = "";
  if (ui.flash) { html += '<p class="flash" role="status">' + esc(ui.flash) + "</p>"; }
  if (ui.offline) html += '<p class="note">' + esc(tr("offline")) + "</p>";
  html += '<div class="card-head"><span class="status ' + esc(s) + '">' + esc(d.status_label) + "</span>" +
    "<h1>" + esc(p.title) + '</h1><p class="muted">' + esc(p.adult_role) + " · " + esc(p.org) + "</p></div>";
  if (s === "requested") html += '<p class="note">' + esc(tr(d.delivery === "telegram" ? "waiting" : "waiting_manual")) + "</p>";
  if (d.adult_reply) html += '<div class="reply"><b>' + esc(tr("adult_reply")) + "</b>" + esc(d.adult_reply) + "</div>";
  html += '<dl class="info">' + infoRow(tr("what"), p.what_to_do) + infoRow(tr("success"), p.success) +
    infoRow(tr("question"), p.question) + infoRow(tr("where"), p.where) +
    infoRow(tr("who"), p.adult_role ? p.adult_role + " · " + p.org + " · " + p.duration_label : "") + "</dl>";
  if (d.passport) html += passportBlock(d);
  html += '<p class="note">' + esc(d.safety) + "</p>";

  var next = ui.next[token];
  if (s === "confirmed" || ((s === "completed" || s === "not_completed" || s === "repeat_invited") && !d.student_feedback && !next)) {
    html += '<form id="result" class="panel" data-token="' + esc(token) + '" novalidate>';
    if (s === "confirmed") html += "<fieldset><legend>" + esc(tr("result_q")) + '</legend><div class="chips">' + choice("done", "1", tr("yes")) + choice("done", "0", tr("no")) + "</div></fieldset>";
    html += "<fieldset><legend>" + esc(tr("liked_q")) + '</legend><div class="chips">' + choice("liked", "1", tr("liked_yes")) + choice("liked", "0", tr("liked_no")) + "</div></fieldset>" +
      '<label class="field" for="feedback">' + esc(tr("feedback")) + '<span class="hint">' + esc(tr("feedback_hint")) + "</span></label>" +
      '<textarea id="feedback" maxlength="300"></textarea>' +
      '<p class="error" role="alert" id="res-error"></p>' +
      '<button class="cta" type="submit" style="margin-top:12px">' + esc(tr("save")) + "</button></form>";
  }
  if (next) {
    html += '<h2 class="section-title" style="margin-top:22px">' + esc(tr("next_title")) + "</h2>" +
      (next.length ? next.map(function (n) { return probeCard(n); }).join("") : '<p class="empty">' + esc(tr("empty")) + "</p>");
  }
  html += '<div class="stack" style="margin-top:16px">';
  if (s === "requested" || s === "confirmed") html += '<button class="btn secondary" data-act="refresh" data-token="' + esc(token) + '">' + esc(tr("refresh")) + "</button>";
  if (s === "declined" || s === "cancelled" || next) html += '<a class="btn" href="#/">' + esc(tr("another")) + "</a>";
  if (s === "requested" || s === "confirmed") html += '<button class="link" data-act="cancel" data-token="' + esc(token) + '">' + esc(tr("cancel")) + "</button>";
  html += '<button class="btn danger-link" data-act="erase" data-token="' + esc(token) + '">' + esc(tr("erase")) + "</button></div>";
  setView(html, !keepScroll);
  if (!keepFlash) ui.flash = null;
}

function sendResult(form) {
  var token = form.getAttribute("data-token");
  var d = store.cache[token];
  var doneEl = form.querySelector("input[name=done]:checked");
  var likedEl = form.querySelector("input[name=liked]:checked");
  var err = document.getElementById("res-error");
  if (d.status === "confirmed" && !doneEl) { err.textContent = tr("result_q"); return; }
  var done = doneEl ? doneEl.value === "1" : d.status !== "not_completed";
  var body = { done: done, liked: likedEl ? likedEl.value === "1" : null,
    feedback: document.getElementById("feedback").value.trim() || null, lang: store.lang, exclude: store.tried };
  var btn = form.querySelector("button[type=submit]"); btn.disabled = true;
  api("/api/contacts/" + encodeURIComponent(token) + "/result", { method: "POST", body: body }).then(function (r) {
    ui.next[token] = r.next; remember(r.next);
    store.cache[token] = r; updateTitle(token, r); save();
    ui.flash = tr("saved"); renderCard(token, r);
  }, function (e) { err.textContent = errText(e.code); btn.disabled = false; });
}

function cardAction(act, token) {
  if (act === "refresh") { refreshCard(token); return; }
  if (act === "cancel") {
    if (!confirm(tr("cancel_confirm"))) return;
    api("/api/contacts/" + encodeURIComponent(token) + "/cancel?lang=" + store.lang, { method: "POST" }).then(function (d) {
      store.cache[token] = d; updateTitle(token, d); save(); renderCard(token, d);
    }, function (e) { alert(errText(e.code)); });
  }
  if (act === "erase") {
    if (!confirm(tr("erase_confirm"))) return;
    api("/api/contacts/" + encodeURIComponent(token), { method: "DELETE" }).then(function () {
      store.contacts = store.contacts.filter(function (c) { return c.token !== token; });
      delete store.cache[token];
      if (!store.contacts.length) store.nick = "";
      save(); forgetOffline(token);
      alert(tr("erased")); location.hash = "#/mine";
    }, function (e) { alert(errText(e.code)); });
  }
}

// Запись «Паспорта проб»: проба прошла, встречу подтвердил наставник, есть QR для проверки.
function passportBlock(d) {
  var p = d.passport;
  return '<div class="passport"><b>✓ ' + esc(tr("passport_title")) + "</b>" +
    '<span class="muted">' + esc(p.verified_by_adult ? tr("passport_by_adult") : tr("passport_by_student")) + "</span>" +
    (d.adult_feedback ? "<p><i>" + esc(tr("adult_feedback")) + ":</i> «" + esc(d.adult_feedback) + "»</p>" : "") +
    '<a class="btn" href="' + esc(p.url) + '">' + esc(tr("passport_open")) + "</a></div>";
}

// Стереть из кэша service worker сохранённые ответы сервера по этой заявке.
function forgetOffline(token) {
  if (!window.caches) return;
  caches.keys().then(function (keys) {
    keys.forEach(function (k) {
      caches.open(k).then(function (cache) {
        cache.keys().then(function (reqs) {
          reqs.forEach(function (r) { if (r.url.indexOf(encodeURIComponent(token)) >= 0 || r.url.indexOf(token) >= 0) cache.delete(r); });
        });
      });
    });
  });
}

// #/mine
function viewMine() {
  var html = '<h1 class="section-title">' + esc(tr("mine_title")) + '</h1><p class="muted">' + esc(tr("mine_note")) + "</p>";
  var stamps = store.contacts.filter(function (c) { var d = store.cache[c.token]; return d && d.passport; });
  if (stamps.length) {
    html += '<div class="passport"><b>✓ ' + esc(tr("passport_title")) + " · " + stamps.length + "</b>" +
      '<span class="muted">' + esc(tr("passport_note")) + "</span>" +
      stamps.map(function (c) { var d = store.cache[c.token];
        return '<a class="list-item" href="' + esc(d.passport.url) + '"><span><b>' + esc(c.title) + "</b></span>" +
          '<span class="arrow" aria-hidden="true">›</span></a>'; }).join("") + "</div>";
  }
  if (!store.contacts.length) html += '<p class="empty">' + esc(tr("mine_empty")) + "</p>";
  html += store.contacts.map(function (c) {
    var cached = store.cache[c.token] || {};
    return '<a class="list-item" href="#/card/' + encodeURIComponent(c.token) + '"><span><b>' + esc(c.title) + "</b>" +
      '<span class="status ' + esc(cached.status || "") + '" style="margin-top:6px">' + esc(cached.status_label || "…") + "</span></span>" +
      '<span class="arrow" aria-hidden="true">›</span></a>';
  }).join("");
  setView(html);
  refreshMine();
}

// Свежие статусы и тексты на выбранном языке: ответ взрослого виден в списке без захода в карточку.
var mineRefreshing = false;
function refreshMine() {
  if (mineRefreshing || !store.contacts.length) return;
  mineRefreshing = true;
  var jobs = store.contacts.map(function (c) {
    return api("/api/contacts/" + encodeURIComponent(c.token) + "?lang=" + store.lang).then(function (d) {
      var old = store.cache[c.token] || {};
      store.cache[c.token] = d; updateTitle(c.token, d);
      return old.status !== d.status || old.status_label !== d.status_label || old.probe && d.probe && old.probe.title !== d.probe.title;
    }, function () { return false; });
  });
  Promise.all(jobs).then(function (changed) {
    mineRefreshing = false; save();
    if (changed.some(Boolean) && location.hash === "#/mine") viewMine();
  });
}

// ---------- маршрутизация и события ----------
function route() {
  var parts = location.hash.replace(/^#\/?/, "").split("/");
  var view = parts[0], arg = parts[1] ? decodeURIComponent(parts[1]) : null;
  if (view === "results") viewResults();
  else if (view === "request" && arg) { if (parts[2] === "qr") ui.source = "qr"; viewRequest(arg); }
  else if (view === "card" && arg) viewCard(arg);
  else if (view === "mine") viewMine();
  else viewHome();
}

document.addEventListener("click", function (e) {
  var t = e.target.closest("button, a");
  if (!t) return;
  if (t.id === "lang") {
    store.lang = store.lang === "ru" ? "kk" : "ru"; save();
    // Тексты проб приходят с сервера на нужном языке — перезапрашиваем.
    ui.probes = {}; ui.next = {};
    if (ui.results && ui.lastQuery) {
      api("/api/probes" + ui.lastQuery.replace(/lang=\w+/, "lang=" + store.lang)).then(function (d) {
        ui.results = d.items; remember(d.items); route();
      }, route);
    } else route();
    return;
  }
  if (t.hasAttribute("data-interest")) {
    ui.interest = t.getAttribute("data-interest");
    pressOnly("[data-interest]", t);
  } else if (t.hasAttribute("data-grade")) {
    store.grade = +t.getAttribute("data-grade"); save();
    pressOnly("[data-grade]", t);
  } else if (t.hasAttribute("data-hours")) {
    store.maxHours = t.getAttribute("data-hours") ? +t.getAttribute("data-hours") : null; save();
    pressOnly("[data-hours]", t);
  } else if (t.hasAttribute("data-act")) {
    cardAction(t.getAttribute("data-act"), t.getAttribute("data-token"));
  }
});

function pressOnly(selector, el) {
  var all = document.querySelectorAll(selector);
  for (var i = 0; i < all.length; i++) all[i].setAttribute("aria-pressed", String(all[i] === el));
  var err = document.getElementById("pick-error"); if (err) err.textContent = "";
}

document.addEventListener("submit", function (e) {
  e.preventDefault();
  if (e.target.id === "pick") findProbes();
  else if (e.target.id === "request") sendRequest(e.target);
  else if (e.target.id === "result") sendResult(e.target);
});

window.addEventListener("hashchange", route);
window.addEventListener("online", function () { if (location.hash.indexOf("#/card/") === 0) route(); });

// Установка на главный экран (Android Chrome).
var installEvt = null;
window.addEventListener("beforeinstallprompt", function (e) {
  e.preventDefault(); installEvt = e;
  var b = document.getElementById("install"); b.textContent = tr("install"); b.hidden = false;
});
document.getElementById("install").addEventListener("click", function () {
  if (!installEvt) return;
  installEvt.prompt(); installEvt = null; this.hidden = true;
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", function () { navigator.serviceWorker.register("sw.js").catch(function () {}); });
}

route();
