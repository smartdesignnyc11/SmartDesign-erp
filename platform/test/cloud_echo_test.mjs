// A phone that has changed nothing sends nothing (public/cloud.js push, absorb, remember).
// Live 12-23, the first walk between phones (test/live_field_test.py): with a PM, a foreman and a crew member on one
// job, the phones saved the whole job to the server without end: 47 saves in 30 seconds with nobody touching anything,
// and the job's row passed 890 versions in an hour. Two causes, both read on the phones:
//   - the server strips money from what a field phone receives; the app puts `cost: ""` back on each material and
//     `budget: {}` on the job, so a field phone's copy never equalled the server's;
//   - the database stores a row's keys in its own order; the app rebuilds some records in another, so an office
//     phone held equal content as different text, and the sync layer decided "changed" by comparing text.
// Every arrival was therefore saved again, each save was an arrival for the others, and it never settled.
// The server here does both things the real one does. Invented data. Run: node test/cloud_echo_test.mjs
import fs from 'node:fs'; import vm from 'node:vm'; import assert from 'node:assert/strict';
const src = fs.readFileSync(new URL('../public/cloud.js', import.meta.url), 'utf8');
const sql = fs.readFileSync(new URL('../supabase/schema.sql', import.meta.url), 'utf8');
const J = v => JSON.parse(JSON.stringify(v));
let n = 0; const ok = (a, b, msg) => { assert.deepEqual(a, b, msg); n++; };
const isObj = v => v && typeof v === 'object' && !Array.isArray(v);

// The server's own money list, read from schema.sql, so this file cannot drift from it.
const MONEY = [...sql.slice(sql.indexOf('function public.money_keys()')).split('$$')[1].matchAll(/'([^']+)'/g)].map(m => m[1]);
ok(MONEY.includes('cost') && MONEY.includes('budget') && MONEY.length > 40, true, 'the money list is read from schema.sql');
// jsonb keeps an object's keys by length, then by text: a row never comes back in the order it was sent.
const jsonb = v => Array.isArray(v) ? v.map(jsonb) : isObj(v) ? Object.fromEntries(Object.keys(v).sort((a, b) => a.length - b.length || (a < b ? -1 : a > b ? 1 : 0)).map(k => [k, jsonb(v[k])])) : v;
const strip = v => Array.isArray(v) ? v.map(strip) : isObj(v) ? Object.fromEntries(Object.entries(v).filter(([k]) => !MONEY.includes(k)).map(([k, x]) => [k, strip(x)])) : v;
// A field save keeps the stored money: what the phone sent under a money key is ignored (schema.sql restore_money).
const restore = (cur, nw) => {
  if (Array.isArray(nw)) return nw.map((x, i) => restore(Array.isArray(cur) ? (isObj(x) && x.id != null ? cur.find(c => isObj(c) && c.id === x.id) : cur[i]) : undefined, x));
  if (!isObj(nw)) return nw;
  const out = {};
  for (const [k, x] of Object.entries(nw)) if (!MONEY.includes(k)) out[k] = restore(isObj(cur) ? cur[k] : undefined, x);
  if (isObj(cur)) for (const [k, x] of Object.entries(cur)) if (MONEY.includes(k)) out[k] = x;
  return out;
};

const FIELD = ['foreman', 'crew', 'driver'];
// A device: a fresh cloud layer over the shared mocked server, signed in as `role`. `app` is what the app does to a
// job each time one arrives (its normalizers), after which the app saves, as its sweeps do on every render.
function device(server, role, id, app) {
  const ctx = {window: {fetch: async () => {}, SDP_CONFIG: {supabaseUrl: 'https://db', supabaseAnonKey: 'anon'}, supabase: {}, __cloudPerson: id},
    navigator: {onLine: true}, location: {href: 'https://x/', origin: 'https://x'}, URL, Headers,
    localStorage: {getItem: () => null, setItem() {}, removeItem() {}}, document: {addEventListener() {}, visibilityState: 'visible'}, console: {log() {}, warn() {}, error() {}}, setTimeout, clearTimeout};
  ctx.window.window = ctx.window; vm.createContext(ctx); vm.runInContext(src, ctx);
  const C = ctx.window.Cloud, T = C._test, field = FIELD.includes(role);
  const view = d => jsonb(field ? strip(d) : d);
  const rows = () => Object.entries(server.rows).map(([name, r]) => ({name, data: J(view(r.data)), version: r.v}));
  T.sb({
    rpc: async (fn, args) => {
      if (fn === 'session_alive') return {data: true};
      if (fn === 'collection_versions') return {data: Object.entries(server.rows).map(([name, r]) => ({name, version: r.v}))};
      if (fn === 'save_collections') return {data: args.p_items.map(it => {
        const r = server.rows[it.name]; if (r && r.v !== it.base) return {name: it.name, conflict: true};
        server.rows[it.name] = {v: (r ? r.v : 0) + 1, data: J(field ? restore(r ? r.data : undefined, it.data) : it.data)}; server.saves.push(id + ' ' + it.name);
        return {name: it.name, version: server.rows[it.name].v}; })};
      if (fn === 'delete_collections') return {data: null};
      throw new Error('rpc ' + fn);
    },
    from: () => ({select: () => ({then: (res, rej) => Promise.resolve({data: rows()}).then(res, rej),
      eq: (k, name) => ({maybeSingle: async () => { const r = server.rows[name]; return {data: r ? {name, data: J(view(r.data)), version: r.v} : null}; }})})}),
  });
  T.session({user: {id: 'auth-' + id}, access_token: 't'}); T.profile({role, workspace_id: 'qa'});
  const dev = {C, T, DB: null, id};
  dev.tidy = () => (dev.DB.projects || []).forEach(app);
  T.subscribe(() => dev.tidy());                                   // the app's cloudApply: normalize what arrived
  dev.open = async () => { dev.DB = await C.pullAll(); C.setDbRef(() => dev.DB); dev.tidy(); await C.push(dev.DB); };
  dev.turn = async () => { await T.pollOnce(); dev.tidy(); await C.push(dev.DB); };      // a change arrives, the app renders and saves
  return dev;
}
// What the app does to a job on arrival. The field's copy has no money, so its normalizers put the empty fields back;
// the office's rebuilds the job's head in the app's own key order.
const fieldApp = p => { p.budget = p.budget || {}; (p.materials || []).forEach(m => { m.cost === undefined && (m.cost = ''); }); };
const officeApp = p => { p.project = {name: p.project.name, status: p.project.status, address: p.project.address}; (p.materials || []).forEach((m, i) => { p.materials[i] = {id: m.id, name: m.name, qty: m.qty, cost: m.cost}; }); };
const job = () => ({id: 'p1', team: ['u_f', 'u_c'], budget: {'01': 5200, '02': 21500}, project: {name: 'Invented Job', status: 'active', address: '1 Invented St'},
  materials: [{id: 'm1', name: 'Studs', qty: 40, cost: 212}, {id: 'm2', name: 'Blue tape', qty: 1, cost: 38}], chat: [{id: 'c1', by: 'u_pm', text: 'Morning'}]});
const NAME = 'project:p1';
async function firm() {
  const server = {rows: {}, saves: []};
  const pm = device(server, 'pm', 'u_pm', officeApp);
  pm.DB = {users: [{id: 'u_pm'}, {id: 'u_f'}, {id: 'u_c'}], projects: [job()]}; pm.C.setDbRef(() => pm.DB); await pm.C.push(pm.DB);
  const foreman = device(server, 'foreman', 'u_f', fieldApp), crew = device(server, 'crew', 'u_c', fieldApp);
  await foreman.open(); await crew.open();
  return {server, pm, foreman, crew};
}
const rounds = async (devs, k = 5) => { for (let i = 0; i < k; i++) for (const d of devs) await d.turn(); };

// 1. Three phones on one job, nobody touching anything: the job's row stops changing.
{ const {server, pm, foreman, crew} = await firm();
  await rounds([pm, foreman, crew], 2);                              // whatever opening settles
  const v = server.rows[NAME].v; server.saves.length = 0;
  await rounds([pm, foreman, crew], 5);
  ok([server.rows[NAME].v - v, server.saves.filter(s => s.endsWith(NAME))], [0, []], 'a PM, a foreman and a crew member idle on one job: nobody saves it again');
  ok(server.rows[NAME].data.materials.map(m => m.cost), [212, 38], 'and the stored prices are untouched'); }

// 2. An office phone alone: a row that comes back in the database's key order is not a change.
{ const {server, pm} = await firm();
  const v = server.rows[NAME].v; server.saves.length = 0;
  server.rows[NAME] = {v: v + 1, data: J(server.rows[NAME].data)};   // another device saved the same content
  await pm.turn(); await pm.turn();
  ok([server.rows[NAME].v, server.saves], [v + 1, []], 'office: equal content in another key order is not sent back'); }

// 3. A field phone alone: the empty money fields its app puts back are not a change.
{ const {server, foreman} = await firm();
  const v = server.rows[NAME].v; server.saves.length = 0;
  server.rows[NAME] = {v: v + 1, data: J(server.rows[NAME].data)};
  await foreman.turn(); await foreman.turn();
  ok([server.rows[NAME].v, server.saves], [v + 1, []], 'field: the empty price the app puts back is not sent as a change'); }

// 4. A real change still goes, once, and reaches the others.
{ const {server, pm, foreman, crew} = await firm();
  await rounds([pm, foreman, crew], 2); server.saves.length = 0;
  crew.DB.projects[0].chat.push({id: 'c2', by: 'u_c', text: 'Need 2 boxes of 3 inch screws'});
  await crew.C.push(crew.DB);
  await rounds([pm, foreman, crew], 3);
  ok(server.saves.filter(s => s.endsWith(NAME)), ['u_c ' + NAME], 'the crew member\'s line is saved once, by him, and nobody echoes it');
  ok([pm.DB.projects[0].chat.length, foreman.DB.projects[0].chat.length, server.rows[NAME].data.chat.length], [2, 2, 2], 'and it is on the PM\'s phone, the foreman\'s and the server');
  // the PM changes a price: it is saved once, the field phones never see it and do not send anything back
  server.saves.length = 0;
  pm.DB.projects[0].materials[0].cost = 230; await pm.C.push(pm.DB);
  await rounds([pm, foreman, crew], 3);
  ok([server.saves.filter(s => s.endsWith(NAME)), server.rows[NAME].data.materials[0].cost, foreman.DB.projects[0].materials[0].cost], [['u_pm ' + NAME], 230, ''], 'a price the PM changes is saved once; the field holds no price and sends none'); }

// 5. Two people write at the same moment: both lines are kept, and it settles.
{ const {server, pm, foreman, crew} = await firm();
  await rounds([pm, foreman, crew], 2);
  crew.DB.projects[0].chat.push({id: 'c2', by: 'u_c', text: 'Screws'}); foreman.DB.projects[0].chat.push({id: 'c3', by: 'u_f', text: 'Inspector at 2'});
  await Promise.all([crew.C.push(crew.DB), foreman.C.push(foreman.DB)]);
  await rounds([pm, foreman, crew], 3);
  const v = server.rows[NAME].v; await rounds([pm, foreman, crew], 3);
  ok([server.rows[NAME].data.chat.map(c => c.id).sort(), pm.DB.projects[0].chat.length, crew.DB.projects[0].chat.length, foreman.DB.projects[0].chat.length, server.rows[NAME].v - v], [['c1', 'c2', 'c3'], 3, 3, 3, 0], 'two lines written at once are both kept everywhere, and the row settles'); }

// 6. The sync layer's money list is the server's.
{ const server = {rows: {}, saves: []}; const {T} = device(server, 'pm', 'u_pm', officeApp);
  ok([...(T.moneyKeys || [])].sort(), [...MONEY].sort(), 'cloud.js holds the same money list as schema.sql'); }
console.log('ALL PASS', `(${n} checks)`);
