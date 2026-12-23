// A line that could not be saved stays marked as unsent (public/cloud.js push).
// When a job's row changes on the server between every try, push gives up after four tries. It then cleared the
// "unsent" mark and answered as if the save had gone through. A phone closed at that moment started next time from
// the server's copy and the line was gone (read 12-23 while tracing a chat line that did not cross in the first walk
// between phones; with the save storm, a row changing between every try was the normal case).
// Invented data. Run: node test/cloud_giveup_test.mjs
import fs from 'node:fs'; import vm from 'node:vm'; import assert from 'node:assert/strict';
const src = fs.readFileSync(new URL('../public/cloud.js', import.meta.url), 'utf8');
const J = v => JSON.parse(JSON.stringify(v));
let n = 0; const ok = (a, b, msg) => { assert.deepEqual(a, b, msg); n++; };

const server = {rows: {}, busy: 0, saves: 0};       // busy: how many more saves find the row changed by someone else
const store = {};
const timers = [];
const ctx = {window: {fetch: async () => {}, SDP_CONFIG: {supabaseUrl: 'https://db', supabaseAnonKey: 'anon'}, supabase: {}, __cloudPerson: 'u_pm'},
  navigator: {onLine: true}, location: {href: 'https://x/', origin: 'https://x'}, URL, Headers,
  localStorage: {getItem: k => (k in store ? store[k] : null), setItem(k, v) { store[k] = String(v); }, removeItem(k) { delete store[k]; }},
  document: {addEventListener() {}, visibilityState: 'visible'}, console: {log() {}, warn() {}, error() {}},
  setTimeout: (f, ms) => { timers.push(f); return timers.length; }, clearTimeout() {}};
ctx.window.window = ctx.window; vm.createContext(ctx); vm.runInContext(src, ctx);
const C = ctx.window.Cloud, T = C._test;
const rows = () => Object.entries(server.rows).map(([name, r]) => ({name, data: J(r.data), version: r.v}));
T.sb({
  rpc: async (fn, args) => {
    if (fn === 'session_alive') return {data: true};
    if (fn === 'collection_versions') return {data: Object.entries(server.rows).map(([name, r]) => ({name, version: r.v}))};
    if (fn === 'save_collections') return {data: args.p_items.map(it => {
      const r = server.rows[it.name];
      if (r && it.name === 'project:p1' && server.busy > 0) {            // someone else's line lands first, every time
        server.busy--; r.v++; r.data.chat.push({id: 'other' + r.v, text: 'someone else ' + r.v});
      }
      if (r && r.v !== it.base) return {name: it.name, conflict: true};
      server.rows[it.name] = {v: (r ? r.v : 0) + 1, data: J(it.data)}; server.saves++;
      return {name: it.name, version: server.rows[it.name].v}; })};
    if (fn === 'delete_collections') return {data: null};
    throw new Error('rpc ' + fn);
  },
  from: () => ({select: () => ({then: (res, rej) => Promise.resolve({data: rows()}).then(res, rej),
    eq: (k, name) => ({maybeSingle: async () => { const r = server.rows[name]; return {data: r ? {name, data: J(r.data), version: r.v} : null}; }})})}),
});
T.session({user: {id: 'auth-pm'}, access_token: 't'}); T.profile({role: 'pm', workspace_id: 'qa'});

server.rows['project:p1'] = {v: 1, data: {id: 'p1', project: {name: 'Invented Street'}, chat: [{id: 'm0', text: 'first'}]}};
let DB = await C.pullAll(); C.setDbRef(() => DB);
ok(DB.projects[0].chat.length, 1, 'the phone starts with the job');

// the person writes a line while the job is busy: ten other saves land between this phone's tries
DB.projects[0].chat.push({id: 'mine', text: 'my line'});
server.busy = 10;
const r = await C.push(DB);
const onServer = () => server.rows['project:p1'].data.chat.some(m => m.id === 'mine');
ok(onServer(), false, 'the job was busy: the line is not on the server after the tries');
ok(DB.projects[0].chat.some(m => m.id === 'mine'), true, 'the line is still on the phone');
ok(C.hasPending(), true, 'a line that was not saved stays marked as unsent, so a phone closed now sends it at its next start');
ok(r.msg === 'queued' || r.ok === false, true, 'the phone does not report a clean save for a line that is not on the server');
ok(timers.length > 0, true, 'and it is set to try again by itself');

// the job goes quiet: the try the phone set for itself goes through
server.busy = 0;
while (timers.length) await timers.shift()();
await new Promise(res => setImmediate(res));
ok(onServer(), true, 'once the job is quiet the line is saved');
ok(server.rows['project:p1'].data.chat.filter(m => m.id.startsWith('other')).length > 0, true, 'with the others\' lines kept beside it');
ok(C.hasPending(), false, 'and the unsent mark is cleared');
console.log(`ALL PASS (${n} checks)`);
