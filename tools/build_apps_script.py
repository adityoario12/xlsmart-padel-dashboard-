import re, sys, json
src = open(sys.argv[1]).read()
out = sys.argv[2]

def rep(old, new, count=1):
    global src
    n = src.count(old)
    if n != count:
        raise SystemExit('expected %d got %d for: %s' % (count, n, old[:80]))
    src = src.replace(old, new)

# head: HtmlService sets title/viewport; drop claude meta
src = re.sub(r'^<title>.*?</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n', '', src, flags=re.S)
src = '<!DOCTYPE html>\n<html><head><base target="_top">\n' + src
# state comes from the sheet via template
src = re.sub(r'(<script type="application/json" id="state">).*?(</script>)', r'\1<?!= stateJson ?>\2', src, count=1, flags=re.S)
# css/head end
rep('</style>\n<div id="app"></div>', '</style>\n</head><body><div id="app"></div>')
src = src.rstrip()
assert src.endswith('</script>')
src += '\n</body></html>\n'

# globals
rep("const LOCAL=!!window.__padelLocal;",
    "const LOCAL=false;const BOOT_VIEW=<?!= viewJson ?>;")
rep("let ART=null,CAN=LOCAL,",
    "let srvRev=S.rev||0,dirty=false,srvTok=null,CAN=false,")
rep("const unlocked=()=>!S.settings.pinHash||ss.get('padel-pin')===S.settings.pinHash;",
    "const unlocked=()=>!S.settings.pinHash||!!ss.get('padel-pin');")

# saving -> google.script.run
start = src.index('function buildHtml(){')
end = src.index('let toastT;')
src = src[:start] + r'''function run(fn,...args){return new Promise((ok,no)=>google.script.run.withSuccessHandler(ok).withFailureHandler(no)[fn](...args))}
function sheetRows(){
  const tm=times(),tname=id=>id?tn(id):'TBD';
  const pairs=[['Pair','Player 1','Player 2','Status','Pool']].concat(S.teams.map(t=>{const pool=POOLS.find(p=>(S.pools[p]||[]).includes(t.id))||'';return[t.name,t.p1,t.p2,t.status,pool]}));
  const matches=[['Match','Stage','Pool','Court','Planned','Pair A','Pair B','Games A','Games B','Status','Note']].concat(S.matches.map(m=>{const[a,b]=sides(m);return[label(m),m.stage,m.pool||'',cnameRaw(m.court),fmt(tm[m.id].plan),tname(a),tname(b),m.sa??'',m.sb??'',m.status,m.wo?'Walkover: '+m.wo:'']}));
  const st=[['Pool','Rank','Pair','P','W','L','GF','GA','GD']];
  if(S.phase==='pools'||S.phase==='ko'||S.phase==='done')POOLS.forEach(p=>standings(p).list.forEach(r=>st.push([p,r.rank,tn(r.id),r.P,r.W,r.L,r.GF,r.GA,r.GD])));
  return{Dashboard_Pairs:pairs,Dashboard_Matches:matches,Dashboard_Standings:st};
}
function log(m){S.log.unshift({t:Date.now(),m});S.log=S.log.slice(0,300)}
async function commit(msg){
  if(msg)log(msg);
  S.rev=(S.rev||0)+1;
  closeModal();render();
  if(saving){dirty=true;return}
  saving=true;toast('Saving…',0);
  let rows=null;try{rows=sheetRows()}catch(e){}
  try{
    const r=await run('saveState',JSON.stringify(S),srvRev,srvTok===null?(ss.get('padel-pin')||''):srvTok,rows);
    saving=false;
    if(r.ok){srvRev=r.rev;srvTok=ss.get('padel-pin')||'';if(dirty){dirty=false;commit();return}toast('Saved. Every screen updates within a few seconds.')}
    else if(r.error==='conflict'){dirty=false;S=JSON.parse(r.state);srvRev=S.rev;render();toast('Another admin saved first. Their version is loaded; please redo your last change.',8000)}
    else if(r.error==='pin'){dirty=false;ss.set('padel-pin','');srvTok='';S=JSON.parse(r.state);srvRev=S.rev;render();toast('Admin PIN not accepted (it may have changed). Log in again; nothing was saved.',8000)}
    else{toast('Could not save ('+r.error+'). Try again.',6000)}
  }catch(e){saving=false;toast('Could not reach Google to save. Check the connection and try again.',6000)}
}
async function poll(){
  if(saving||dirty||autoRun||document.querySelector('.modalbg')||document.querySelector('.reveal'))return;
  try{const r=await run('getUpdate',srvRev);if(r&&!saving&&!dirty&&!autoRun&&!document.querySelector('.modalbg')){S=JSON.parse(r);srvRev=S.rev;render()}}catch(e){}
}
''' + src[end:]

# PIN: verify on server, token survives PIN change
rep("async pinCheck(){const v=document.getElementById('pin-in').value.trim(),h=await pinHash(v);if(h===S.settings.pinHash){",
    "async pinCheck(){const v=document.getElementById('pin-in').value.trim(),h=await pinHash(v);let good=false;try{good=await run('checkPin',h)}catch(e){document.getElementById('pin-err').textContent='Could not reach Google. Try again.';return}if(good){srvTok=h;CAN=true;")
rep("const had=!!S.settings.pinHash,h=await pinHash(a);S.settings.pinHash=h;ss.set('padel-pin',h);commit(",
    "const had=!!S.settings.pinHash,h=await pinHash(a);if(srvTok===null)srvTok=ss.get('padel-pin')||'';S.settings.pinHash=h;ss.set('padel-pin',h);commit(")
rep("'No PIN yet. Anyone with edit access gets admin tools straight away.')+' Only people with edit access to this page can save changes, PIN or not.</p>",
    "'No PIN yet. Anyone who opens the admin link can change the tournament, so set one now.')+' The PIN is checked by Google on every save.</p>")

# CSV export via browser download
rep("try{const dl=window.claude?await window.claude.use('downloads'):null;if(!dl){toast('Downloads are not available in this view.');return}await dl.save({filename:'padel-results.csv',data:csv})}catch(e){toast('Export cancelled or unavailable.')}",
    "try{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\\ufeff'+csv],{type:'text/csv'}));a.download='padel-results.csv';document.body.appendChild(a);a.click();a.remove()}catch(e){toast('Download blocked here. The same data is in the Dashboard_Matches tab of the Sheet.',6000)}")

# boot: admin link, big screen link, polling
start = src.index('(function hook(n){')
end = src.index("setInterval(()=>{if(!document.querySelector('.modalbg')")
src = src[:start] + "setInterval(poll,8000);\n" + src[end:]
rep("addEventListener('hashchange',()=>{tvIdx=0;render()});\nrender();",
    "addEventListener('hashchange',()=>{tvIdx=0;render()});\nif(BOOT_VIEW.admin||ss.get('padel-pin'))CAN=true;\nif(BOOT_VIEW.view&&location.hash.slice(1)!==BOOT_VIEW.view){try{location.hash=BOOT_VIEW.view}catch(e){}}\nrender();")

for bad in ['window.claude', 'ART.', 'buildHtml', 'MAIN_TEXT)']:
    if bad in src:
        print('WARNING leftover', bad)
open(out, 'w').write(src)
print('ok', len(src))
