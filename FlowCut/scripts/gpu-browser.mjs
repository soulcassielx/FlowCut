import { createRequire } from 'node:module';
import { join } from 'node:path';
import { homedir } from 'node:os';
import { existsSync, readFileSync } from 'node:fs';
const home = process.env.FLOWCUT_HOME || join(homedir(), '.flowcut');
const marker=join(home,'layout.json');
const active=join(home,'active.json');
const id=process.env.FLOWCUT_RUNTIME_ID || (existsSync(active)?JSON.parse(readFileSync(active,'utf8')).runtime_id:'v05');
if(!/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(id)) throw Error('Invalid runtime ID');
const req=existsSync(marker)&&process.env.FLOWCUT_LEGACY_LOCAL!=='1'?createRequire(join(home,'runtimes',id,'package.json')):createRequire(import.meta.url);
const { chromium }=req('playwright');
const browser = await chromium.launch({headless:true,...(process.env.HYPERFRAMES_BROWSER_PATH?{executablePath:process.env.HYPERFRAMES_BROWSER_PATH}:{}),args:['--use-gl=angle',process.platform==='win32'?'--use-angle=d3d11':'--use-angle=gl','--enable-gpu','--disable-software-rasterizer']});
try {
 const page=await browser.newPage();
 const value=await page.evaluate(()=>{
  const canvas=document.createElement('canvas');
  const gl=canvas.getContext('webgl2')||canvas.getContext('webgl');
  if(!gl) throw Error('WebGL unavailable');
  const dbg=gl.getExtension('WEBGL_debug_renderer_info');
  if(!dbg) throw Error('Hardware renderer unavailable');
  gl.clearColor(1,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT);const pixel=new Uint8Array(4);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);if(pixel[0]<250)throw Error('GPU draw/readback failed'); return {pixel:Array.from(pixel),vendor:gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL),renderer:gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL)};
 });
 console.log(JSON.stringify(value));
 if(!/nvidia/i.test(value.vendor+' '+value.renderer)||/swiftshader|llvmpipe|software/i.test(value.renderer))process.exitCode=1;
} finally {await browser.close()}
