const {test}=require('node:test');
const assert=require('node:assert/strict');
const {differences,isPrivate,safeBuildWrite,candidates,native,applyAttributes,verifyDom}=require('../src/deepwoken/site_worker.cjs');
test('privacy guard rejects implicit-public creation, unknown bodies and all unarmed writes',()=>{
  const url='https://deepwoken.co/api/proxy/builds';
  for(const body of [{},{meta:{visibility:'public'}},{meta:{visibility:'unlisted'}},{meta:{visibility:'private',private:false}}])
    assert.equal(safeBuildWrite('POST',url,body,true),false);
  assert.equal(safeBuildWrite('POST',url,{meta:{visibility:'private',private:true}},true),true);
  assert.equal(safeBuildWrite('POST',url,{meta:{visibility:'private'}},false),false);
  assert.equal(safeBuildWrite('POST',url,{visibility:'public',build:{meta:{visibility:'private'}}},true),false);
  assert.equal(safeBuildWrite('POST',url,{private:false,build:{meta:{visibility:'private'}}},true),false);
  assert.equal(safeBuildWrite('POST',url,{meta:{visibility:'private',private:'false'}},true),false);
  assert.equal(safeBuildWrite('POST','https://evil.test/api/proxy/builds',{meta:{visibility:'private'}},true),false);
  assert.equal(safeBuildWrite('DELETE',url,{meta:{visibility:'private'}},true),false);
  assert.equal(safeBuildWrite('PATCH',url+'/existing',{meta:{visibility:'private'}},true),false);
  assert.equal(safeBuildWrite('POST',url+'/existing',{meta:{visibility:'private'}},true),false);
  assert.equal(isPrivate({meta:{private:true}}),false);
});
test('round-trip checks every requested field including snapshots, card removals and gear details',()=>{
  const value={attributes:{base:{Strength:25}},multifaceted:true,talents:['Ghost','Exoskeleton'],
    equipment:{Head:{name:'Aegis',pips:[{stat:'Health'}]}},preShrine:{base:{Strength:40}}};
  assert.deepEqual(differences(value,{...value,talents:['Exoskeleton','Ghost']}),[]);
  assert.deepEqual(differences(value,{...value,multifaceted:false}),['multifaceted']);
  assert.deepEqual(differences(value,{...value,talents:['Ghost']}),['talents']);
  assert.ok(differences(value,{...value,preShrine:{}}).includes('preShrine.base.Strength'));
  assert.ok(differences(value,{...value,equipment:{}}).includes('equipment.Head.name'));
});
test('storage recognition rejects auth-like objects and ambiguous incomplete drafts',()=>{
  assert.deepEqual(candidates({token:'secret',user:{name:'x'}}),[]);
  assert.equal(native({stats:{buildName:'x'}}),undefined);
  const draft={version:3,stats:{buildName:'x'},attributes:{base:{},weapon:{},attunement:{}},talents:[],mantras:[]};
  assert.deepEqual(candidates({draft}).map(x=>x.path),[['draft']]);
});
let pw;
try {pw=require('playwright');}catch {try{pw=require('../scripts/site/node_modules/playwright');}catch{try{pw=require(process.env.NODE_REPL_NODE_MODULE_DIRS+'/playwright');}catch{}}}
test('real headless Chromium applies and reads all 16 semantic attribute controls',{skip:!pw},async()=>{
  const browser=await pw.chromium.launch({channel:process.env.DEEPWOKEN_BROWSER_CHANNEL||'chrome',headless:true});
  try {
    const page=await browser.newPage();
    const attributes={base:{Strength:30,Fortitude:65,Agility:25,Intelligence:0,Willpower:18,Charisma:25},
      weapon:{'Light Wep.':0,'Medium Wep.':87,'Heavy Wep.':0},
      attunement:{Flamecharm:0,Frostdraw:0,Thundercall:0,Galebreathe:0,Shadowcast:80,Ironsing:0,Bloodrend:0}};
    await page.setContent(Object.values(attributes).flatMap(g=>Object.keys(g)).map(k=>`<input aria-label="${k}" value="0">`).join('')+
      '<label><input type="checkbox" checked>Multifaceted no racial stat bonus</label>');
    const before=performance.now();
    await applyAttributes(page,attributes);
    assert.deepEqual(await verifyDom(page,{attributes,multifaceted:true}),[]);
    await page.getByRole('textbox',{name:'Medium Wep.',exact:true}).fill('86');
    assert.deepEqual(await verifyDom(page,{attributes,multifaceted:true}),['attributes.Medium Wep.']);
    console.log(JSON.stringify({benchmark:'offline-headless-16-attributes',elapsed_ms:Math.round(performance.now()-before),ai_calls:0,ai_interventions:0,production:false}));
  } finally {await browser.close();}
});
test('complete native JSON survives a real headless reload/export with zero model calls',{skip:!pw},async()=>{
  const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
  const {run}=require('../src/deepwoken/site_worker.cjs');
  const home=fs.mkdtempSync(path.join(os.tmpdir(),'deepwoken-contract-'));
  const previous=process.env.DEEPWOKEN_SITE_HOME;
  process.env.DEEPWOKEN_SITE_HOME=home;
  const base={version:3,stats:{buildName:'Empty',buildDescription:'',meta:{Race:'None'},traits:{}},
    attributes:{base:{Strength:0},weapon:{'Medium Wep.':0},attunement:{Shadowcast:0}},multifaceted:true,
    talents:[],mantras:[]};
  const payload=structuredClone(base);
  payload.stats.buildName='Complete JSON';payload.stats.buildDescription='UNVERIFIED: game conditions';
  payload.attributes.base.Strength=30;payload.attributes.weapon['Medium Wep.']=87;
  payload.attributes.attunement.Shadowcast=80;payload.talents=['Ghost'];payload.mantras=['Shadow Gun'];
  payload.preShrine={base:{Strength:40}};payload.postShrine={base:{Strength:25}};
  payload.equipment={Head:{name:'Aegis',qualityStars:3,pips:[{rarity:'Rare',stat:'Health'}]}};
  payload.content={mantraModifications:{'Shadow Gun':{gem:'Blue'}}};
  const html=`<a href="/profile/u/fixture-user">fixture-user Builder</a><input aria-label="Build name"><label><input type="checkbox" checked>Multifaceted no racial stat bonus</label>
    <input aria-label="Strength"><input aria-label="Medium Wep."><input aria-label="Shadowcast">
    <button>Save &amp; share</button><button id="export">Download JSON</button><button id="save">Save &amp; get share link</button><script>
    let build=JSON.parse(localStorage.getItem('fixture-native-draft')||'null')||${JSON.stringify(base)};
    function persist(){localStorage.setItem('fixture-native-draft',JSON.stringify(build))}persist();
    const name=document.querySelector('[aria-label="Build name"]');name.value=build.stats.buildName;
    name.addEventListener('input',()=>{build.stats.buildName=name.value;persist()});
    for(const group of Object.values(build.attributes))for(const [key,value]of Object.entries(group))document.querySelector('[aria-label="'+key+'"]').value=value;
    document.getElementById('export').onclick=()=>{const a=document.createElement('a');a.download='build.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(build)],{type:'application/json'}));a.click()};
    document.getElementById('save').onclick=()=>fetch('/api/proxy/builds',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})}).catch(()=>{});
    </script>`;
  const original=pw.chromium.launchPersistentContext.bind(pw.chromium);
  pw.chromium.launchPersistentContext=async(...args)=>{
    const context=await original(...args);
    const newPage=context.newPage.bind(context);
    context.newPage=async()=>{
      const page=await newPage();
      await page.route('https://deepwoken.co/builder',route=>route.fulfill({status:200,contentType:'text/html',body:html}));
      return page;
    };
    return context;
  };
  try {
    const result=await run({action:'apply',save:false,plan:{schema:'deepwoken.site-plan/v1',payload,
      validation:{state:'UNVERIFIED'},visibility:'private',unsupported:[],fingerprint:'fixture'}});
    assert.equal(result.code,'DRAFT_VERIFIED',JSON.stringify(result));
    assert.equal(result.adapter,'native-v3-storage');assert.equal(result.ai_calls,0);assert.equal(result.saved,false);
    console.log(JSON.stringify({benchmark:'offline-full-json-worker',...result,production:false}));
    assert.ok(fs.readdirSync(home).some(name=>name.startsWith('draft-')));
    const unsafe=await run({action:'apply',save:true,account:'fixture-user',plan:{schema:'deepwoken.site-plan/v1',payload,
      validation:{state:'UNVERIFIED'},visibility:'private',unsupported:[],fingerprint:'fixture'}});
    assert.equal(unsafe.code,'PRIVACY_UNSAFE_WRITE_BLOCKED',JSON.stringify(unsafe));
    assert.equal(fs.existsSync(path.join(home,'save.pending.json')),false);
  } finally {
    pw.chromium.launchPersistentContext=original;
    if(previous===undefined) delete process.env.DEEPWOKEN_SITE_HOME;else process.env.DEEPWOKEN_SITE_HOME=previous;
    // Only this test's explicit temporary directory, never a real session.
    fs.rmSync(home,{recursive:true,force:true});
  }
});
