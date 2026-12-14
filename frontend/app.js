/* Сынама. Один скрипт без сборщика. В hash лежит маршрут, а не адрес сервера.
 * #/ → #/results → #/request/:id[/qr] → #/card/:token. Список на устройстве в #/mine.
 * Перевод KK требует вычитки носителем перед публикацией.
 */
"use strict";

var API = window.SYNAMA_API || "";
var STORE_KEY = "synama.v1";
var I18N = {
  ru: {
    home: "Подбор",
    mine: "Мои пробы",
    mentor: "Стать наставником",
    how: "Как это работает?",
    privacy: "О личных данных",
    language: "Язык",
    install: "Установить",
    ios: "Чтобы вернуться, выбери в Safari «Поделиться» → «На экран Домой».",
    title: "Попробуй профессию",
    city: "в Уральске",
    lead: "Выбери занятие на пару часов и отправь запрос местному наставнику. Без регистрации.",
    q_interest: "Что тебе интересно?",
    hands: "Своими руками",
    tech: "Техника и IT",
    people: "Общение",
    hands_eg: "Кулинария, ремонт, мастерские",
    tech_eg: "Сайты, данные, технологии",
    people_eg: "Медицина, сервис, события",
    grade: "Твой класс",
    time: "Сколько времени есть?",
    hour: "До 1 часа",
    three: "До 3 часов",
    any: "Неважно",
    find: "Подобрать пробы",
    need_interest: "Выбери интересное тебе занятие.",
    need_grade: "Выбери свой класс.",
    preview: "Демо · временные тестовые пробы.",
    examples: "Пока только тестовые пробы.",
    mixed: "В подборке есть тестовые примеры.",
    intro: "Как устроены пробы",
    details: "Подробнее",
    results: "Пробы для тебя",
    alt: "Ещё варианты",
    elsewhere: "Есть наставник в другом направлении",
    empty: "По этим условиям свободных проб пока нет. Попробуй другое направление или увеличь время.",
    invite: "Знаешь, кто мог бы провести пробу? Отправь ссылку на анкету наставника.",
    share: "Поделиться",
    change: "Изменить выбор",
    back: "Назад",
    want: "Хочу попробовать",
    test: "Тестовая проба",
    real: "Наставник подтвердил участие",
    fallback: "Описание на казахском",
    why: "Почему тебе подходит",
    what: "Что сделать",
    success: "Как понять, что получилось",
    question: "Что спросить у наставника",
    where: "Когда и где",
    map: "Найти адрес в 2ГИС",
    parents: "Поделиться с родителями",
    request: "Запрос наставнику",
    demo: "Это пример. Запрос сохранится в системе, но настоящей встречи не будет.",
    from_qr: "Ты нашёл пробу по плакату организации",
    nick: "Как к тебе обращаться?",
    nick_hint: "Имя или ник, от 2 до 30 символов. Без фамилии, телефона, адреса и ссылок.",
    placeholder: "Например, Айдос",
    disclosure: "Команда и наставник увидят ник и класс. Если устройство общее, убери карточку после отправки.",
    send: "Отправить запрос",
    demo_send: "Отправить тестовый запрос",
    sending: "Отправляем…",
    loading: "Загрузка…",
    active: "Активные",
    history: "История",
    all: "Все",
    mine_empty: "Здесь появятся пробы, на которые ты отправишь запрос.",
    mine_note: "Список сохраняется в этом браузере. При очистке данных или смене телефона он пропадёт.",
    new: "Новое",
    opened_demo: "Тестовая встреча подтверждена. Открыть пробу",
    none: "Здесь пока нет проб.",
    opened: "Наставник подтвердил встречу! Открыть пробу",
    refresh: "Обновить статус",
    offline: "Нет связи. Сохранённые данные могут устареть.",
    cancel: "Отменить запрос",
    cannot: "Не смогу прийти",
    cancel_confirm: "Отменить запрос? Чтобы попробовать снова, понадобится новая заявка.",
    meeting_confirm: "Наставник ждёт тебя. Отменить встречу и освободить место?",
    check: "Проверь ответ вечером или завтра в разделе «Мои пробы» на этом устройстве. Дождись подтверждения перед встречей.",
    manual: "Команда «Сынамы» передаст запрос наставнику.",
    unavailable: "Команда видит запрос в журнале. Доставка наставнику пока не подтверждена.",
    remind: "Напомнить завтра в 18:00",
    event: "Проверить ответ в Сынаме",
    private: "Ссылка открывает твою заявку. Никому её не пересылай и не добавляй в общий календарь.",
    copy: "Скопировать личную ссылку",
    copied: "Скопировано",
    manual_copy: "Скопируй текст",
    storage: "Браузер не сохраняет данные. Скопируй личную ссылку, чтобы вернуться.",
    passport: "Паспорт проб",
    passport_open: "Показать QR",
    verified: "Прохождение подтвердил наставник",
    self: "Прохождение отмечено только школьником",
    comment: "Отзыв наставника",
    after: "Отметь после пробы",
    result: "Получилось пройти пробу?",
    yes: "Да",
    no: "Нет",
    liked: "Понравилось направление?",
    again: "Да, хочу ещё",
    other: "Не моё",
    feedback: "Пара слов о пробе",
    optional: "Необязательно. Без телефонов и ссылок.",
    save: "Сохранить",
    saved: "Ответ сохранён",
    next: "Что попробовать дальше",
    another: "Подобрать другую пробу",
    forget: "Убрать с устройства",
    forget_confirm: "Убрать пробу с этого устройства? Запрос останется на сервере. Для доступа сохрани личную ссылку.",
    erase: "Удалить данные этой пробы",
    erase_all: "Удалить данные всех проб",
    erase_confirm: "Отменить активную встречу, удалить ник, ответы и паспорт на сервере и этом устройстве? Вернуть их не получится.",
    all_confirm: "Удалить все заявки из этого списка на телефоне и сервере? Активные встречи отменятся. Отменить удаление нельзя.",
    failed: "Не все данные удалены с сервера. Проверь интернет и повтори удаление для оставшихся проб.",
    erased: "Данные этой пробы удалены.",
    step_one: "Выбери занятие, класс и время. Узнай, что сможешь сделать за одну короткую пробу в Уральске.",
    step_two: "Отправь запрос с ником. Наставник сможет подтвердить встречу и указать место и время. Проверь ответ в «Моих пробах».",
    step_three: "Обсуди встречу с родителями. Встречайся днём в организации или по видео. После пробы отметь результат и получи новую подборку.",
    examples_note: "Тестовые карточки показывают, как устроен сервис. В них нет записи к реальному наставнику.",
    privacy_note: "Сервер хранит ник, класс, язык, пробу, статус и ответы. Для передачи запроса команда может использовать Telegram. Не сообщай фамилию, адрес и контакты.",
    privacy_erase: "В карточке можно убрать запись с телефона или удалить личные данные и на сервере. Обезличенная статистика останется. Уже пересланные сообщения и сохранённые копии у других людей сайт удалить не может.",
    privacy_share: "По личной ссылке можно изменить заявку. Ссылка паспорта доступна каждому, кому ты её покажешь. Карты получают адрес только при нажатии на кнопку поиска.",
    probe_changed: "Условия изменились. Обнови карточку и проверь их перед отправкой.",
    probe_full: "На эту пробу уже нет мест. Посмотри другие варианты.",
    grade_not_allowed: "Эта проба для других классов.",
    no_personal_data: "Убери телефон, почту или ссылку. Наставнику они не нужны.",
    too_many_requests: "Слишком много запросов с этой сети. Подожди 10 минут.",
    probe_busy: "Много запросов. Попробуй через час или выбери другую пробу.",
    transition_not_allowed: "Это действие сейчас недоступно. Обнови статус.",
    contact_not_found: "Запрос не найден.",
    probe_not_found: "Проба недоступна. Выбери другую.",
    validation: "Укажи имя или ник от 2 до 30 символов.",
    network: "Нет связи с сервером. Проверь интернет и повтори попытку.",
    generic: "Не получилось. Попробуй ещё раз."
  },
  kk: {
    home: "Таңдау",
    mine: "Сынамаларым",
    mentor: "Тәлімгер болу",
    how: "Бұл қалай жұмыс істейді?",
    privacy: "Жеке деректер туралы",
    language: "Тіл",
    install: "Орнату",
    ios: "Қайта кіру үшін Safari-де «Бөлісу» → «Басты экранға қосу» тармағын таңда.",
    title: "Мамандықты сынап көр",
    city: "Оралда",
    lead: "Бірнеше сағатқа іс таңдап, жергілікті тәлімгерге сұраныс жібер. Тіркелудің қажеті жоқ.",
    q_interest: "Саған не қызық?",
    hands: "Қолөнер",
    tech: "Техника мен IT",
    people: "Қарым-қатынас",
    hands_eg: "Аспаздық, жөндеу, шеберхана",
    tech_eg: "Сайттар, деректер, технологиялар",
    people_eg: "Медицина, қызмет, іс-шаралар",
    grade: "Сыныбың",
    time: "Қанша уақытың бар?",
    hour: "1 сағатқа дейін",
    three: "3 сағатқа дейін",
    any: "Бәрібір",
    find: "Сынамаларды табу",
    need_interest: "Қызыққан ісіңді таңда.",
    need_grade: "Сыныбыңды таңда.",
    preview: "Демо · уақытша сынақ мысалдары.",
    examples: "Әзірге тек сынақ мысалдары бар.",
    mixed: "Тізімде сынақ мысалдары бар.",
    intro: "Сынамалар туралы",
    details: "Толығырақ",
    results: "Саған арналған сынамалар",
    alt: "Басқа нұсқалар",
    elsewhere: "Басқа бағытта тәлімгер бар",
    empty: "Осы шарттарға сай бос орын жоқ. Басқа бағыт таңда немесе уақытты ұзарт.",
    invite: "Сынама өткізе алатын адамды білесің бе? Тәлімгер сауалнамасының сілтемесін жібер.",
    share: "Бөлісу",
    change: "Таңдауды өзгерту",
    back: "Артқа",
    want: "Сынап көргім келеді",
    test: "Сынақ мысалы",
    real: "Тәлімгер қатысуын растады",
    fallback: "Сипаттама орысша",
    why: "Неге саған сай",
    what: "Не істеу керек",
    success: "Нәтижені қалай бағалайсың",
    question: "Тәлімгерге қоятын сұрақ",
    where: "Қашан және қайда",
    map: "Мекенжайды 2GIS-тен табу",
    parents: "Ата-анаға жіберу",
    request: "Тәлімгерге сұраныс",
    demo: "Бұл мысал. Сұраныс жүйеде сақталады, шынайы кездесу болмайды.",
    from_qr: "Сынаманың QR-кодын мына ұйымның плакатынан таптың",
    nick: "Саған қалай жүгінуге болады?",
    nick_hint: "Атың немесе лақап атың, 2–30 таңба. Тегіңді, телефоныңды, мекенжай мен сілтемені жазба.",
    placeholder: "Мысалы, Айдос",
    disclosure: "Команда мен тәлімгер лақап атыңды және сыныбыңды көреді. Ортақ құрылғыда сұраныстан кейін карточканы алып таста.",
    send: "Сұраныс жіберу",
    demo_send: "Сынақ сұранысын жіберу",
    sending: "Жіберілуде…",
    loading: "Жүктелуде…",
    active: "Белсенді",
    history: "Тарих",
    all: "Барлығы",
    mine_empty: "Сұраныс жіберген сынамаларың осында болады.",
    mine_note: "Тізім осы браузерде сақталады. Деректерді тазаласаң немесе телефонды ауыстырсаң, тізім жоғалады.",
    new: "Жаңа",
    opened_demo: "Сынақ кездесуі расталды. Сынамамен танысу",
    none: "Әзірге сынамалар жоқ.",
    opened: "Тәлімгер кездесуді растады! Сынаманы ашу",
    refresh: "Күйін жаңарту",
    offline: "Байланыс жоқ. Сақталған деректер ескірген болуы мүмкін.",
    cancel: "Сұранысты қайтарып алу",
    cannot: "Келе алмаймын",
    cancel_confirm: "Сұраныстан бас тартасың ба? Қайтадан сұраныс жіберу керек болады.",
    meeting_confirm: "Тәлімгер сені күтіп отыр. Кездесуден бас тартып, орынды босатасың ба?",
    check: "Жауапты кешке немесе ертең осы құрылғыдағы «Сынамаларым» бөлімінен қара. Кездесуге барар алдында растауды күт.",
    manual: "«Сынама» тобы сұранысты тәлімгерге жеткізеді.",
    unavailable: "Команда сұранысты журналдан көреді. Тәлімгерге жеткені әлі расталмады.",
    remind: "Ертең сағат 18:00-де еске салу",
    event: "Сынамадағы жауапты тексеру",
    private: "Сілтеме арқылы сұранысыңды көруге болады. Оны ешкімге жіберме және ортақ күнтізбеге қоспа.",
    copy: "Жеке сілтемені көшіру",
    copied: "Көшірілді",
    manual_copy: "Мәтінді көшір",
    storage: "Браузер деректерді сақтамайды. Қайта кіру үшін жеке сілтемені көшір.",
    passport: "Сынама төлқұжаты",
    passport_open: "QR-кодты көрсету",
    verified: "Сынамадан өткеніңді тәлімгер растады",
    self: "Өткенін тек оқушы белгіледі",
    comment: "Тәлімгер пікірі",
    after: "Сынамадан кейін белгіле",
    result: "Сынамадан өттің бе?",
    yes: "Иә",
    no: "Жоқ",
    liked: "Бағыт ұнады ма?",
    again: "Иә, тағы көремін",
    other: "Маған ұнамады",
    feedback: "Сынама туралы пікір",
    optional: "Міндетті емес. Телефон мен сілтемені жазба.",
    save: "Сақтау",
    saved: "Жауап сақталды",
    next: "Келесі сынамалар",
    another: "Басқа сынама таңдау",
    forget: "Құрылғыдан алып тастау",
    forget_confirm: "Сынаманы құрылғыдан алып тастайсың ба? Сұраныс серверде қалады. Жеке сілтемені сақтап ал.",
    erase: "Осы сынама деректерін жою",
    erase_all: "Барлық сынама деректерін жою",
    erase_confirm: "Белсенді кездесуден бас тартып, лақап атыңды, жауаптар мен төлқұжатты серверден және құрылғыдан біржола жоясың ба?",
    all_confirm: "Осы тізімдегі барлық сұранысты телефон мен серверден жоясың ба? Белсенді кездесулер тоқтатылады. Деректерді қайтару мүмкін емес.",
    failed: "Сервердегі кей деректер жойылмады. Интернетті тексер де, қалған сынамаларды қайта жой.",
    erased: "Осы сынаманың деректері жойылды.",
    step_one: "Істі, сыныбыңды және уақытыңды таңда. Оралда қысқа сынамада не істей алатыныңды біл.",
    step_two: "Лақап атпен сұраныс жібер. Тәлімгер кездесуді растап, орны мен уақытын жаза алады. Жауапты «Сынамаларым» бөлімінен қара.",
    step_three: "Кездесуді ата-анаңмен талқыла. Күндіз ұйымда немесе бейнебайланыста кездес. Кейін нәтижені белгілеп, жаңа ұсыныстар ал.",
    examples_note: "Сынақ мысалдары сервистің жұмысын көрсетеді. Олар шынайы тәлімгерге жазбайды.",
    privacy_note: "Серверде лақап ат, сынып, тіл, сынама, күйі және жауаптар сақталады. Команда сұранысты Telegram арқылы жеткізе алады. Тегіңді, мекенжайыңды және байланыс деректеріңді жазба.",
    privacy_erase: "Карточкадан жазбаны тек телефоннан немесе жеке деректерді серверден де жоя аласың. Иесіз статистика қалады. Сайт бұрын жіберілген хабарламалар мен өзге адамдар сақтаған көшірмелерді жоя алмайды.",
    privacy_share: "Жеке сілтемемен сұранысты өзгертуге болады. Төлқұжат сілтемесі оны алған адамға ашық. Карта мекенжайды іздеу батырмасын басқанда ғана алады.",
    probe_changed: "Шарттар өзгерді. Жібермес бұрын карточканы жаңартып, шарттарды тексер.",
    probe_full: "Бос орын қалмады. Басқа нұсқаны қара.",
    grade_not_allowed: "Сынама басқа сыныптарға арналған.",
    no_personal_data: "Телефон, электрондық пошта немесе сілтемені алып таста. Олар тәлімгерге қажет емес.",
    too_many_requests: "Осы желіден тым көп сұраныс түсті. 10 минут күт.",
    probe_busy: "Сұраныс көп. Бір сағаттан кейін қайтала немесе басқа сынама таңда.",
    transition_not_allowed: "Бұл әрекет қазір қолжетімсіз. Күйін жаңарт.",
    contact_not_found: "Сұраныс табылмады.",
    probe_not_found: "Сынама қолжетімсіз. Басқасын таңда.",
    validation: "2–30 таңбадан тұратын ат немесе лақап ат жаз.",
    network: "Сервермен байланыс жоқ. Интернетті тексеріп, қайтала.",
    generic: "Қате шықты. Қайталап көр."
  }
};

const $ = id => document.getElementById(id);
const app = $("app");
const interests = ["hands", "tech", "people"];
const active = c => ["confirmed", "requested"].includes(c.status);
const ui = {page: 0, probes: Object.create(null), filter: "all", loading: {}, drafts: {}, stale: false};
const store = {grade: null, maxHours: null, contacts: [], cache: {}, tried: [], nick: ""};
try { Object.assign(store, JSON.parse(localStorage.getItem(STORE_KEY))); } catch (_) {}
if (!["ru", "kk"].includes(store.lang)) store.lang = /^kk/i.test(navigator.language) ? "kk" : "ru";
function save() {
  try { localStorage.setItem(STORE_KEY, JSON.stringify(store)); }
  catch (_) { ui.storageError = true; }
}
const tr = key => I18N[store.lang][key];
const esc = x => String(x == null ? "" : x).replace(/[&<>"']/g, c =>
  ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
const err = e => Object.prototype.hasOwnProperty.call(I18N.ru, e.code) ? tr(e.code) : tr("generic");
const on = (name, fn) => window.addEventListener(name, fn);
const icon = name => {
  const paths = {
    home:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM16 8l-2 6-6 2 2-6Z",
    mine:"M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1Z",
    out:"M6 18 18 6M7 6h11v11", arrow:"M4 12h16m-7-7 7 7-7 7", back:"M20 12H4m7 7-7-7 7-7",
    info:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 11v5m0-9v.3",
    clock:"M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 6v6l4 2",
    grade:"m2 9 10-5 10 5-10 5Zm4 2v6q6 5 12 0v-6m4-2v7",
    tick:"m5 12 5 5 9-10"
  };
  return `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
};

async function api(path, method = "GET", body) {
  const opts = {method};
  if (body) {
    opts.body = JSON.stringify(body);
    opts.headers = {"Content-Type": "application/json"};
  }
  let r;
  try { r = await fetch(API + path, opts); } catch (_) { throw {code:"network"}; }
  const data = await r.json().catch(() => null);
  if (!r.ok || !data) throw {code: (data && data.error) || "generic"};
  if (r.headers.get("X-Synama-Offline")) data.stale = true;
  return data;
}
function remember(items) { items.forEach(p => { ui.probes[p.id] = p; }); }
function fresh() { return !ui.stale && navigator.onLine; }
function header() {
  const count = fresh() ? store.contacts.filter(c => c.unread).length : 0;
  document.title = (count ? "("+count+") " : "") + "Сынама";
  document.documentElement.lang = store.lang;
  $("languages").setAttribute("aria-label", tr("language"));
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === store.lang));
  document.querySelectorAll("[data-nav]").forEach(a => {
    const key = a.dataset.nav;
    a.innerHTML = icon(key) + tr(key) + (key === "mine" && count ? `<b class="count">${count}</b>` : "");
    if (key === ui.nav) a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  });
  ["partner", "partner-mobile"].forEach(id => {
    $(id).innerHTML = tr("mentor") + icon("out");
    $(id).href = "/partner?lang=" + store.lang;
  });
  ["how", "privacy", "install"].forEach(id => $(id).textContent = tr(id));
  $("install").hidden = !ui.install || !store.contacts.length;
}
function render(html, focus = true) {
  app.innerHTML = html;
  header();
  if (!focus) return;
  window.scrollTo(0, 0);
  const h = app.querySelector("h1") || app;
  h.tabIndex = -1;
  h.focus({preventScroll:true});
  $("live").textContent = h.innerText.replace(/\s+/g," ");
}
const statusLine = stale => stale ? `<p class="notice">${tr("offline")}</p>` : "";
const back = (url = "#/", key = "back") => `<a class="back" href="${url}">${icon("back")}${tr(key)}</a>`;
const errorBox = '<p class="error" id="error" role="alert"></p>';
const action = (key, act = key, type = "soft") =>
  `<button type="button" data-act="${act}" class="${type}">${tr(key)}</button>`;
const change = () => `<a class="soft" href="#/">${tr("change")}</a>`;
const loading = () => render(`<p class="loading" role="status">${tr("loading")}</p>`, false);
const warn = text => { if ($("error")) $("error").textContent = text; };
const another = () => `<a class="cta" href="#/">${tr("another")}${icon("arrow")}</a>`;

function options(name, items, selected, className = "") {
  return `<div class="choices ${className}">${items.map(([value, text]) =>
    `<button type="button" data-pick="${name}" data-value="${value}" aria-pressed="${selected === value}">${text}</button>`).join("")}</div>`;
}
function grades() {
  return `<fieldset><legend>${icon("grade")}${tr("grade")}</legend>
    ${options("grade", [7,8,9,10,11,12].map(g => [g,g]), store.grade, "grades")}</fieldset>`;
}
function notice() {
  if (!$("updates")) return;
  const c = store.contacts.find(c => c.unread && c.status === "confirmed");
  $("updates").innerHTML = !fresh() ? statusLine(true) : c ?
    `<a class="success" href="#/card/${esc(c.token)}">${icon("tick")}${tr(store.cache[c.token].probe.is_test ? "opened_demo" : "opened")}</a>` : "";
}
function metaNote() {
  const m = ui.meta;
  if (!$("note")) return;
  const key = !m ? "intro" : m.preview ? "preview" : !m.has_real ? "examples" : m.data_note ? "mixed" : "intro";
  $("note").innerHTML = icon("info") + `<span>${tr(key)} <a href="#/about">${tr("details")}</a></span>`;
}
function home() {
  const titles = `<span>${tr("city")}<svg viewBox="0 0 240 14" preserveAspectRatio="none" aria-hidden="true">
    <path d="M3 11Q82-3 238 8Q105 4 5 14Z" fill="#ffd34a" stroke="#ffd34a" stroke-width="2"/></svg></span>`;
  const heading = store.lang === "ru" ? tr("title")+"<br>"+titles : titles+"<br>"+tr("title");
  const cards = interests.map(k => [k, `<img src="${k}.svg" alt=""><span><strong>${tr(k)}</strong>
    <small>${tr(k+"_eg")}</small></span><i>${icon("tick")}</i>`]);
  render(`<div id="updates"></div><section class="hero"><div><h1>${heading}</h1>
    <p>${tr("lead")}</p></div><img src="oral.svg" width="530" height="254" alt=""></section>
    <form id="pick" class="panel" novalidate><fieldset><legend>${tr("q_interest")}</legend>
    ${options("interest", cards, store.interest, "interests")}</fieldset>
    <div class="criteria">${grades()}<fieldset><legend>${icon("clock")}${tr("time")}</legend>
    ${options("maxHours", [[1,tr("hour")],[3,tr("three")],[0,tr("any")]], store.maxHours || 0, "times")}</fieldset></div>
    ${errorBox}<div class="go"><div id="note"></div>
    <button type="submit" class="cta">${tr("find")}${icon("arrow")}</button></div></form>`);
  metaNote(); notice(); refreshMine();
  const lang = store.lang;
  api("/api/meta?lang=" + lang).then(m => {
    if (lang !== store.lang) return;
    ui.meta = {preview: m.preview, has_real: m.has_real, data_note: !!m.data_note};
    metaNote();
    if (m.stale) { ui.stale = true; notice(); }
  }).catch(() => { ui.stale = true; notice(); });
}
function badge(p) {
  return `<span class="tag ${p.is_test ? "demo" : "real"}">${tr(p.is_test ? "test" : "real")}</span>` +
    (p.fallback_lang ? ` <small>${tr("fallback")}</small>` : "");
}
function probe(p, link = true) {
  const why = (p.reasons || []).map(r => `<li>${icon("tick")}${esc(r)}</li>`).join("");
  return `<article class="panel probe">${badge(p)}
    <h2>${esc(p.title)}</h2><p class="muted">${esc(p.adult_role)} · ${esc(p.org)}</p>
    <b class="facts">${esc([p.duration_label,p.format_label,p.district_label].join(" · "))}</b>
    <p>${esc(p.what_to_do)}</p>
    ${why ? `<div class="why"><strong>${tr("why")}</strong><ul>${why}</ul></div>` : ""}
    ${link ? `<a class="cta" href="#/request/${encodeURIComponent(p.id)}">${tr("want")}${icon("arrow")}</a>` : ""}</article>`;
}
function group(items, key) {
  return items.length ? (key ? `<h2 class="group">${tr(key)}</h2>` : "") +
    `<div class="grid">${items.map(p => probe(p)).join("")}</div>` : "";
}
function empty() {
  return `<div class="panel"><p>${tr("empty")}</p><div class="actions">
    ${interests.map(k => action(k, k)).join("")}</div>
    <p>${tr("invite")}</p>${action("share","invite")}</div>`;
}
function query(extra) {
  const ids = store.tried.concat(extra || []).reverse().join(",").slice(0, 990);
  return "/api/probes?grade=" + store.grade + "&lang=" + store.lang +
    (store.interest ? "&interest=" + store.interest : "") + (store.maxHours ? "&max_hours=" + store.maxHours : "") +
    (ids ? "&exclude=" + encodeURIComponent(ids) : "");
}
async function results() {
  if (!store.interest || !store.grade) { location.replace("#/"); return; }
  const page = ui.page;
  loading();
  try {
    const d = await api(query());
    if (page !== ui.page) return;
    const other = d.real_elsewhere || [];
    remember(d.items.concat(other));
    const primary = d.items.filter(p => p.match === "primary");
    const alt = d.items.filter(p => p.match !== "primary");
    render(`<section class="screen">${back("#/","change")}<h1>${tr("results")}</h1>
      ${statusLine(d.stale)}${group(primary)}${group(alt, "alt")}${group(other, "elsewhere")}
      ${d.items.length ? "" : empty()}${errorBox}</section>`);
  } catch (e) { if (page === ui.page) failure(e); }
}
function failure(e) {
  render(`<section class="screen slim"><h1>${err(e)}</h1><div class="actions">${change()}${action("refresh")}</div></section>`);
}

// Запрос и варианты замены. Код с плаката относится только к текущему маршруту.
async function request(id, qr) {
  const page = ui.page;
  let p = ui.probes[id];
  if (!p) {
    loading();
    try {
      p = await api("/api/probes/" + encodeURIComponent(id) + "?lang=" + store.lang);
      if (page !== ui.page) return;
      remember([p]);
    } catch (e) { if (page === ui.page) failure(e); return; }
  }
  const prev = store.contacts.find(c => c.probeId === id && active(store.cache[c.token] || c));
  const label = tr(p.is_test ? "demo_send" : "send");
  render(`<section class="screen">${back(qr || !store.interest ? "#/" : "#/results")}
    <h1>${tr("request")}</h1>${statusLine(p.stale)}
    ${qr ? `<p class="notice">${tr("from_qr")} «${esc(p.org)}»</p>` : ""}
    <div class="split">${probe(p,false)}
    <form id="request" class="panel stack" novalidate>
    ${p.is_test ? `<div class="notice">${tr("demo")}</div>` : ""}
    <div><label for="nick">${tr("nick")}</label>
    <input id="nick" autocomplete="off" aria-describedby="hint error" maxlength="30" required
      placeholder="${tr("placeholder")}" value="${esc(ui.drafts.nick == null ? store.nick : ui.drafts.nick)}">
    <small id="hint">${tr("nick_hint")}</small></div>${grades()}
    <small>${tr("disclosure")}</small>${errorBox}
    ${prev ? `<a class="cta" href="#/card/${esc(prev.token)}">${tr("mine")}${icon("arrow")}</a>` :
    `<button type="submit" class="cta">${label}${icon("arrow")}</button>`}</form></div><div id="similar"></div></section>`);
  $("request").onsubmit = async e => {
    e.preventDefault();
    if (prev || ui.sending) return;
    const nickname = $("nick").value.trim().replace(/\s+/g," ");
    if (nickname.length < 2) { warn(tr("validation")); $("nick").focus(); return; }
    if (!store.grade) { warn(tr("need_grade")); return; }
    const btn = $("request").querySelector("[type=submit]");
    ui.sending = true;
    btn.disabled = true; btn.textContent = tr("sending"); warn("");
    try {
      const d = await api("/api/contacts", "POST", {probe_id:id, revision:p.revision || "", nickname, grade:store.grade,
        lang:store.lang, source:qr ? "qr" : "app", demo:!!p.is_test});
      store.nick = nickname;
      put(d.student_token, d, true);
      if (page === ui.page) location.replace("#/card/" + d.student_token);
      else if (ui.nav === "mine" && !ui.token) mine();
    } catch (e) {
      if (page !== ui.page) return;
      btn.disabled = false; btn.textContent = label;
      warn(err(e));
      if (e.code === "probe_changed") {
        delete ui.probes[id]; btn.disabled = true;
        $("similar").innerHTML = action("refresh");
      }
      if (["probe_full","probe_busy","probe_not_found"].includes(e.code)) {
        try {
          const alt = await api(query([id]) + "&limit=2");
          if (page !== ui.page) return;
          remember(alt.items);
          $("similar").innerHTML = alt.items.length ? group(alt.items,"alt") : empty();
          $("error").scrollIntoView({block:"center"});
        } catch (_) { if (page === ui.page) $("similar").innerHTML = change(); }
      }
    } finally { ui.sending = false; }
  };
}

// Только localStorage хранит личные карточки. При обновлении не теряем рекомендации.
function put(token, d, seen) {
  const old = store.cache[token] || {};
  const p = d.probe;
  let c = store.contacts.find(c => c.token === token);
  if (!c) {
    c = {token, probeId:p.id, created:Date.parse(d.created_at) || Date.now()};
    store.contacts.unshift(c);
  }
  if (!d.next && old.next && old.lang === store.lang)
    d.next = old.next.filter(p => !store.tried.includes(p.id));
  if (old.answered || d.next) d.answered = true;
  d.lang = store.lang;
  c.unread = !seen && !!(c.unread || (old.status && (old.status !== d.status ||
    old.delivery !== d.delivery || old.adult_feedback !== d.adult_feedback ||
    (d.passport && d.passport.verified_by_adult && !(old.passport && old.passport.verified_by_adult)))));
  c.status = d.status; c.title = p.title;
  store.cache[token] = d;
  if (["declined","cancelled"].includes(d.status)) store.tried = store.tried.filter(id => id !== p.id);
  else if (!store.tried.includes(p.id)) store.tried.push(p.id);
  save();
}
function removeLocal(token) {
  const prev = store.contacts.find(c => c.token === token);
  store.contacts = store.contacts.filter(c => c.token !== token);
  if (prev && !store.contacts.some(c => c.probeId === prev.probeId))
    store.tried = store.tried.filter(id => id !== prev.probeId);
  store.nick = ""; ui.drafts = {};
  delete store.cache[token]; delete ui.loading[token];
  save();
}
const contactPath = token => "/api/contacts/" + encodeURIComponent(token);
async function reloadContact(token) {
  const page = ui.page, job = {};
  ui.loading[token] = job;
  const d = await api(contactPath(token) + "?lang=" + store.lang);
  if (page !== ui.page || ui.loading[token] !== job) return;
  if (d.erased) removeLocal(token);
  else put(token,d,token === ui.token);
  return d;
}
async function refreshMine() {
  if (!store.contacts.length || ui.busy) return;
  const page = ui.page;
  let offline = false;
  await Promise.all(store.contacts.slice(0,10).map(c => reloadContact(c.token).catch(() => { offline = true; })));
  if (page !== ui.page) return;
  ui.stale = offline;
  header(); notice(); entries();
}
function passportLink(d) { return "/v/" + encodeURIComponent(d.passport.code) + "?lang=" + store.lang; }
function entries() {
  if (!$("entries")) return;
  const list = store.contacts.filter(c => ui.filter === "all" ||
    active(store.cache[c.token] || c) === (ui.filter === "active"));
  if (fresh()) list.sort((a,b) => Number(!!b.unread) - Number(!!a.unread));
  $("entries").innerHTML = statusLine(!fresh()) + list.map(c => {
    const d = store.cache[c.token] || {};
    const date = new Date(c.created).toLocaleDateString(store.lang === "kk" ? "kk-KZ" : "ru-RU");
    return `<article class="panel entry"><a href="#/card/${esc(c.token)}">
      <small>${date}${d.probe && d.probe.is_test ? " · "+tr("test") : ""}</small>
      <h2>${esc(c.title)} ${fresh() && c.unread ? `<span class="tag real">${tr("new")}</span>` : ""}</h2>
      <span>${esc(d.status_label || "…")}</span>${icon("arrow")}</a>
      ${d.student_liked == null ? "" : `<p>${tr(d.student_liked ? "again" : "other")}</p>`}
      ${d.passport ? `<a class="back" href="${passportLink(d)}">${tr("passport")} · ${tr(d.passport.verified_by_adult ? "verified" : "self")}</a>` : ""}</article>`;
  }).join("") + (list.length ? "" : `<p class="panel">${tr(store.contacts.length ? "none" : "mine_empty")}</p>`);
}
function mine() {
  render(`<section class="screen slim stack"><h1>${tr("mine")}</h1>
    <small>${tr("mine_note")}</small>
    ${store.contacts.length ? options("filter",["all","active","history"].map(k => [k,tr(k)]),ui.filter) : ""}
    <div id="entries" class="stack"></div>${errorBox}
    ${another()}${store.contacts.length ? action("erase_all","erase_all","danger") : ""}</section>`);
  entries(); refreshMine();
}
function passport(d) {
  return `<div class="success stack"><strong>${tr("passport")} · ${tr(d.passport.verified_by_adult ? "verified" : "self")}</strong>
    ${d.adult_feedback ? `<div>${tr("comment")} · ${esc(d.adult_feedback)}</div>` : ""}
    <div class="actions"><a class="cta" href="${passportLink(d)}">${tr("passport_open")}</a>${action("share","passport")}</div></div>`;
}
function feedback(d) {
  if (!["confirmed","completed","not_completed","repeat_invited"].includes(d.status)) return "";
  if (d.answered || d.student_feedback || d.student_liked != null)
    return `<div class="notice">${tr("saved")} ${esc(d.student_feedback)}</div>`;
  const pair = (key, yes, no) => `<fieldset><legend>${tr(key)}</legend>${options(key,[[1,tr(yes)],[0,tr(no)]],ui.drafts[key])}</fieldset>`;
  return `<form class="panel stack" id="result"><h2>${tr("after")}</h2>
    ${d.status === "confirmed" ? pair("result","yes","no") : ""}${pair("liked","again","other")}
    <div><label for="feedback">${tr("feedback")}</label>
    <textarea rows="3" maxlength="300" id="feedback" aria-describedby="optional">${esc(ui.drafts.feedback)}</textarea>
    <small id="optional">${tr("optional")}</small></div>
    <p class="error" role="alert" id="res-error"></p><button type="submit" class="cta">${tr("save")}</button></form>`;
}
function plan(d) {
  const p = d.probe;
  if (d.status === "requested") {
    const extra = ["unavailable","manual"].includes(d.delivery) ? tr(d.delivery) : "";
    return `<div class="notice stack">${p.is_test ? tr("demo") : extra + " " + tr("check")}
      <div class="actions">${action("refresh")}${p.is_test ? "" : action("remind")}</div></div>`;
  }
  if (!d.adult_reply && !p.where) return "";
  const street = /(?:ул\.|улиц[аеы]|проспект|пр-т|көшесі|даңғылы|мкр\.?|микрорайон)\s+[^,\n]*?\d+[а-яa-z]?/i;
  const streetInReply = street.exec(d.adult_reply || "");
  const address = streetInReply ? streetInReply[0] : p.where || "";
  const map = !p.is_test && p.district !== "online" && /\d/.test(address) &&
    !/https?:|www\.|онлайн|zoom|@/i.test(address);
  return `<div class="success stack"><h2>${tr("where")}</h2>
    <strong>${esc(d.adult_reply)}</strong>${p.where && p.where !== d.adult_reply ? `<div>${esc(p.where)}</div>` : ""}
    <div class="actions">${map ? `<a class="soft" target="_blank" rel="noreferrer" href="https://2gis.kz/uralsk/search/${encodeURIComponent(address)}">${tr("map")}</a>` : ""}
    ${action("parents")}</div></div>`;
}
function renderCard(d, focus) {
  const p = d.probe;
  const tasks = [["what",p.what_to_do],["success",p.success],["question",p.question]];
  const ios = /iPhone|iPad/.test(navigator.userAgent);
  if (d.next) remember(d.next);
  render(`<section class="screen slim stack">${back("#/mine","mine")}${statusLine(!fresh())}
    <div>${badge(p)}<h1>${esc(p.title)}</h1><p class="muted">${esc(p.adult_role)} · ${esc(p.org)} · ${esc(p.duration_label)}</p></div>
    <strong class="status">${esc(d.status_label)}</strong>${plan(d)}
    ${d.passport ? passport(d) : ""}
    ${ui.storageError ? `<p class="error">${tr("storage")}</p>` : ""}
    ${active(d) ? `<small>${tr("mine_note")} ${tr("private")}</small>
      <div class="actions">${action("copy")}${action(d.status === "confirmed" ? "cannot" : "cancel","cancel","danger")}</div>` : ""}
    ${ios ? `<small>${tr("ios")}</small>` : ""}${errorBox}
    <div class="panel stack">${tasks.map(([k,v]) => `<div><strong>${tr(k)}</strong><div>${esc(v)}</div></div>`).join("")}
    <div class="notice">${esc(d.safety)}</div></div>${feedback(d)}
    ${d.next ? group(d.next,"next") : ""}
    ${!active(d) ? another() : ""}
    <div class="actions">${active(d) ? "" : action("copy")}${action("forget")}${action("erase","erase","danger")}</div>
    </section>`,focus);
}
async function card(token, background) {
  const cached = store.cache[token], page = ui.page;
  if (!background) {
    if (cached) {
      const item = store.contacts.find(c => c.token === token);
      if (item) { item.unread = false; save(); }
      renderCard(cached, true);
    }
    else loading();
  }
  try {
    const d = await reloadContact(token);
    if (!d) return;
    if (d.erased) { location.replace("#/mine"); return; }
    const wasStale = ui.stale;
    ui.stale = false;
    if (ui.dirty || ui.busy) return;
    if (!wasStale && cached && cached.lang === store.lang && cached.updated_at === d.updated_at &&
        cached.status === d.status && cached.delivery === d.delivery && cached.status_label === d.status_label &&
        JSON.stringify(cached.probe) === JSON.stringify(d.probe) &&
        JSON.stringify(cached.passport) === JSON.stringify(d.passport)) return;
    renderCard(d, !cached);
  } catch (e) {
    if (ui.page !== page || ui.busy || ui.dirty) return;
    ui.stale = true;
    if (cached) renderCard(cached,false);
    else failure(e);
  }
}

// При календарном экспорте ссылка остаётся только в файле, для родителей составляем отдельный текст.
function reminderURL(token) {
  // Только локальная метка. В чужом браузере нет ключа заявки.
  const c = store.contacts.find(c => c.token === token);
  return location.origin + (c ? "/#/reminder/" + c.created : "/#/mine");
}
function calendar() {
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate()+1);
  tomorrow.setHours(18,0,0,0);
  const stamp = d => d.toISOString().replace(/[-:]/g,"").slice(0,15)+"Z";
  const lines = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Synama//Oral//EN","BEGIN:VEVENT",
    "UID:"+Date.now()+"@synama","DTSTAMP:"+stamp(new Date()),"DTSTART:"+stamp(tomorrow),"DURATION:PT10M",
    "SUMMARY:"+tr("event"), "DESCRIPTION:"+tr("private")+"\\n"+reminderURL(ui.token),
    "BEGIN:VALARM","ACTION:DISPLAY","TRIGGER:PT0S","DESCRIPTION:"+tr("event"),"END:VALARM",
    "END:VEVENT","END:VCALENDAR",""];
  const body = lines.map(l => l.replace(/(.{32})(?=.)/gu,"$1\r\n ")).join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([body],{type:"text/calendar;charset=utf-8"}));
  a.download = "synama.ics"; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function parentText(d) {
  return [d.probe.title, d.probe.org, d.adult_reply, d.probe.where].filter(Boolean).join("\n");
}
async function share(text, button, privateLink) {
  if (!privateLink && navigator.share) {
    try { await navigator.share({text}); return; }
    catch (e) { if (e.name === "AbortError") return; }
  }
  try {
    await navigator.clipboard.writeText(text);
    const label = button.textContent;
    button.textContent = tr("copied");
    setTimeout(() => button.textContent = label,2000);
  } catch (_) { window.prompt(tr("manual_copy"), text); }
}
async function mutate(act, btn) {
  const token = ui.token, page = ui.page;
  const d = store.cache[token];
  const path = contactPath(token);
  if (act === "erase_all" && !confirm(tr("all_confirm"))) return;
  if (act === "cancel" && !confirm(tr(d.status === "confirmed" ? "meeting_confirm" : "cancel_confirm"))) return;
  if (["forget","erase"].includes(act) && !confirm(tr(act+"_confirm"))) return;
  if (act === "result" && d.status === "confirmed" && ui.drafts.result == null) {
    $("res-error").textContent = tr("result"); return;
  }
  ui.busy = true; btn.disabled = true;
  delete ui.loading[token]; warn("");
  try {
    if (act === "erase_all") {
      ui.loading = {};
      const list = store.contacts.slice();
      for (const c of list) {
        await api(contactPath(c.token), "DELETE");
        removeLocal(c.token);
      }
      store.grade = store.interest = store.maxHours = null; store.tried = []; store.cache = {};
      save(); ui.filter = "all";
      if (ui.page === page) mine();
    } else if (act === "forget" || act === "erase") {
      if (act === "erase") await api(path, "DELETE");
      removeLocal(token);
      if (ui.page === page) location.replace("#/mine");
    } else {
      const result = act === "result";
      const response = result ? await api(path+"/result","POST",{
        done: d.status === "confirmed" ? !!ui.drafts.result : d.status !== "not_completed",
        liked: ui.drafts.liked == null ? null : !!ui.drafts.liked,
        feedback:$("feedback").value.trim() || null, exclude:store.tried.slice(-50), lang:store.lang
      }) : await api(path+"/cancel?lang="+store.lang,"POST");
      put(token,response,true);
      if (ui.page === page) {
        ui.drafts = {}; ui.dirty = ui.stale = false; renderCard(response,true);
      }
    }
  } catch (e) {
    if (ui.page !== page) return;
    if (act === "erase_all") { entries(); warn(tr("failed")); }
    else if (act === "result") $("res-error").textContent = err(e);
    else warn(err(e));
  } finally { ui.busy = false; btn.disabled = false; }
}
function about(privacy) {
  const steps = privacy ? ["privacy_note","privacy_share","privacy_erase","mine_note"] :
    ["step_one","step_two","step_three","examples_note"];
  render(`<section class="screen slim">${back()}<h1>${tr(privacy ? "privacy" : "how")}</h1>
    <div class="panel stack">${steps.map((s,i) => `<div class="step"><b>${i+1}</b>${tr(s)}</div>`).join("")}
    <a href="#/" class="cta">${tr("home")}${icon("arrow")}</a></div></section>`);
}
function route(keepDrafts) {
  if (keepDrafts !== true) { ui.drafts = {}; ui.dirty = false; }
  const [view,arg,origin] = location.hash.replace(/^#\/?/,"").split("/");
  ui.page++; ui.token = null;
  ui.nav = ["mine","card"].includes(view) ? "mine" : "home";
  if (view === "reminder") {
    const local = store.contacts.find(c => String(c.created) === arg);
    location.replace(local ? "#/card/" + local.token : "#/mine");
  } else if (view === "results") results();
  else if (view === "request" && /^[a-zA-Z0-9_-]{1,64}$/.test(arg || "")) request(arg,origin === "qr");
  else if (view === "card" && /^[\w-]{12,80}$/.test(arg || "")) {
    ui.token = arg; card(arg);
  } else if (view === "mine") mine();
  else if (view === "privacy" || view === "about") about(view === "privacy");
  else home();
}
function refresh() {
  if (ui.busy || ui.sending) return;
  if (ui.token && !ui.dirty) card(ui.token,true);
  else if ($("entries") || $("updates")) refreshMine();
}
document.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b || ui.busy || ui.sending) return;
  const {lang, pick, value, act} = b.dataset;
  if (lang && store.lang !== lang) {
    store.lang = lang; ui.probes = Object.create(null); save(); header(); route(true);
  } else if (pick) {
    b.parentElement.querySelectorAll("button").forEach(el => el.setAttribute("aria-pressed",el === b));
    warn("");
    if (pick === "filter") { ui.filter = value; entries(); }
    else if (pick === "result" || pick === "liked") {
      ui.dirty = true; ui.drafts[pick] = +value; $("res-error").textContent = "";
    } else {
      store[pick] = pick === "interest" ? value : +value || null; save();
    }
  } else if (act) {
    const d = store.cache[ui.token];
    if (act === "refresh") { ui.dirty = false; route(true); }
    else if (act === "invite") share(location.origin+"/partner?lang="+store.lang,b);
    else if (act === "copy") share(location.origin+"/#/card/"+ui.token,b,true);
    else if (act === "parents") share(parentText(d),b);
    else if (act === "passport") share(location.origin+passportLink(d),b);
    else if (act === "remind") calendar();
    else if (interests.includes(act)) {
      store.interest = act; save();
      if (location.hash === "#/results") route(); else location.hash = "#/results";
    } else mutate(act,b);
  }
});
app.addEventListener("submit", e => {
  e.preventDefault();
  if (ui.busy || ui.sending) return;
  if (e.target.id === "pick") {
    const key = !store.interest ? "interest" : !store.grade ? "grade" : "";
    if (key) {
      warn(tr("need_" + key)); app.querySelector('[data-pick="'+key+'"]').focus();
    } else location.hash = "#/results";
  } else if (e.target.id === "result") mutate("result", e.target.querySelector("[type=submit]"));
});
app.addEventListener("input",e => {
  ui.drafts[e.target.id] = e.target.value;
  if (e.target.id === "feedback") ui.dirty = true;
});
on("beforeinstallprompt",e => { e.preventDefault(); ui.install = e; header(); });
$("install").onclick = () => {
  if (ui.install) { ui.install.prompt(); ui.install = null; header(); }
};
// Открытая вкладка не должна вернуть удалённые в соседней вкладке данные.
on("storage", e => {
  if (e.key !== STORE_KEY && e.key !== null) return;
  const next = JSON.parse(e.newValue || "{}");
  const cache = next.cache || {};
  const removed = ui.token && store.cache[ui.token] && !cache[ui.token];
  Object.keys(store.cache).forEach(token => { if (!cache[token]) delete ui.loading[token]; });
  store.contacts = next.contacts || []; store.cache = cache;
  store.nick = next.nick || ""; store.tried = next.tried || [];
  if (removed) { ui.drafts = {}; location.replace("#/mine"); return; }
  if (ui.token && cache[ui.token] && !ui.dirty && !ui.busy && cache[ui.token].lang === store.lang)
    renderCard(cache[ui.token],false);
  if ($("nick") && !store.nick && !ui.drafts.nick) $("nick").value = "";
  header(); notice(); entries();
});
on("hashchange",route);
on("online",refresh); on("focus",refresh);
document.addEventListener("visibilitychange",() => { if (!document.hidden) refresh(); });
if ("serviceWorker" in navigator) on("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));
route();
