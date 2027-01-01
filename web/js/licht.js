// Licht, Staub, Spaziergänger und Tor der Halle. Entwurf: Mica (ChatGPT), hier nur als Modul verpackt.
// szene(ctx, bildZu, bildOffen, sekunden, toröffnung 0..1, nähe 0..1, bewegung)
const {PI,sin,cos,min,max,pow}=Math, tau=2*PI
function s(a,b,x){x=max(0,min(1,(x-a)/(b-a)));return x*x*(3-2*x)}
export function szene(c,closed,opened,t,u,hover=0,motion=true){
const W=c.canvas.width,H=c.canvas.height,p=W/H<=.8,w=p?887:1672,h=p?1774:941
const [l,r,y,b]=p?[342,546,1027,1286]:[707,970,450,766],x=(l+r)/2,d=(r-l)/2,cy=p?1152:603
const gate=s(.17,.85,u), power=s(0,.18,u)*(1-s(.22,.6,u)),focus=s(.05,1,u),reveal=s(.35,.91,u)
const z=max(W/w,H/h)*(1+focus*(motion?.085:0))
c.save(); c.translate(W/2,H/2);c.scale(z,z);c.translate(-w/2,-h/2-focus*(motion?h*.04:0))
function glow(X,Y,a,b,rgb,alpha){
 if(alpha<=0)return
 c.save();c.translate(X,Y);c.scale(a,b);let g=c.createRadialGradient(0,0,0,0,0,1)
 g.addColorStop(0,'rgba('+rgb+','+min(1,alpha)+')');g.addColorStop(.42,'rgba('+rgb+','+min(1,alpha*.42)+')');g.addColorStop(1,'rgba('+rgb+',0)')
 c.fillStyle=g;c.fillRect(-1,-1,2,2);c.restore()
}
const warm='255,194,117',cold='212,233,255'
c.drawImage(closed,0,0,w,h)
if(gate>0){
 c.save();c.beginPath();c.rect(l,y,r-l,b-y);c.clip();c.drawImage(opened,0,0,w,h)
 for(let sign of [-1,1]){
  c.save();c.beginPath();c.rect(sign<0?l:x+d*gate,y,d*(1-gate),b-y);c.clip()
  c.drawImage(closed,sign*d*gate,0,w,h);c.restore()
 }
 c.restore()
}
// Two very distant readers cross different levels at walking pace.
function walker(Y,start,end,size,period,offset){
 const q=(t/period+offset)%1,X=start+q*(end-start),stride=sin(t*6.4+offset*9)
 c.save();c.translate(X,Y);c.scale(size*Math.sign(end-start),size)
 c.globalAlpha=.78*s(0,.07,q)*(1-s(.92,1,q)); c.strokeStyle=c.fillStyle='#182127';c.lineCap='round'
 function line(x1,y1,x2,y2,weight){c.lineWidth=weight;c.beginPath();c.moveTo(x1,y1);c.lineTo(x2,y2);c.stroke()}
 const bob=-.15*Math.abs(stride)
 for(let side of [-1,1]){line(0,-4,side*1.6*stride,-.25,1.05);line(0,-7+bob,-side*1.35*stride,-4+bob,.73)}
 line(0,-4,0,-7.2+bob,2.1);c.beginPath();c.arc(.15,-9+bob,1.04,0,tau);c.fill();c.restore()
}
if(p){walker(800,280,506,1.78,15,.31);walker(690,456,296,1.61,12,.14)}
else{walker(193,648,1010,2.52,16,.22);walker(296,885,645,1.85,15,.22)}
// Daylight and soft cloud shadows
let shaft=p?920:340
glow(w*(.22+.26*sin(t*.36)),h*.29,w*.46,h*.79,'6,17,29',.24)
glow(w*(.78+.22*cos(t*.29)),h*.39,w*.34,h*.69,'5,14,24',.21)
c.save();c.globalCompositeOperation='screen'
for(let i=0;i<5;i++){
 c.save();c.translate(w/2+(i-2)*54,p?206:0);c.rotate((i-2)*.076+.095*sin(t*.31+i*.25))
 glow(0,shaft*.36,34+i*9,shaft*.85,cold,.08+.039*sin(i+t*.53));c.restore()
}
for(let side of [-1,1]){
 glow(x+side*w*.36,b-76,w*.19,96,warm,.075+.04*sin(.8*t+side))
 glow(x+side*w*.33,b+22,w*.135,32,warm,.09+.045*sin(t*.86+side))
}
// Dust, integrated in perspective at differing depths
for(let i=1;i<=180;i++){
 let k=i*7.713,D=1.1+(i*137%181)/52
 let X=x+(sin(k*12.67)*w*.77+27*sin(t*.38+k)+65*sin(.11*t+k))/D
 let Y=((h*1.3*(i*.618034%1)-t*(7+3*cos(k))/D+h*13000)%(h*1.3))-h*.13
 let light=max(0,1-Math.abs(X-x)/(w*.365)),a=(.12+.67*light)*(.58+.42*sin(t*.83+k))*(1-s(b-80,b+80,Y))
 if(a<.03)continue
 c.fillStyle='rgba('+(Y<shaft?cold:'255,223,174')+','+a+')'
 c.beginPath();c.arc(X,Y,2.28/D,0,tau);c.fill()
}
let seam=(.32+.11*sin(t*1.53)+.4*hover+power*.65)*(1-gate)
glow(x,cy,19,d*1.65,warm,seam)
glow(x,b,37,8,warm,seam)
if(!gate&&motion){
 let py=y+((t*.21)%1)*(b-y);glow(x,py,6,37,'255,244,198',.62*sin(t*.21*PI)**2)
}
function arc(X,Y,r,a,len,col,opacity,thick){
 c.strokeStyle='rgba('+col+','+opacity+')';c.lineWidth=thick;c.beginPath();c.arc(X,Y,r,a,a+len);c.stroke()
}
if(gate<.01){
 for(let j=0;j<3;j++){
  const a=(j===1?-1:1)*(t*(.22+.04*j)+j*2+power*1.45),R=d*[.48,.67,.91][j]
  for(let n=0;n<3;n++)arc(x,cy,R,a+n*tau/3,.25+.85*power,warm,.28+.36*hover+.32*power,1.45)
 }
 glow(x,cy,d,d,warm,power*.46)
}
glow(x,y-6,d*1.45,25,warm,.18+.34*power)
if(gate){
 for(let sign of [-1,1])glow(x+sign*d*gate,cy,28,d*1.58,warm,.54*(1-gate))
 glow(x,cy,195,221,warm,.44*sin(gate*PI))
 glow(x,b,d*2,36,warm,.62*gate)
 glow(x,b+95,d*(1.34+.18*reveal),223,warm,.38*gate)
 glow(x,b+43,19,221,'255,232,183',.48*gate)
 let ry=p?1107:547,R=p?53:69
 glow(x,ry,R*1.5,R*1.5,warm,reveal*(.3+.1*sin(t*2)))
 for(let j=0;j<3;j++){
  let a=j*tau/3+t*.52
  glow(x+cos(a)*R,ry+sin(a)*R,10,10,'255,249,225',reveal*.85)
  glow(x+(j-1)*d*.39,p?1250:724,35,16,warm,.61*s(.53+.09*j,.78+.09*j,u))
 }
}
c.restore();c.restore()
}
