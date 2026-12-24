const { chromium } = require('playwright-core');
const fs = require('fs');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',args:['--no-sandbox','--allow-file-access-from-files']});
 const page=await browser.newPage({viewport:{width:1500,height:1000}});
 for(const id of process.argv.slice(2)){
  await page.goto('file:///E:/3D%E5%9C%B0%E5%9B%BE/tianjin-guide/photos/candidates/'+id+'.jpg');
  await page.screenshot({path:'E:/3D地图/tianjin-guide/research/'+id+'.png'});
  console.log(id, await page.title());
 }
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
