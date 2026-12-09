'use strict';
// One JSON request on stdin, one compact JSON response on stdout. No model calls.
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const crypto = require('node:crypto');
const ORIGIN = 'https://deepwoken.co';
const BUILD_URL = ORIGIN + '/builder';
const labels = { 'Light Weapon': 'Light Wep.', 'Medium Weapon': 'Medium Wep.', 'Heavy Weapon': 'Heavy Wep.' };
const hash = value => crypto.createHash('sha256').update(value).digest('hex');
const fail = code => { const error = new Error(code); error.code = code; throw error; };
function native(value) {
  return value && typeof value === 'object' && value.stats &&
    typeof value.stats.buildName === 'string' && value.attributes?.base && value.attributes?.weapon &&
    value.attributes?.attunement && Array.isArray(value.talents) && Array.isArray(value.mantras);
}
function candidates(value, current = [], depth = 0) {
  if (depth > 6 || !value || typeof value !== 'object') return [];
  if (native(value)) return [{path: current, value}];
  return Object.entries(value).flatMap(([key, child]) => candidates(child, [...current, key], depth + 1));
}
function differences(expected, actual, prefix = '') {
  if (Array.isArray(expected)) {
    if (['talents','mantras','favoritedTalents'].includes(prefix)) {
      return JSON.stringify([...expected].sort()) === JSON.stringify([...(actual || [])].sort()) ? [] : [prefix];
    }
    if (!Array.isArray(actual) || expected.length !== actual.length) return [prefix];
    return expected.flatMap((item, i) => differences(item, actual[i], `${prefix}.${i}`));
  }
  if (expected && typeof expected === 'object') {
    return Object.entries(expected).flatMap(([key, value]) => differences(value, actual?.[key], prefix ? `${prefix}.${key}` : key));
  }
  return expected === actual ? [] : [prefix];
}
function isPrivate(value) {
  // Reject contradictions; a mere absence from the feed is never evidence.
  const meta = value?.meta || value;
  return meta?.visibility === 'private' && (meta.private === undefined || meta.private === true) &&
    (value?.visibility === undefined || value.visibility === 'private') &&
    (value?.private === undefined || value.private === true);
}
function safeBuildWrite(method, url, body, armed) {
  if (['GET','HEAD','OPTIONS'].includes(method)) return true;
  // No remote update endpoint has been homologated. Never overwrite an existing
  // build as a side effect of restoring a draft envelope with a stale ID.
  if (!armed || new URL(url).origin !== ORIGIN || !/^\/api\/proxy\/builds\/?$/.test(new URL(url).pathname)) return false;
  if (method !== 'POST') return false;
  if (body?.visibility && body.visibility !== 'private') return false;
  if (body?.meta?.visibility && body.meta.visibility !== 'private') return false;
  if (body?.private !== undefined && body.private !== true) return false;
  if (body?.meta?.private !== undefined && body.meta.private !== true) return false;
  return isPrivate(body) || isPrivate(body?.build);
}
function loadPlaywright() {
  try { return require('playwright'); } catch {}
  try { return require(path.resolve(__dirname,'../../scripts/site/node_modules/playwright')); } catch {}
  for (const dir of (process.env.NODE_REPL_NODE_MODULE_DIRS || '').split(path.delimiter).filter(Boolean)) {
    try { return require(path.join(dir, 'playwright')); } catch {}
  }
  fail('PLAYWRIGHT_MISSING');
}
function stateDir() {
  const dir = path.resolve(process.env.DEEPWOKEN_SITE_HOME || path.join(process.env.LOCALAPPDATA || os.homedir(), 'DeepwokenAutomation'));
  // Session material must never enter this project or a caller's working tree.
  const project = path.resolve(__dirname, '..', '..');
  const relative = path.relative(project, dir);
  if (!relative || (!relative.startsWith('..' + path.sep) && relative !== '..' && !path.isAbsolute(relative))) fail('PROFILE_INSIDE_PROJECT');
  fs.mkdirSync(dir, {recursive: true, mode: 0o700});
  return dir;
}
async function download(page) {
  await page.getByRole('button', {name:'Save & share', exact:true}).click();
  const pending = page.waitForEvent('download', {timeout:15000});
  await page.getByRole('button', {name:'Download JSON', exact:true}).click();
  const event = await pending;
  const file = await event.path();
  if (!file) fail('EXPORT_UNAVAILABLE');
  const value = JSON.parse(fs.readFileSync(file, 'utf8'));
  await event.delete();
  if (!native(value) || value.version !== 3) fail('EXPORT_SCHEMA_CHANGED');
  return value;
}
async function storageCandidates(page) {
  // Only JSON objects matching the native build shape are retained. Cookies and
  // arbitrary storage values never leave the page. No IndexedDB/session token dump.
  return page.evaluate(() => {
    function walk(value, at = [], depth = 0) {
      if (depth > 6 || !value || typeof value !== 'object') return [];
      if (value.stats && typeof value.stats.buildName === 'string' && value.attributes?.base &&
          value.attributes?.weapon && value.attributes?.attunement && Array.isArray(value.talents) && Array.isArray(value.mantras)) return [{path:at, value}];
      return Object.entries(value).flatMap(([key, child]) => walk(child, [...at,key], depth+1));
    }
    const result = [];
    for (const key of Object.keys(localStorage)) {
      try { for (const item of walk(JSON.parse(localStorage.getItem(key)))) result.push({key,...item}); } catch {}
    }
    return result;
  });
}
async function applyStorage(page, payload) {
  // Discover by an observable marker written by the application's own UI.
  // Never hardcode a storage key or assume that an export equals an internal store.
  const name = page.getByRole('textbox', {name:'Build name', exact:true});
  const originalName = await name.inputValue();
  const marker = 'automation-probe-' + crypto.randomUUID();
  let selected;
  try {
    await name.fill(marker); await name.press('Tab');
    await page.waitForFunction(marker => {
      function has(v, d=0) { return d < 7 && v && typeof v==='object' &&
        (v.stats?.buildName === marker || Object.values(v).some(x => has(x,d+1))); }
      return Object.keys(localStorage).some(key => {try{return has(JSON.parse(localStorage.getItem(key)));}catch{return false;}});
    }, marker, {timeout:5000});
    const found = (await storageCandidates(page)).filter(x => x.value.stats.buildName === marker);
    if (found.length !== 1 || found[0].value.version !== 3) return false;
    selected = found[0];
  } catch (e) {
    if (!e.name?.includes('Timeout')) throw e;
    return false;
  } finally {
    await name.fill(originalName); await name.press('Tab');
    if (selected) await page.waitForFunction(({key,at,originalName})=>{
      try {let value=JSON.parse(localStorage.getItem(key));for(const part of at)value=value[part];return value.stats.buildName===originalName;}catch{return false;}
    },{key:selected.key,at:selected.path,originalName},{timeout:5000});
  }
  // Preserve envelope, computed fields, and unrelated storage. This remains a
  // capability-gated adapter; export round-trip below is mandatory before save.
  await page.evaluate(({key, at, payload}) => {
    const envelope = JSON.parse(localStorage.getItem(key));
    let target = envelope;
    for (const part of at) target = target[part];
    for (const [field,value] of Object.entries(payload)) target[field] = value;
    localStorage.setItem(key, JSON.stringify(envelope));
  }, {key:selected.key, at:selected.path, payload});
  await page.reload({waitUntil:'domcontentloaded'});
  await page.getByRole('textbox', {name:'Build name', exact:true}).waitFor();
  return true;
}
async function selectMeta(page, key, value) {
  // Observed native selects have no accessible labels. Scope by their visible
  // metadata label, not by positional indexes or generated Vue IDs.
  const select = page.locator('div').filter({has:page.locator(':scope > .meta-control > select')})
    .filter({has:page.getByText(key, {exact:true})}).locator(':scope > .meta-control > select');
  if (await select.count() !== 1) fail('META_SELECTOR_CHANGED');
  await select.selectOption(value);
}
async function applyAttributes(page, attributes) {
  for (const group of Object.values(attributes)) for (const [key,value] of Object.entries(group)) {
    const input = page.getByRole('textbox', {name:labels[key] || key, exact:true});
    await input.fill(String(value)); await input.press('Tab');
  }
}
async function applyDom(page, payload) {
  // A safe fallback covers simple builds. Complex native content needs the
  // discovered serialization adapter; never silently drop cards or equipment.
  if (payload.talents.length || payload.mantras.length || payload.weapons || payload.enchant ||
      payload.equipment || payload.content || payload.weaponStars || payload.motif || payload.stats.meta.Outfit !== 'None') fail('NATIVE_DRAFT_ADAPTER_UNAVAILABLE');
  await page.getByRole('textbox', {name:'Build name',exact:true}).fill(payload.stats.buildName);
  for (const key of ['Race','Oath','Origin','Murmur','Bell']) {
    if (payload.stats.meta[key] !== 'None') await selectMeta(page,key,payload.stats.meta[key]);
  }
  await page.getByRole('checkbox', {name:/^Multifaceted/}).setChecked(payload.multifaceted);
  for (const [label,snapshot] of [['Pre-Shrine',payload.preShrine],['Post-Shrine',payload.postShrine]]) {
    if (Object.keys(snapshot).length) {
      await applyAttributes(page,snapshot);
      await page.getByRole('button',{name:'Save '+label,exact:true}).click();
    }
  }
  await applyAttributes(page,payload.attributes);
  for (const [key,value] of Object.entries(payload.stats.traits)) await page.getByRole('textbox',{name:key,exact:true}).fill(String(value));
  for (const [field,value] of Object.entries(payload.stats)) {
    if (/^(boon|flaw)\d$/.test(field) && value !== 'None') {
      const key = field.startsWith('boon') ? 'Boon' : 'Flaw';
      const container = page.locator('div').filter({has:page.getByText(`${key} ${field.slice(-1)}`,{exact:true})});
      const selects = container.locator(':scope > select');
      if (await selects.count() !== 1) fail('SELECTOR_CHANGED');
      await selects.selectOption(value);
    }
  }
  const description = page.getByRole('textbox',{name:'Build description',exact:true});
  if (!await description.isVisible()) await page.getByText('Description & tags',{exact:true}).click();
  await description.fill(payload.stats.buildDescription);
}
async function verifyDom(page,payload) {
  const diff = [];
  for (const group of Object.values(payload.attributes)) for (const [key,value] of Object.entries(group)) {
    if (Number(await page.getByRole('textbox',{name:labels[key] || key,exact:true}).inputValue()) !== value) diff.push('attributes.'+key);
  }
  if (await page.getByRole('checkbox',{name:/^Multifaceted/}).isChecked() !== payload.multifaceted) diff.push('multifaceted');
  return diff;
}
async function inspect(page, context, network) {
  const dom = await page.locator('input,select,textarea,button').evaluateAll(elements => elements.map(e => ({
    tag:e.tagName,role:e.getAttribute('role'),name:e.getAttribute('aria-label') || e.getAttribute('placeholder') || (e.tagName==='BUTTON' ? e.textContent.trim().slice(0,80) : null),
    type:e.type,options:e.tagName==='SELECT' ? [...e.options].map(x=>({value:x.value,label:x.label})) : undefined
  })));
  const drafts = await storageCandidates(page);
  const storage = await page.evaluate(async () => ({localStorageKeys:Object.keys(localStorage).length,
    sessionStorageKeys:Object.keys(sessionStorage).length, indexedDbNames: typeof indexedDB.databases==='function' ? (await indexedDB.databases()).map(x=>x.name) : []}));
  return {ok:true,code:'INSPECTED',dom,network:[...network.values()],storage:{...storage,
    nativeV3DraftCandidates:drafts.filter(x=>x.value.version===3).length},
    api:{observed:[...network.values()].filter(x=>x.path.startsWith('/api/')),
         directWrites:'disabled: no verified create-private contract'},
    scripts:await page.locator('script[src]').evaluateAll(es=>es.map(e=>e.src).filter(u=>u.startsWith('https://deepwoken.co/')))};
}
async function run(request) {
  const started = performance.now();
  const home = stateDir();
  let lock;
  try { lock = fs.openSync(path.join(home,'executor.lock'),'wx'); }
  catch { return {ok:false,code:'SESSION_BUSY',retryable:true,ai_calls:0}; }
  let context, browser, armed=false, blockedWrite=false;
  let notifyBlocked;
  const privacyBlocked=new Promise(resolve=>{notifyBlocked=resolve;});
  let phase = 'launch';
  try {
    const {chromium} = loadPlaywright();
    const action = request.action;
    const channel = process.env.DEEPWOKEN_BROWSER_CHANNEL || 'chrome';
    if (action === 'logout') {
      // Clear only this engine's dedicated session; never the user's Firefox.
      context = await chromium.launchPersistentContext(path.join(home,'profile'),{channel,headless:true});
      await context.clearCookies();
      const page=await context.newPage();
      await page.goto(BUILD_URL,{waitUntil:'domcontentloaded',timeout:30000});
      await page.evaluate(()=>{localStorage.clear();sessionStorage.clear();});
      return {ok:true,code:'LOGGED_OUT',ai_calls:0};
    }
    const isolated = action === 'inspect';
    if (isolated) {
      browser = await chromium.launch({channel,headless:true}); context=await browser.newContext({acceptDownloads:true,serviceWorkers:'block'});
    } else context=await chromium.launchPersistentContext(path.join(home,'profile'),{channel,headless:action!=='login',acceptDownloads:true,serviceWorkers:'block'});
    context.setDefaultTimeout(12000);
    const network = new Map();
    // Capture only method/path/status, never headers, bodies, cookies or query strings.
    context.on('response', response => {
      const url = new URL(response.url());
      if (url.origin===ORIGIN) {
        const method=response.request().method(); const pathname=url.pathname.replace(/\d{10,}/g,':id');
        network.set(method+' '+pathname,{method,path:pathname,status:response.status()});
      }
    });
    const cache = path.join(home,'cache'); fs.mkdirSync(cache,{recursive:true,mode:0o700});
    await context.route('**/*',async route=>{
      const req=route.request(), url=new URL(req.url());
      if(action==='login' && !(url.origin===ORIGIN && url.pathname.startsWith('/api/proxy/builds'))) return route.continue();
      if (!['GET','HEAD','OPTIONS'].includes(req.method())) {
        let body; try { body=req.postDataJSON(); } catch {}
        if (!safeBuildWrite(req.method(),req.url(),body,armed)) {
          if (url.origin===ORIGIN && url.pathname.startsWith('/api/proxy/builds')) {blockedWrite=true;notifyBlocked();}
          return route.abort('blockedbyclient');
        }
      }
      // Cache only fingerprinted public same-origin JS/CSS; never API/HTML/user data.
      if(req.method()==='GET' && url.origin===ORIGIN && /^\/_nuxt\/[\w.-]+\.(js|css)$/.test(url.pathname) && !url.search) {
        const file=path.join(cache,hash(url.href)+'.json');
        try {
          const entry=JSON.parse(fs.readFileSync(file,'utf8'));
          if(Date.now()-entry.time<86400000) return route.fulfill({status:200,contentType:entry.contentType,body:Buffer.from(entry.body,'base64')});
        } catch {}
        try {
          const response=await route.fetch({timeout:20000});
          if(response.status()===200) {
            const body=await response.body(), contentType=response.headers()['content-type'];
            if(body.length<8*1024*1024 && /javascript|css/.test(contentType||'')) fs.writeFileSync(file,JSON.stringify({time:Date.now(),contentType,body:body.toString('base64')}));
          }
          return route.fulfill({response});
        } catch { return route.abort(); }
      }
      return route.continue();
    });
    const page=await context.newPage();
    phase='navigate';
    for(let attempt=0; ;attempt++) {
      try {await page.goto(BUILD_URL,{waitUntil:'domcontentloaded',timeout:30000}); break;}
      catch(e) {if(attempt>=1 || /ERR_NAME_NOT_RESOLVED/.test(e.message)) throw e;}
    }
    await page.getByRole('textbox',{name:'Build name',exact:true}).waitFor();
    if(action==='login') {
      // User performs OAuth in this window. No credentials exported to JSON/files.
      await page.waitForFunction(()=>[...document.querySelectorAll('a[href^="/profile/u/"]')].length>0,null,{timeout:480000});
      return {ok:true,code:'SESSION_READY',ai_calls:0};
    }
    if(action==='inspect') return await inspect(page,context,network);
    const profiles=page.locator('a[href^="/profile/u/"]');
    // Authentication hydrates after the editor controls become available.
    // Login already waits for this same contract before reporting readiness.
    await profiles.first().waitFor({state:'attached',timeout:10000}).catch(error=>{
      if(error.name!=='TimeoutError') throw error;
    });
    const account=await profiles.count()===1 ? decodeURIComponent((await profiles.getAttribute('href')).split('/').pop()) : null;
    if(action==='status') return {ok:!!account,code:account?'SESSION_READY':'AUTH_REQUIRED',account,
      pending_save:fs.existsSync(path.join(home,'save.pending.json')),ai_calls:0};
    const pendingFile=path.join(home,'save.pending.json');
    if(action==='recover') {
      let url; try {url=new URL(request.url);}catch{fail('INVALID_BUILD_URL');}
      if(url.origin!==ORIGIN || url.pathname!=='/builder' || !/^[a-zA-Z0-9_-]{1,100}$/.test(url.searchParams.get('id')||'')) fail('INVALID_BUILD_URL');
      if(!account || account!==request.account) fail('ACCOUNT_MISMATCH');
      if(!fs.existsSync(pendingFile)) fail('NO_PENDING_SAVE');
      const pending=JSON.parse(fs.readFileSync(pendingFile,'utf8'));
      if(pending.account!==account) fail('ACCOUNT_MISMATCH');
      await page.goto(url.href,{waitUntil:'domcontentloaded'});
      const saved=await download(page);
      if(!isPrivate(saved) || differences(pending.plan.payload,saved).length || !await page.getByText('Private',{exact:true}).isVisible()) fail('RECOVERY_NOT_VERIFIED');
      const result={ok:true,code:'RECOVERED_PRIVATE',url:url.href,fingerprint:pending.plan.fingerprint,visibility:'private',validation:pending.plan.validation,ai_calls:0};
      fs.writeFileSync(path.join(home,'receipt-'+crypto.randomUUID()+'.json'),JSON.stringify(result),{mode:0o600,flag:'wx'});
      fs.unlinkSync(pendingFile);
      return result;
    }
    if(action!=='apply') fail('UNKNOWN_ACTION');
    const plan=request.plan;
    if(plan?.schema!=='deepwoken.site-plan/v1' || !native(plan.payload) || plan.visibility!=='private' ||
      !['VALID','UNVERIFIED'].includes(plan.validation?.state) || plan.unsupported?.length ||
      (!plan.payload.multifaceted && !plan.multifaceted_exception)) fail('INVALID_PLAN');
    if(request.save && (!account || account!==request.account)) fail(account?'ACCOUNT_MISMATCH':'AUTH_REQUIRED');
    if(request.save && fs.existsSync(pendingFile)) fail('PENDING_SAVE_REQUIRES_RECOVERY');
    // Keep a build-only recovery checkpoint, not a copy of the browser's storage.
    phase='checkpoint';
    const previous=await download(page);
    const checkpoint=path.join(home,'draft-'+crypto.randomUUID()+'.json');
    fs.writeFileSync(checkpoint,JSON.stringify(previous),{mode:0o600,flag:'wx'});
    phase='apply';
    const usedStorage=await applyStorage(page,plan.payload);
    if(!usedStorage) await applyDom(page,plan.payload);
    phase='verify';
    let diff=await verifyDom(page,plan.payload);
    const exported=await download(page);
    diff=[...diff,...differences(plan.payload,exported)];
    if(diff.length) return {ok:false,code:'ROUNDTRIP_MISMATCH',fields:diff.slice(0,30),checkpoint:path.basename(checkpoint),ai_calls:0};
    if(!request.save) return {ok:true,code:'DRAFT_VERIFIED',adapter:usedStorage?'native-v3-storage':'semantic-dom',
      fingerprint:plan.fingerprint,validation:plan.validation,elapsed_ms:Math.round(performance.now()-started),ai_calls:0,interventions:0,saved:false};
    phase='save';
    fs.writeFileSync(pendingFile,JSON.stringify({account,plan}),{mode:0o600,flag:'wx'});
    await page.getByRole('button',{name:'Save & share',exact:true}).click();
    // Any first write carrying public/default/unknown visibility is aborted by route.
    // No retries after submission: a lost response might already have committed.
    armed=true;
    await page.getByRole('button',{name:'Save & get share link',exact:true}).click();
    if(blockedWrite) fail('PRIVACY_UNSAFE_WRITE_BLOCKED');
    const privateOption=page.getByRole('radio',{name:'Private',exact:true});
    if(await privateOption.isVisible()) {
      await privateOption.check();
      const save=page.getByRole('button',{name:'Save',exact:true});
      if(await save.count()===1) await save.click();
    }
    await Promise.race([
      page.waitForURL(url=>url.origin===ORIGIN && url.pathname==='/builder' && !!url.searchParams.get('id'),{timeout:15000}),
      privacyBlocked.then(()=>fail('PRIVACY_UNSAFE_WRITE_BLOCKED'))
    ]);
    armed=false;
    await page.reload({waitUntil:'domcontentloaded'});
    const saved=await download(page);
    diff=differences(plan.payload,saved);
    const privateBadge=page.getByText('Private',{exact:true});
    if(diff.length || !isPrivate(saved) || !await privateBadge.isVisible()) fail('SAVE_NOT_VERIFIED');
    const result={ok:true,code:'SAVED_PRIVATE',url:page.url(),visibility:'private',account,
      validation:plan.validation,fingerprint:plan.fingerprint,elapsed_ms:Math.round(performance.now()-started),ai_calls:0,interventions:0};
    fs.writeFileSync(path.join(home,'receipt-'+crypto.randomUUID()+'.json'),JSON.stringify(result),{mode:0o600,flag:'wx'});
    fs.unlinkSync(pendingFile);
    return result;
  } catch(error) {
    let code=error.code || (/ERR_NAME_NOT_RESOLVED/.test(error.message)?'NETWORK_DNS_BLOCKED':/Timeout/.test(error.name)?'SITE_TIMEOUT':'SITE_CONTRACT_CHANGED');
    if(blockedWrite) code='PRIVACY_UNSAFE_WRITE_BLOCKED';
    if(blockedWrite) {const file=path.join(home,'save.pending.json');if(fs.existsSync(file))fs.unlinkSync(file);}
    if(phase==='save' && code!=='PRIVACY_UNSAFE_WRITE_BLOCKED') code='SAVE_OUTCOME_UNKNOWN';
    if(request.diagnostics && context) {
      const page=context.pages().at(-1);
      if(page) await page.screenshot({path:path.join(home,'diagnostic-'+Date.now()+'.png')}).catch(()=>{});
    }
    return {ok:false,code,phase,retryable:!['save','verify'].includes(phase),
      elapsed_ms:Math.round(performance.now()-started),ai_calls:0};
  } finally {
    if(context) await context.close().catch(()=>{});
    if(browser) await browser.close().catch(()=>{});
    if(lock!==undefined) {fs.closeSync(lock);fs.unlinkSync(path.join(home,'executor.lock'));}
  }
}
module.exports={native,candidates,differences,isPrivate,safeBuildWrite,run,applyAttributes,verifyDom};
if(require.main===module) {
  let input='';process.stdin.setEncoding('utf8');process.stdin.on('data',chunk=>input+=chunk);
  process.stdin.on('end',async()=>{
    let result;
    try {result=await run(JSON.parse(input));}
    catch(error) {result={ok:false,code:error.code||'INVALID_REQUEST',ai_calls:0};}
    process.stdout.write(JSON.stringify(result)+'\n');
    process.exitCode=result.ok?0:4;
  });
}
