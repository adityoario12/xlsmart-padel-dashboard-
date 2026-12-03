"""Build the Vercel/static site (index.html) from apps-script/Index.html.

The page talks to the Apps Script web app over its JSON API (doGet ?api=state, doPost {fn,args}),
so the Google Sheet stays the data store. The Apps Script URL lives in config.js.

    python3 tools/build_apps_script.py artifact-dashboard.html apps-script/Index.html
    python3 tools/build_web.py apps-script/Index.html index.html
"""
import sys

src = open(sys.argv[1]).read()
out = sys.argv[2]


def rep(old, new):
    global src
    if src.count(old) != 1:
        raise SystemExit('expected exactly one: ' + old[:70])
    src = src.replace(old, new)


HEAD = ('<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>XLSMART Mini Tournament</title><script src="config.js"></script>')
rep('<base target="_top">\n', HEAD + '\n')
rep('<?!= stateJson ?>', '')
rep('const BOOT_VIEW=<?!= viewJson ?>;',
    "const BOOT_VIEW=(()=>{const q=new URLSearchParams(location.search);return{admin:q.get('admin')==='1',view:q.get('view')||''}})();")
# the main script waits until the state has been fetched
rep('<script id="main">', '<script id="main" type="text/plain">')

LOADER = r'''<script>
(function(){
  var API=(window.PADEL_API_URL||'').trim();
  function msg(t){document.getElementById('app').innerHTML='<div style="max-width:560px;margin:15vh auto;padding:24px;font:16px/1.5 system-ui,sans-serif;text-align:center">'+t+'</div>'}
  if(!/^https:\/\/script\.google\.com\/macros\/s\/[^/]+\/exec$/.test(API)){msg('<b>Dashboard not connected yet.</b><br>Put the Google Apps Script web app URL (ending in /exec) in <code>config.js</code>.');return}
  function call(fn,args){return fetch(API,{method:'POST',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify({fn:fn,args:args})}).then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json()}).then(function(d){if(d.error)throw new Error(d.error);return d.result})}
  window.google={script:{get run(){var ok=function(){},no=function(){};var p=new Proxy({},{get:function(_,k){if(k==='withSuccessHandler')return function(f){ok=f;return p};if(k==='withFailureHandler')return function(f){no=f;return p};return function(){call(k,[].slice.call(arguments)).then(function(r){ok(r)},function(e){no(e)})}}});return p}}};
  msg('Loading…');
  fetch(API+'?api=state').then(function(r){return r.json()}).then(function(d){
    if(d.error||!d.result)throw new Error(d.error||'empty');
    document.getElementById('state').textContent=d.result.replace(/</g,'\\u003c');
    var s=JSON.parse(d.result);if(s.settings&&s.settings.event)document.title=s.settings.event;
    var el=document.createElement('script');el.textContent=document.getElementById('main').textContent;document.body.appendChild(el);
  }).catch(function(e){msg('<b>Could not load the tournament.</b><br>Open this test link: <a href="'+API+'?api=state" target="_blank" rel="noopener">Apps Script test</a>.<br>If it shows text starting with {"result", the backend is fine. If it asks you to sign in or says you need access, redeploy the Apps Script with <b>Who has access: Anyone</b>. If it shows the dashboard or an error, paste the latest Code.gs and deploy a new version.<br><small>'+String(e.message||e)+'</small>')});
})();
</script>
</body></html>'''
rep('\n</body></html>\n', '\n' + LOADER + '\n')
open(out, 'w').write(src)
print('ok', len(src))
