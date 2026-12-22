/**
 * Saves Sahasra's progress and pictures from the step-by-step pages.
 *
 * Lives in the "Sahasra Engineering Progress" Google Sheet (Extensions > Apps Script), deployed as a web app
 * (Execute as: Me, Who has access: Anyone). See SETUP.md.
 *
 *   GET  ?project=motor            -> pictures and videos with "Show on site" ticked
 *   GET  ?photo=ID                 -> one of those pictures
 *   POST { key, action, project }  -> everything else. The key is in Sahasra's private link.
 *        open                      -> every picture and video, shown or not
 *        done    step, done, date
 *        result  measured, learned
 *        photo   id
 *        start   step, name, mime, size, caption    then
 *        part    upload, from, data (base64, in pieces of 6 MB)
 *        remove  id                -> to the Drive bin
 *
 * Tabs: Steps    project | step | title | done | date
 *       Uploads  when | project | step | kind | caption | link | show on site | file id
 *       Settings the web app address, which the page reads. The key is never in the sheet, because anyone can read the sheet.
 */
const FOLDER = 'Sahasra Engineering Uploads';
const MAX = 300 * 1024 * 1024;

const props = () => PropertiesService.getScriptProperties();
const tab = name => SpreadsheetApp.getActive().getSheetByName(name);
const reply = o => ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
const safe = (s, max) => { s = String(s == null ? '' : s).slice(0, max).trim(); return /^[=+\-@]/.test(s) ? "'" + s : s; };

function onOpen() {
  SpreadsheetApp.getUi().createMenu('Step pages').addItem("Get Sahasra's private link", 'privateLink').addItem('Make a new link (the old one stops working)', 'newLink').addToUi();
}
function newLink() { props().deleteProperty('KEY'); privateLink(); }
function privateLink() {
  const ui = SpreadsheetApp.getUi();
  let url = String(tab('Settings').getRange('B2').getValue());
  if (!url) {
    url = ui.prompt('Paste the Web app URL', 'From Deploy > Manage deployments. It ends in /exec', ui.ButtonSet.OK).getResponseText().trim();
    if (!/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(url)) return ui.alert('That is not a Web app URL. It should start with https://script.google.com/macros/s/ and end in /exec');
    tab('Settings').getRange('B2').setValue(url);
  }
  if (!props().getProperty('KEY')) props().setProperty('KEY', (Utilities.getUuid() + Utilities.getUuid()).replace(/-/g, '').slice(0, 40));
  folder();
  ui.alert("Sahasra's private link", tab('Settings').getRange('B3').getValue() + '#key=' + props().getProperty('KEY') + '\n\nOpen it once on each phone or computer. Anyone with this link can save and upload, so share it only with Sahasra.', ui.ButtonSet.OK);
}

/** The Drive folder for uploads. Only people who can edit this sheet can open it. */
function folder() {
  const id = props().getProperty('FOLDER');
  if (id) return DriveApp.getFolderById(id);
  const f = DriveApp.createFolder(FOLDER);
  SpreadsheetApp.getActive().getEditors().forEach(u => { if (u.getEmail() && u.getEmail() !== f.getOwner().getEmail()) f.addViewer(u.getEmail()); });
  props().setProperty('FOLDER', f.getId());
  return f;
}

function uploads(project) {
  return tab('Uploads').getDataRange().getValues().slice(1).map((r, i) => ({ row: i + 2, project: r[1], step: r[2], kind: r[3], caption: String(r[4]), shown: r[6] === true, id: r[7] }))
    .filter(u => u.id && (!project || u.project === project));
}
const outside = u => ({ id: u.id, step: u.step, kind: u.kind, caption: u.caption, shown: u.shown });

function doGet(e) {
  try {
    const q = (e && e.parameter) || {};
    if (q.photo) {
      const u = uploads().find(x => x.id === q.photo && x.shown && x.kind === 'photo');
      return reply(u ? photo(u.id) : { ok: false });
    }
    const all = uploads(String(q.project || ''));
    // A shown video plays in Drive's own player, so the file is opened to people with its link. Unticking closes it again.
    all.filter(u => u.kind === 'video').forEach(u => {
      const open = props().getProperty('open:' + u.id) === '1';
      if (open === u.shown) return;
      DriveApp.getFileById(u.id).setSharing(u.shown ? DriveApp.Access.ANYONE_WITH_LINK : DriveApp.Access.PRIVATE, u.shown ? DriveApp.Permission.VIEW : DriveApp.Permission.EDIT);
      if (u.shown) props().setProperty('open:' + u.id, '1'); else props().deleteProperty('open:' + u.id);
    });
    return reply({ ok: true, uploads: all.filter(u => u.shown).map(outside) });
  } catch (err) { console.error(err); return reply({ ok: false, error: 'busy' }); }
}

function photo(id) {
  const b = DriveApp.getFileById(id).getBlob();
  return { ok: true, data: 'data:image/jpeg;base64,' + Utilities.base64Encode(b.getBytes()) };
}

function doPost(e) {
  try {
    const m = JSON.parse(e.postData.contents), key = props().getProperty('KEY');
    if (!key || m.key !== key) return reply({ ok: false, error: 'key' });
    const run = ACTIONS[m.action];
    return reply(run ? run(m) : { ok: false, error: 'action' });
  } catch (err) { console.error(err); return reply({ ok: false, error: 'busy' }); }
}

function locked(fn) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try { const r = fn(); SpreadsheetApp.flush(); return r; } finally { lock.releaseLock(); }
}
const day = d => /^\d{4}-\d\d-\d\d$/.test(d) ? d : Utilities.formatDate(new Date(), 'America/Chicago', 'yyyy-MM-dd');
function ideaRow(project) {
  const n = tab('Progress').getRange('A:A').getValues().findIndex(r => r[0] === project);
  return n < 1 ? null : n + 1;
}

const ACTIONS = {
  open: m => ({ ok: true, uploads: uploads(m.project).map(outside) }),

  done: m => locked(() => {
    const s = tab('Steps'), rows = s.getDataRange().getValues();
    const n = rows.findIndex(r => r[0] === m.project && r[1] === m.step);
    if (n < 1) return { ok: false, error: 'step' };
    const mine = rows.filter(r => r[0] === m.project), before = mine.every(r => r[3] === true);
    s.getRange(n + 1, 4, 1, 2).setValues([[m.done === true, m.done === true ? day(m.date) : '']]);
    rows[n][3] = m.done === true;
    // When the last step is done, the idea is done too, so it moves to Projects.
    const after = mine.every(r => r[3] === true), idea = ideaRow(m.project);
    if (idea && before !== after) tab('Progress').getRange(idea, 3, 1, 2).setValues([[after, after ? day(m.date) : '']]);
    return { ok: true };
  }),

  result: m => locked(() => {
    const idea = ideaRow(m.project);
    if (!idea) return { ok: false, error: 'project' };
    tab('Progress').getRange(idea, 5, 1, 2).setValues([[safe(m.measured, 500), safe(m.learned, 1000)]]);
    return { ok: true };
  }),

  photo: m => uploads().some(u => u.id === m.id && u.kind === 'photo') ? photo(m.id) : { ok: false, error: 'file' },

  start: m => {
    const kind = m.mime === 'image/jpeg' ? 'photo' : /^video\/[\w.+-]+$/.test(m.mime) ? 'video' : '';
    if (!kind) return { ok: false, error: 'type' };
    if (!(m.size > 0 && m.size <= MAX)) return { ok: false, error: 'size' };
    if (!tab('Steps').getDataRange().getValues().some(r => r[0] === m.project && r[1] === m.step)) return { ok: false, error: 'step' };
    const ext = kind === 'photo' ? 'jpg' : m.mime === 'video/quicktime' ? 'mov' : m.mime.slice(6).replace(/\W/g, '');
    const name = `${m.project}-${m.step}-${Utilities.formatDate(new Date(), 'America/Chicago', 'yyyy-MM-dd-HHmmss')}.${ext}`;
    const r = UrlFetchApp.fetch('https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&fields=id', {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true, payload: JSON.stringify({ name, parents: [folder().getId()] }),
      headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken(), 'X-Upload-Content-Type': m.mime, 'X-Upload-Content-Length': String(m.size) }
    });
    const h = r.getHeaders(), to = h.Location || h.location;
    if (r.getResponseCode() !== 200 || !to) { console.error(r.getContentText()); return { ok: false, error: 'drive' }; }
    const upload = Utilities.getUuid();
    CacheService.getScriptCache().put('up:' + upload, JSON.stringify({ to, kind, mime: m.mime, size: m.size, project: m.project, step: m.step, caption: safe(m.caption, 200) }), 21600);
    return { ok: true, upload };
  },

  part: m => {
    const cache = CacheService.getScriptCache(), u = JSON.parse(cache.get('up:' + m.upload) || 'null');
    if (!u) return { ok: false, error: 'late' };
    const bytes = Utilities.base64Decode(m.data);
    const r = UrlFetchApp.fetch(u.to, { method: 'put', contentType: u.mime, payload: bytes, muteHttpExceptions: true, followRedirects: false,
      headers: { 'Content-Range': `bytes ${m.from}-${m.from + bytes.length - 1}/${u.size}` } });
    if (r.getResponseCode() === 308) return { ok: true };
    if (r.getResponseCode() >= 300) { console.error(r.getContentText()); return { ok: false, error: 'drive' }; }
    const id = JSON.parse(r.getContentText()).id;
    cache.remove('up:' + m.upload);
    locked(() => {
      const s = tab('Uploads');
      s.appendRow([new Date(), u.project, u.step, u.kind, u.caption, `https://drive.google.com/file/d/${id}/view`, false, id]);
      s.getRange(s.getLastRow(), 7).insertCheckboxes();
    });
    return { ok: true, item: { id, step: u.step, kind: u.kind, caption: u.caption.replace(/^'/, ''), shown: false } };
  },

  remove: m => locked(() => {
    const u = uploads().find(x => x.id === m.id);
    if (!u) return { ok: false, error: 'file' };
    DriveApp.getFileById(u.id).setTrashed(true);
    tab('Uploads').deleteRow(u.row);
    return { ok: true };
  })
};
