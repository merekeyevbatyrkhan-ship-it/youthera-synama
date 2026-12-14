// node --test backend/tests/pwa.test.cjs — без браузера, npm и сети.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const read = name => fs.readFileSync(path.join(__dirname, "../../frontend", name), "utf8");

function student() {
  const target = {addEventListener() {}};
  const ctx = vm.createContext({
    window:target, document:{...target, getElementById:() => target},
    localStorage:{getItem:() => null, setItem() {}}, navigator:{language:"kk-KZ"},
    location:{origin:"https://test.invalid"}, Date, Blob, URL
  });
  // Загружаем обработчики, не выполняя только начальный переход на домашний экран.
  vm.runInContext(read("app.js").replace(/\nroute\(\);\s*$/, ""), ctx);
  return code => vm.runInContext(code,ctx);
}
const example = {
  probe:{id:"art",title:"Фото",org:"Студия",where:"Зал 2"},
  adult_reply:"В пятницу в 15:00", nickname:"PRIVATE_NICK", student_token:"PRIVATE_KEY",
  passport:{code:"PRIVATE_QR"}, status:"confirmed"
};

test("Для родителей формируется только текст встречи", () => {
  const run = student();
  assert.equal(run("store.lang"),"kk");
  assert.equal(run("parentText("+JSON.stringify(example)+")"), "Фото\nСтудия\nВ пятницу в 15:00\nЗал 2");
});
test("Новое подтверждение остаётся заметным до открытия, отменённую пробу можно выбрать снова", () => {
  const run = student();
  run("const data="+JSON.stringify(example));
  run('put("t",{...data,status:"requested"},true); put("t",{...data},false); put("t",{...data},false)');
  assert.equal(run("store.contacts[0].unread"),true);
  run('put("t",{...data},true)');
  assert.equal(run("store.contacts[0].unread"),false);
  assert.equal(run('store.tried.includes("art")'),true);
  run('put("t",{...data,status:"cancelled"},true)');
  assert.equal(run('store.tried.includes("art")'),false);
});
test("Ответ на запоздалый запрос не возвращает удалённую карточку",async () => {
  const run = student();
  run("const data="+JSON.stringify(example));
  run('put("t",data,true); store.nick = data.nickname; let complete; api = () => new Promise(r => complete = r)');
  const pending = run('reloadContact("t")');
  run('removeLocal("t"); complete(data)');
  await pending;
  assert.equal(run("store.contacts.length"),0);
  assert.equal(run("JSON.stringify(store).includes('PRIVATE_')"),false);
});
test("Сервис-воркер перехватывает только общую оболочку и публичный каталог", async () => {
  const hooks = {};
  let work;
  const origin = "https://synama.invalid";
  const cache = {match:async () => new Response('{"items":[]}')};
  const ctx = {URL,Response,fetch:async () => {throw Error("offline");},caches:{open:async () => cache},
    self:{location:{origin},addEventListener:(name,callback) => hooks[name]=callback}};
  vm.runInNewContext(read("sw.js"),ctx);
  const request = (url,method="GET") => {
    work = undefined;
    hooks.fetch({request:{url:new URL(url,origin).href,method},respondWith:x => work=x});
    return work;
  };
  for (const route of ["/api/contacts/token?lang=ru","/api/admin/metrics","/a/private","/admin","/v/private",
    "/partner","/poster/example","https://other.invalid/api/probes"]) assert.equal(request(route),undefined);
  for (const method of ["POST","DELETE"]) assert.equal(request("/api/probes",method),undefined);
  const offline = await request("/api/probes?grade=9");
  assert.equal(offline.headers.get("X-Synama-Offline"),"1");
  assert.deepEqual(await offline.json(),{items:[]});
});

test("Напоминание работает через локальную метку без личного ключа", () => {
  const run = student();
  run('put("PRIVATE_KEY",'+JSON.stringify(example)+',true)');
  assert.match(run('reminderURL("PRIVATE_KEY")'),/^https:\/\/test\.invalid\/#\/reminder\/\d+$/);
  run('removeLocal("PRIVATE_KEY")');
  assert.equal(run('reminderURL("PRIVATE_KEY")'),"https://test.invalid/#/mine");
});
