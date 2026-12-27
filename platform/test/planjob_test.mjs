// A job's drawings travel with the job (public/cloud.js). The plan register lives in the Studio (DB.studio), which the
// server never sends to a field sign-in, so a revised sheet never reached a foreman's phone and his "seen and
// understood" never reached the desk. The sync layer now carries the five job lists (sheets, changes, acks, holds,
// overrides) on the job's own row as `plan`; in the app they stay where they are, in DB.studio.
// Run: node test/planjob_test.mjs
import fs from 'node:fs'; import vm from 'node:vm'; import assert from 'node:assert/strict';
const src = fs.readFileSync(new URL('../public/cloud.js', import.meta.url), 'utf8');
let n = 0; const ok = (c, msg) => { assert.ok(c, msg); n++; };
const clone = x => JSON.parse(JSON.stringify(x));

// one server, two devices; the field device is never shown `studio` and may not write it
const server = {rows: {}, saves: []};
const FIELD_HIDDEN = ['studio'];
// saves that touch a job or the Studio (a device's first save also sends its own private rows, which are not the subject here)
const planSaves = () => server.saves.filter(s => s.names.some(x => x.startsWith('project:') || x === 'studio')).length;
function device(person, role) {
  const ctx = {window: {fetch: async () => {}, SDP_CONFIG: {supabaseUrl: 'https://db', supabaseAnonKey: 'anon'}, supabase: {}, __cloudPerson: person}, navigator: {onLine: true}, location: {href: 'https://x/'},
    localStorage: {getItem: () => null, setItem() {}, removeItem() {}}, document: {addEventListener() {}, visibilityState: 'visible'}, console, setTimeout, clearTimeout};
  ctx.window.window = ctx.window; vm.createContext(ctx); vm.runInContext(src, ctx);
  const C = ctx.window.Cloud, T = C._test, field = role === 'foreman';
  const sees = name => !(field && FIELD_HIDDEN.includes(name)) && (!name.startsWith('own:') || name.startsWith('own:auth-' + person + ':')) && (!field || !name.startsWith('project:') || (server.rows[name].data.team || []).includes(person));
  const visible = () => Object.entries(server.rows).filter(([k]) => sees(k));
  T.sb({
    rpc: async (fn, args) => {
      if (fn === 'session_alive') return {data: true};
      if (fn === 'collection_versions') return {data: visible().map(([name, r]) => ({name, version: r.v}))};
      if (fn === 'save_collections') {
        server.saves.push({by: person, names: args.p_items.map(i => i.name)});
        return {data: args.p_items.map(it => {
          if (field && FIELD_HIDDEN.includes(it.name)) return {name: it.name, refused: true};
          const row = server.rows[it.name];
          if (row && row.v !== it.base) return {name: it.name, conflict: true};
          server.rows[it.name] = {v: (row ? row.v : 0) + 1, data: clone(it.data)};
          return {name: it.name, version: server.rows[it.name].v};
        })};
      }
      if (fn === 'delete_collections') return {data: null};
      throw new Error('rpc ' + fn);
    },
    from: () => ({select: () => ({eq: (k, name) => ({maybeSingle: async () => { const r = visible().find(([k2]) => k2 === name); return {data: r ? {name, data: clone(r[1].data), version: r[1].v} : null}; }})})})
  });
  T.session({user: {id: 'auth-' + person}, access_token: 't'}); T.profile({role, workspace_id: 'qa'});
  const dev = {C, T, DB: {projects: []}};
  C.setDbRef(() => dev.DB);
  T.subscribe((name, data) => {                                    // what the app's cloudApply does with a job
    if (!name.startsWith('project:')) return;
    if (data === null) { dev.DB.projects = dev.DB.projects.filter(p => 'project:' + p.id !== name); return; }
    const i = dev.DB.projects.findIndex(p => p.id === data.id); i >= 0 ? (dev.DB.projects[i] = data) : dev.DB.projects.push(data);
  });
  dev.boot = () => { for (const [name, r] of visible()) { T.setPart(dev.DB, name, clone(r.data)); T.remember(name, clone(r.data), r.v); } };
  return dev;
}
const job = (id, team) => ({id, project: {name: 'Job ' + id}, team, chat: []});
const sheet = (id, pid, rev) => ({id, projectId: pid, number: 'A-101', rev, status: 'current', issuedOn: '2026-09-03', rooms: []});

// ---- the workspace as it is today: everything in the Studio row, nothing on the jobs --------------------------------
server.rows['project:pA'] = {v: 1, data: job('pA', ['u_angel'])};
server.rows['project:pB'] = {v: 1, data: job('pB', [])};
server.rows.users = {v: 1, data: [{id: 'u_alan'}, {id: 'u_angel'}]};
server.rows.studio = {v: 1, data: {rooms: [{id: 'r1', projectId: 'pA', name: 'Kitchen'}], sheets: [sheet('s1', 'pA', 1), sheet('s9', 'pB', 1), sheet('sX', 'gone', 1)], changes: [], transmittals: [], filings: [], meetings: [],
  acks: [], holds: [], overrides: []}};

const desk = device('u_alan', 'pm'), phone = device('u_angel', 'foreman');
desk.boot(); phone.boot();
ok(desk.DB.studio.sheets.length === 3 && !desk.DB.projects[0].plan, 'desk: opens today\'s workspace as before, the sheets in the Studio');
ok(!phone.DB.studio || !(phone.DB.studio.sheets || []).length, 'phone: before the change the foreman holds no sheet at all (the fault)');

// ---- the desk's next save moves each job's lists onto the job ------------------------------------------------------
await desk.C.push(desk.DB);
const A = () => server.rows['project:pA'].data, St = () => server.rows.studio.data;
ok(A().plan && A().plan.sheets.map(s => s.id).join() === 's1', 'the job row now carries its own sheets');
ok(['sheets', 'changes', 'acks', 'holds', 'overrides'].every(k => Array.isArray(A().plan[k])), 'with all five lists, each a list');
ok(server.rows['project:pB'].data.plan.sheets.map(s => s.id).join() === 's9', 'each job gets only its own');
ok(St().sheets.map(s => s.id).join() === 'sX' && St().rooms.length === 1, 'the Studio row keeps the rooms and any sheet whose job is not here; the moved ones are not kept twice');
ok(desk.DB.studio.sheets.length === 3, 'desk: in the app nothing moved, the register reads the same three sheets');
const saves0 = planSaves(); await desk.C.push(desk.DB);
ok(planSaves() === saves0, 'a second save with nothing changed sends nothing');

// ---- the phone gets the job's sheets, without the Studio ----------------------------------------------------------
await phone.T.pollOnce();
ok(phone.DB.studio && phone.DB.studio.sheets.map(s => s.id).join() === 's1', 'phone: the foreman now has his job\'s sheet');
ok(!phone.DB.studio.sheets.some(s => s.projectId === 'pB'), 'phone: and none from a job he is not on');
ok(phone.DB.projects.length === 1 && typeof phone.DB.projects[0].plan !== 'object', 'phone: the job record in the app does not hold a second copy of the lists');
const before = planSaves(); await phone.C.push(phone.DB);
ok(planSaves() === before, 'phone: receiving them causes no save back');

// ---- the PM issues a revision; the foreman sees it and confirms; the desk sees who confirmed ------------------------
desk.DB.studio.sheets.find(s => s.id === 's1').status = 'superseded';
desk.DB.studio.sheets.push(sheet('s2', 'pA', 2));
await desk.C.push(desk.DB);
ok(!server.saves[server.saves.length - 1].names.includes('studio'), 'a revision on a job saves the job, not the Studio row');
await phone.T.pollOnce();
ok(phone.DB.studio.sheets.map(s => s.id + ':' + s.status).join() === 's1:superseded,s2:current', 'phone: the revision arrives and the old sheet is marked superseded');
phone.DB.studio.acks.push({id: 'a1', kind: 'ack', projectId: 'pA', sheetId: 's2', uid: 'u_angel', at: '2026-09-03T09:00:00'});
await phone.C.push(phone.DB);
ok(A().plan.acks.length === 1, 'the foreman\'s confirmation reaches the server on the job row');
ok(!server.saves.some(s => s.by === 'u_angel' && s.names.includes('studio')), 'the phone never tries to save the Studio');
await desk.T.pollOnce();
ok(desk.DB.studio.acks.map(a => a.id).join() === 'a1', 'desk: the confirmation is in the register');
ok(desk.DB.studio.sheets.length === 4 && desk.DB.studio.sheets.filter(s => s.id === 's2').length === 1, 'desk: no sheet doubled by the round trip');

// ---- both change the same job at once: both changes are kept -------------------------------------------------------
desk.DB.studio.holds.push({id: 'h1', projectId: 'pA', roomId: 'r1', why: 'RFI open'});
phone.DB.studio.acks.push({id: 'a2', kind: 'view', projectId: 'pA', sheetId: 's2', uid: 'u_angel', at: '2026-09-03T09:05:00'});
await desk.C.push(desk.DB); await phone.C.push(phone.DB); await phone.C.push(phone.DB);
await desk.T.pollOnce();
ok(A().plan.holds.length === 1 && A().plan.acks.length === 2, 'a hold from the desk and a view from the phone at the same moment are both kept');
ok(desk.DB.studio.acks.length === 2 && phone.DB.studio.holds.length === 1, 'and each device ends with both');

// ---- a device still on the earlier build writes a sheet into the Studio row: it is not lost -------------------------
server.rows.studio = {v: server.rows.studio.v + 1, data: Object.assign(clone(St()), {sheets: St().sheets.concat([sheet('s3', 'pA', 3)])})};
await desk.T.pollOnce(); await desk.C.push(desk.DB);
ok(desk.DB.studio.sheets.filter(s => s.id === 's3').length === 1 && A().plan.sheets.some(s => s.id === 's3'), 'a sheet an older build put in the Studio row is taken onto the job, once');
ok(!St().sheets.some(s => s.id === 's3'), 'and leaves the Studio row');

// ---- the Studio row changing for its own reasons does not disturb a job's sheets ------------------------------------
server.rows.studio = {v: server.rows.studio.v + 1, data: Object.assign(clone(St()), {rooms: St().rooms.concat([{id: 'r2', projectId: 'pA', name: 'Bath'}])})};
await desk.T.pollOnce();
ok(desk.DB.studio.rooms.length === 2 && desk.DB.studio.sheets.filter(s => s.projectId === 'pA').length === 3, 'a new room arrives and the job\'s sheets stay');

// ---- a fresh device opening the moved workspace ---------------------------------------------------------------------
const desk2 = device('u_alan', 'pm'); desk2.boot();
ok(desk2.DB.studio.sheets.length === desk.DB.studio.sheets.length && desk2.DB.studio.acks.length === 2, 'a second desk opening the workspace reads the same register');
const b2 = planSaves(); await desk2.C.push(desk2.DB);
ok(planSaves() === b2, 'and opening it saves nothing');
const phone2 = device('u_angel', 'foreman'); phone2.boot();
ok(phone2.DB.studio.sheets.length === 3 && phone2.DB.studio.acks.length === 2 && !(phone2.DB.studio.rooms || []).length, 'a second phone opens with its job\'s sheets and no Studio rooms');

// ---- taken off the job: its sheets leave the phone too --------------------------------------------------------------
server.rows['project:pA'] = {v: server.rows['project:pA'].v + 1, data: Object.assign(clone(A()), {team: []})};
await phone.T.pollOnce();
ok(!phone.DB.projects.length && !phone.DB.studio.sheets.length && !phone.DB.studio.acks.length, 'a foreman taken off the job loses its sheets with it');

console.log(`ALL PASS (${n} checks)`);
