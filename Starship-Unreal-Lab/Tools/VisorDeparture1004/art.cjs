// Export the approved visor's decoration independently of the camera and all hit targets.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const evidence = path.resolve(__dirname, '../../Automation/Evidence');
const source = fs.readFileSync(path.join(evidence,'SessionHUDDesign1003/previews.cjs'),'utf8');
const output=path.join(evidence,'VisorDeparture1004/layers');
fs.mkdirSync(output,{recursive:true});
const helpers=source.slice(0,source.indexOf('function a()'));
const body=source.slice(source.indexOf('function b()'),source.indexOf('function c()'));
const piece=(start,end)=>body.slice(body.indexOf(start),body.indexOf(end));
const layers=[
 ['scrim',[0,0,1920,1080],piece('rect(0,0,W,272','// One open')+
 "rect(0,440,W,640,gradient(0,440,0,1080,[[0,'rgba(4,13,16,0)'],[.52,'rgba(4,13,16,.20)'],[1,'rgba(4,13,16,.40)']]));"],
 ['crown',[0,0,1920,240],piece("line('M0 161","text('0.1.0")],
 ['left',[0,275,255,425],piece("line('M55 294","// Lower").replace(/text\(caption,[^;]+;/g,'')],
 ['right',[1665,275,255,425],piece("line('M55 294","// Lower").replace(/text\(caption,[^;]+;/g,'')],
 ['chin',[0,910,1920,170],piece("line('M0 917","text('驾驶座")+"icon('arrow',1066,999,.85,ice);"]
];
for(const [name,[x,y,w,h],draw] of layers){
 const program=helpers+`\n{const ice='#bbebe0',muted='#a6c8c3'; const c=createCanvas(${w},${h});g=c.getContext('2d');g.translate(${-x},${-y});${draw};fs.writeFileSync(path.join(out,'${name}.png'),c.toBuffer('image/png'));}`;
 vm.runInNewContext(program,{require,__dirname,process,out:output});
}
