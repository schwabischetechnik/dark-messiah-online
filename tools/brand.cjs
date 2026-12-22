// Render the vector identity, the repository header and the link preview.
const {chromium} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const dir = 'docs/assets/brand/';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.BROWSER_PATH});
 try {
  const page=await browser.newPage();
  const url=file=>pathToFileURL(path.resolve(dir,file)).href;
  await page.goto(pathToFileURL(path.resolve('entwurf/index.html')).href);
  for(const [name,width,height] of [['icon',1024,1024],['wordmark',1360,332],['banner',1920,640],['social',1280,640]]){
   await page.setViewportSize({width,height});
   const small=['icon','wordmark'].includes(name);
   const html=small? '<img width="100%" src="'+url(name==='icon'?'crest.svg':'wordmark.svg')+'">':
    '<img width="100%" height="100%" style="object-fit:cover;object-position:30% center" src="'+url('valley.webp')+'">'+
    '<div style="background:linear-gradient(90deg,#090f12ee,transparent 58%);position:absolute;inset:0;display:grid;place-items:center">'+
    '<div style="width:39%;margin-right:54%;text-align:center"><img width="25%" src="'+url('crest.svg')+'"><br><img width="100%" src="'+url('wordmark.svg')+'"></div></div>';
   await page.setContent('<style>body{margin:0}img{vertical-align:middle}</style>'+html);
   await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())));
   await page.screenshot({path:dir+name+(small?'.png':'.jpg'),omitBackground:small,...(small?{}:{quality:92})});
  }
 } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
