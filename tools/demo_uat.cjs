const {siteBase, siteRelative, launchBrowser, waitForDemo}=require('./uat_browser.cjs');
const fs=require('fs');
const path=require('path');
const base=siteBase();
const output=path.resolve(process.env.UAT_OUTPUT_DIR||'uat-screenshots');
const date=new Date().toISOString().slice(0,10);
fs.mkdirSync(output,{recursive:true});
(async()=>{
const {browser, launchEvidence}=await launchBrowser();
const page=await browser.newPage(); const errors=[];page.on('pageerror',e=>errors.push(e.message));
const report={viewports:[],errors,browserLaunch:launchEvidence};
await page.route('**/*', route => siteRelative(route.request().url(),base) === null ? route.abort() : route.continue());
async function section(link){
 const menu=page.locator('[data-location-nav] details');
 if(!await menu.evaluate(e=>e.open))await page.locator('[data-location-nav] summary').click();
 await link.click();
}
for(const [width,height] of [[768,1024],[375,812],[1280,800]]){
 await page.setViewportSize({width,height});await page.goto(base+'/demos.html#microbiome');
 const cases=await page.locator('#workflow option').evaluateAll(es=>es.map(e=>e.value));
 let jumps=0;
 for(const id of cases){
  await page.locator('#workflow').selectOption(id);
  if(await page.locator('article:visible').count()!==1)throw Error('visible panel '+id);
  const state=await page.evaluate(()=>({w:innerWidth,sw:document.documentElement.scrollWidth}));
  if(state.sw>state.w+1)throw Error('overflow '+id+' '+width);
  const buttons=page.locator('[data-location-links] a');
  for(let i=1;i<await buttons.count();i++){
   await section(buttons.nth(i));
   const ok=await page.evaluate(()=>{const el=document.activeElement;const a=el.getBoundingClientRect(),b=Number(document.querySelector('[data-location-nav]').dataset.locationOffset);return el.classList.contains('step')&&a.top>=b-1&&a.top<innerHeight;});
   if(!ok)throw Error('jump hidden '+id+' '+i+' '+width);
   jumps++;
  }
 }
 report.viewports.push({width,height,cases:cases.length,jumps});
}
await page.setViewportSize({width:375,height:812});await page.locator('#workflow').selectOption('microbiome');
await section(page.locator('[data-location-links]').getByRole('link',{name:'2. Samples',exact:true}));
report.mobile=await page.evaluate(()=>({sampleTop:document.activeElement.getBoundingClientRect().top,toolbarBottom:Number(document.querySelector('[data-location-nav]').dataset.locationOffset),sidewaysTables:[...document.querySelectorAll('#microbiome .scroll')].filter(e=>e.scrollWidth>e.clientWidth+1).length}));
await page.screenshot({path:path.join(output,date+'-mobile-samples.png')});
await page.locator('#microbiome').getByText('Record sources',{exact:true}).click();
if(!await page.locator('#microbiome .step').last().locator('.evidence').isVisible())throw Error('source disclosure');
await section(page.locator('[data-location-links] a').first());
const dl=page.waitForEvent('download');await page.locator('#microbiome a[download]').first().click();const download=await dl;JSON.parse(fs.readFileSync(await download.path()));
report.download=true;
report.worksheets=[];
for(const id of ['weather-points','weather-points-budget','atb-export','atb-export-budget','research-relationships','facility-status','bibliography','soil-metadata','load-baseline','latin-america-regions','china-cooling-balance','world-bioenergy-columns','world-geothermal-grades','world-crop-rates','world-capture-residual','world-industry-response','world-desalination-electricity','world-coefficient-gaps','world-retirement-parameters']){
 await page.goto(base+'/index.html');
 await page.locator('a.demo-link[href="demos.html#'+id+'"]').click();
 await waitForDemo(page,id);
 if(await page.locator('#workflow').inputValue()!==id)throw Error('landing link '+id);
 await section(page.locator('[data-location-links]').getByRole('link',{name:'Worksheet',exact:true}));
 if(await page.evaluate(()=>document.activeElement.id)!==id+'-worksheet')throw Error('worksheet focus '+id);
 const [file]=await Promise.all([page.waitForEvent('download'),page.locator('#'+id).getByText('Download worksheet CSV',{exact:true}).click()]);
 const name=id+'-worksheet.csv';
 if(file.suggestedFilename()!==name || !fs.readFileSync(await file.path()).equals(fs.readFileSync(path.join(__dirname,'../docs/data/demos',name))))throw Error('worksheet download '+id);
 report.worksheets.push(id);
}
await page.goto(base+'/index.html');
await page.locator('a.demo-link[href="demos.html#daymet-calendar"]').click();
const daymet=page.locator('#daymet-calendar');
await waitForDemo(page,'daymet-calendar');
if(!await daymet.isVisible())throw Error('Daymet landing link');
const files={};
for(const label of ['Download temperatures CSV','Download Croissant metadata']){
 const [download]=await Promise.all([page.waitForEvent('download'),daymet.getByText(label,{exact:true}).click()]);
 files[label]={name:download.suggestedFilename(),bytes:fs.readFileSync(await download.path())};
}
const csv=files['Download temperatures CSV'], metadata=JSON.parse(files['Download Croissant metadata'].bytes);
const resource=metadata.distribution[0];
if(resource.contentUrl!==csv.name || resource.sha256!==require('crypto').createHash('sha256').update(csv.bytes).digest('hex'))throw Error('Daymet download checksum');
report.daymetPackage=true;
await page.goto(base+'/demos.html#microbiome');
await page.locator('[data-location-nav] summary').focus();await page.keyboard.press('Enter');await page.keyboard.press('Tab');await page.keyboard.press('Tab');await page.keyboard.press('Enter');
report.keyboard=await page.evaluate(()=>document.activeElement.id==='microbiome-step-1');
if(!report.keyboard)throw Error('keyboard jump');
await page.goto(base+'/demos.html#not-a-demo');if(await page.locator('#workflow').inputValue()!=='evidence')throw Error('hash fallback');
await page.goto(base+'/demos.html#facility-status');await page.screenshot({path:path.join(output,date+'-mobile-status.png')});
for(const id of ['weather-points','weather-points-budget','atb-export','atb-export-budget','research-relationships']){
 await page.goto(base+'/demos.html#'+id);
 await page.screenshot({path:path.join(output,date+'-mobile-'+id+'.png')});
}
const cdp=await page.context().newCDPSession(page);await cdp.send('Network.enable');await cdp.send('Network.setCacheDisabled',{cacheDisabled:true});await cdp.send('Emulation.setCPUThrottlingRate',{rate:4});
await page.goto(base+'/demos.html#microbiome');
report.cpu4xLocal=await page.evaluate(()=>{const n=performance.getEntriesByType('navigation')[0];return{loadMs:n.loadEventEnd,domMs:n.domContentLoadedEventEnd,bytes:n.decodedBodySize,resources:performance.getEntriesByType('resource').map(r=>r.name)}});
await section(page.locator('[data-location-links]').getByRole('link',{name:'2. Samples',exact:true}));
report.cpu4xLocal.jumpWorked=await page.evaluate(()=>document.activeElement.classList.contains('step'));
await browser.close();fs.writeFileSync(path.join(output,'results.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));if(errors.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exit(1)});
