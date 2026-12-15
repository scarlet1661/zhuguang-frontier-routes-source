// Offscreen local material proof, never an Unreal screenshot or a personal profile.
const {chromium}=require(process.env.ZG_PLAYWRIGHT||'playwright');
const path=require('path'),fs=require('fs'),assert=require('assert');
const base=path.resolve(__dirname,'../../Automation/Evidence/K01FirstHaul/lookout/wavebench');
const src=fs.readFileSync(path.join(base,'field.hlsl'),'utf8');
const variant=process.argv[2]||'p';
assert(/^[a-zA-Z]{1,6}$/.test(variant));
const profile=JSON.parse(fs.readFileSync(path.join(base,'profile.json'),'utf8'));
const source=src.replace(/\bfloat([234])\b/g,'vec$1').replace(/\buint([234])\b/g,'uvec$1')
.replaceAll('[branch]','').replaceAll('[loop]','').replaceAll('ddx','dFdx').replaceAll('ddy','dFdy')
.replace(/Texture2DSampleLevel\((\w+),\w+Sampler,/g,'textureLod($1,')
.replace(/\bface=(\d);/g,'face=$1u;').replace('0?1:0','0.?1u:0u')
.replace('(uvec4)round(textureLod(Atlas,(vec2(cell)+.5)/1024.,0)*255.);','uvec4(round(textureLod(Atlas,(vec2(cell)+.5)/1024.,0.)*255.));').replaceAll(',0)',',0.)')
.replace(/atan2\(/g,'atan(').replaceAll('saturate(','sat(').replaceAll('lerp(','mix(')
.replace('uint i=0;','uint i=0u;')
.replace('id%512','id%512u').replace('id/512','id/512u')
.replace('2*(id%512u)+.5','2.*float(id%512u)+.5').replace('(id/512u)+512.5','float(id/512u)+512.5')
.replace(/tile\*256/g,'tile*256u').replaceAll('index.y*256','index.y*256u').replaceAll('index.z*65536','index.z*65536u')
.replaceAll('float3','vec3').replaceAll('vector=','fluxDir=').replace('dot(vector,vector)','dot(fluxDir,fluxDir)');
const frag='#version 300 es\n'+[
 'precision highp float;precision highp int;precision highp sampler2D;',
 'uniform vec3 Tide,SystemX,SystemY,SystemZ; uniform sampler2D Veil,Atlas,WakeLut; uniform float yawn; out vec4 result;',
 'float sat(float a){return clamp(a,0.,1.);}',
 'vec3 star(vec3 Position){vec3 Eye=vec3(0.);float Gain=.57;',source,'}',
 'void main(){vec2 pp=(gl_FragCoord.xy-vec2(512.,205.))/461.006;',
 ' vec3 rgb=star(vec3(cos(yawn)-sin(yawn)*pp.x,sin(yawn)+cos(yawn)*pp.x,pp.y));',
 ' vec3 x=max(rgb*1.5,vec3(0.));vec3 show=(x*(2.51*x+.03))/(x*(2.43*x+.59)+.14);',
 ' result=vec4(pow(clamp(show,0.,1.),vec3(.4545)),1.);}'
].join('\n');
async function main(){
 const assets=['Veil','Angular','Arc'].map(n=>'data:image/png;base64,'+fs.readFileSync(path.join(base,'T_W01_'+n+'.png')).toString('base64'));
 let browser;
 try {
  const opt={headless:true,args:['--no-first-run','--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-extensions','--no-proxy-server','--disable-component-update','--use-angle=swiftshader','--enable-unsafe-swiftshader']};
  if(process.platform==='win32')opt.executablePath=path.join(process.env['ProgramFiles(x86)'],'Microsoft/Edge/Application/msedge.exe');
  browser=await chromium.launch(opt);
  const page=await browser.newPage({offline:true});
  const frames=await page.evaluate(async({assets,profile,frag})=>{
   const c=document.createElement('canvas');c.width=1024;c.height=410;
   const gl=c.getContext('webgl2',{alpha:false,preserveDrawingBuffer:true,antialias:false});
   const shader=(kind,src)=>{const o=gl.createShader(kind);gl.shaderSource(o,src);gl.compileShader(o);
    if(!gl.getShaderParameter(o,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(o));return o;};
   const p=gl.createProgram();
   gl.attachShader(p,shader(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}'));
   gl.attachShader(p,shader(gl.FRAGMENT_SHADER,frag));gl.linkProgram(p);
   if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
   gl.useProgram(p);const loc=n=>gl.getUniformLocation(p,n);
   for(let i=0;i<3;i++){
    const img=new Image();img.src=assets[i];await img.decode();
    const src=await createImageBitmap(img,{premultiplyAlpha:'none',colorSpaceConversion:'none'});
    const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    gl.uniform1i(loc(['Veil','Atlas','WakeLut'][i]),i);
    gl.uniform3fv(loc(['SystemX','SystemY','SystemZ'][i]),profile.axes[i]);
   }
   return [...profile.shots,profile.shots[4],profile.shots[4]].map((f,i)=>{
    gl.uniform3fv(loc('Tide'),f.u);gl.uniform1f(loc('yawn'),i===9?-1.24:i===10?1.24:0);
    gl.drawArrays(gl.TRIANGLES,0,3);if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL');
    return c.toDataURL('image/png').split(',')[1];
   });
  },{assets,profile,frag});
  assert.equal(frames.length,11);
  frames.forEach((b,i)=>fs.writeFileSync(path.join(base,variant+i+'.png'),Buffer.from(b,'base64')));
  console.log('same HLSL translated to GLSL, 9 forward, 2 transverse samples');
 } finally {if(browser)await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
