/**
 * Padel tournament dashboard: Google Apps Script web app.
 * The Google Sheet this script is attached to is the data store.
 *
 *   Dashboard_State      the full tournament state (JSON, split across rows). Do not edit by hand.
 *   Dashboard_Pairs      read-only copy of the pairs, refreshed on every save
 *   Dashboard_Matches    read-only copy of every match and score, refreshed on every save
 *   Dashboard_Standings  read-only copy of the pool standings, refreshed on every save
 *
 * Your other tabs (Sheet1, Sheet2 ...) are never touched.
 */

var STATE_SHEET = 'Dashboard_State';
var CHUNK = 40000; // a Google Sheets cell holds at most 50,000 characters

/* ---------- web app entry ---------- */
function doGet(e) {
  var p = (e && e.parameter) || {};
  if (p.api === 'state') return json_({ result: JSON.stringify(publicState_(readState_())) });
  var state = readState_();
  var t = HtmlService.createTemplateFromFile('Index');
  t.stateJson = safeJson_(JSON.stringify(publicState_(state)));
  t.viewJson = safeJson_(JSON.stringify({
    admin: p.admin === '1',
    view: /^(tv|live|schedule|standings|bracket|teams|draw|settings)$/.test(p.view || '') ? p.view : ''
  }));
  return t.evaluate()
    .setTitle((state.settings && state.settings.event) || 'Padel Tournament')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

/* ---------- JSON API for the Vercel site (and any page outside Apps Script) ---------- */
// The Vercel page sends POST {fn, args} as text/plain, so browsers allow it without a CORS preflight.
var API_FUNCTIONS = { getUpdate: true, checkPin: true, saveState: true };
function doPost(e) {
  try {
    var body = JSON.parse((e && e.postData && e.postData.contents) || '{}');
    if (!API_FUNCTIONS[body.fn]) return json_({ error: 'unknown function' });
    var fn = { getUpdate: getUpdate, checkPin: checkPin, saveState: saveState }[body.fn];
    return json_({ result: fn.apply(null, body.args || []) });
  } catch (err) {
    return json_({ error: String(err && err.message || err) });
  }
}
function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

/* ---------- called from the page ---------- */

// Returns the newer state as a JSON string, or null when nothing changed since `rev`.
function getUpdate(rev) {
  var cur = currentRev_();
  if (cur === Number(rev)) return null;
  return JSON.stringify(publicState_(readState_()));
}

// True when the PIN hash is right. The real hash never leaves the server.
function checkPin(hash) {
  var s = readState_();
  var stored = s.settings && s.settings.pinHash;
  return !stored || hash === stored;
}

// Saves the whole state. baseRev = the revision this browser last loaded.
function saveState(json, baseRev, token, rows) {
  var lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    var cur = readState_();
    var stored = cur.settings && cur.settings.pinHash;
    if (stored && token !== stored) {
      return { ok: false, error: 'pin', state: JSON.stringify(publicState_(cur)) };
    }
    if (Number(baseRev) !== Number(cur.rev || 0)) {
      return { ok: false, error: 'conflict', state: JSON.stringify(publicState_(cur)) };
    }
    var next = JSON.parse(json);
    next.settings = next.settings || {};
    var ph = next.settings.pinHash;
    if (ph === 'set') {
      if (stored) next.settings.pinHash = stored; else delete next.settings.pinHash;
    } else if (ph && !/^[0-9a-f]{64}$/.test(ph)) {
      return { ok: false, error: 'bad PIN data' };
    }
    if (!(Number(next.rev) > Number(cur.rev || 0))) next.rev = Number(cur.rev || 0) + 1;
    writeState_(next);
    if (rows) {
      try { writeTables_(rows); } catch (err) { console.warn('Mirror tabs not updated: ' + err); }
    }
    return { ok: true, rev: next.rev };
  } finally {
    lock.releaseLock();
  }
}

/* ---------- one-time helpers you can run from the editor ---------- */

// Run once after pasting the files: creates the tabs and loads the starting data from Seed.gs.
function setup() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(STATE_SHEET);
  if (sh && String(sh.getRange('A1').getValue()) !== '') {
    Logger.log('Dashboard_State already has data, nothing changed. Run resetFromSeed() to start over.');
    return;
  }
  writeState_(JSON.parse(JSON.stringify(SEED)));
  Logger.log('Done. Tournament data loaded into the Dashboard_State tab.');
}

// Overwrites the stored tournament with Seed.gs. Only run this if you mean to start over.
function resetFromSeed() {
  var seed = JSON.parse(JSON.stringify(SEED));
  seed.rev = currentRev_() + 1;
  writeState_(seed);
  Logger.log('Tournament reset from Seed.gs.');
}

// Forgot the Admin PIN? Run this, then set a new PIN in the dashboard's Admin tab.
function clearAdminPin() {
  var s = readState_();
  if (s.settings) delete s.settings.pinHash;
  s.rev = Number(s.rev || 0) + 1;
  writeState_(s);
  Logger.log('Admin PIN removed. Open the admin link and set a new one straight away.');
}

/* ---------- storage ---------- */

function stateSheet_() {
  var ss = SpreadsheetApp.getActive();
  var sh = ss.getSheetByName(STATE_SHEET);
  if (!sh) {
    sh = ss.insertSheet(STATE_SHEET);
    sh.getRange('B1').setValue('Tournament data for the dashboard. Do not edit or sort this tab.');
  }
  return sh;
}

function readState_() {
  var cache = CacheService.getScriptCache();
  var hit = cache.get('state');
  if (hit) return JSON.parse(hit);
  var sh = stateSheet_();
  var n = sh.getLastRow();
  var json = '';
  if (n > 0) {
    json = sh.getRange(1, 1, n, 1).getValues().map(function (r) { return String(r[0]); }).join('');
  }
  var s = json ? JSON.parse(json) : JSON.parse(JSON.stringify(SEED));
  if (json.length < 90000) cache.put('state', json || JSON.stringify(s), 21600);
  PropertiesService.getScriptProperties().setProperty('rev', String(s.rev || 0));
  return s;
}

function writeState_(s) {
  var json = JSON.stringify(s);
  var chunks = [];
  for (var i = 0; i < json.length; i += CHUNK) chunks.push([json.substr(i, CHUNK)]);
  var sh = stateSheet_();
  sh.getRange('A:A').clearContent();
  sh.getRange(1, 1, chunks.length, 1).setNumberFormat('@').setValues(chunks);
  SpreadsheetApp.flush();
  var cache = CacheService.getScriptCache();
  if (json.length < 90000) cache.put('state', json, 21600); else cache.remove('state');
  PropertiesService.getScriptProperties().setProperty('rev', String(s.rev || 0));
}

function currentRev_() {
  var r = PropertiesService.getScriptProperties().getProperty('rev');
  if (r === null) return Number(readState_().rev || 0);
  return Number(r);
}

// What the browser gets: everything except the real PIN hash.
function publicState_(s) {
  var c = JSON.parse(JSON.stringify(s));
  c.settings = c.settings || {};
  if (c.settings.pinHash) c.settings.pinHash = 'set';
  return c;
}

function safeJson_(json) {
  return json.replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
}

function writeTables_(rows) {
  var ss = SpreadsheetApp.getActive();
  Object.keys(rows).forEach(function (name) {
    if (!/^Dashboard_(Pairs|Matches|Standings)$/.test(name)) return;
    var data = rows[name] || [];
    var sh = ss.getSheetByName(name) || ss.insertSheet(name);
    sh.clearContents();
    if (!data.length) return;
    var w = data.reduce(function (m, r) { return Math.max(m, r.length); }, 1);
    var vals = data.map(function (r) {
      var out = [];
      for (var i = 0; i < w; i++) {
        var v = r[i] === undefined || r[i] === null ? '' : r[i];
        if (typeof v === 'string' && /^[=+\-@]/.test(v)) v = "'" + v; // never run text as a formula
        out.push(v);
      }
      return out;
    });
    sh.getRange(1, 1, vals.length, w).setValues(vals);
    sh.getRange(1, 1, 1, w).setFontWeight('bold');
    sh.setFrozenRows(1);
  });
}
