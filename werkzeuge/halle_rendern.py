import bpy, math, random, sys
from mathutils import Vector
a=dict(x.split('=') for x in sys.argv[1:])
W=int(a.get('w',960));H=int(a.get('h',540));S=int(a.get('s',48));OPEN=a.get('open','0')=='1';out=a['out'];PORT=a.get('port','0')=='1'
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def mat(name,base,rough,metal=0,bump=0,scale=4,bricks=None,emit=None,es=0,var=.5,verd=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    b=n['Principled BSDF'];b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:
        b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
        b.inputs['Base Color'].default_value=(*base,1);return m
    tc=n.new('ShaderNodeTexCoord');no=n.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=scale;no.inputs['Detail'].default_value=9
    l.new(tc.outputs['Object'],no.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB');l.new(no.outputs[0],r.inputs[0])
    lo=[c*(1-var) for c in base];hi=verd or [min(1,c*(1+var)) for c in base]
    r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.7
    r.color_ramp.elements[0].color=(*lo,1);r.color_ramp.elements[1].color=(*hi,1)
    l.new(r.outputs[0],b.inputs['Base Color'])
    mr=n.new('ShaderNodeMapRange');l.new(no.outputs[0],mr.inputs[0]);mr.inputs[3].default_value=max(.03,rough-.07);mr.inputs[4].default_value=min(1,rough+.1)
    l.new(mr.outputs[0],b.inputs['Roughness'])
    if bump:
        bm=n.new('ShaderNodeBump');bm.inputs['Strength'].default_value=bump;bm.inputs['Distance'].default_value=.06
        l.new(no.outputs[0],bm.inputs['Height']);last=bm
        if bricks:
            br=n.new('ShaderNodeTexBrick');mp=n.new('ShaderNodeMapping')
            mp.inputs['Rotation'].default_value=bricks[2]
            l.new(tc.outputs['Object'],mp.inputs['Vector']);l.new(mp.outputs[0],br.inputs['Vector'])
            br.inputs['Scale'].default_value=1;br.inputs['Brick Width'].default_value=bricks[0];br.inputs['Row Height'].default_value=bricks[1]
            br.inputs['Mortar Size'].default_value=.025;br.inputs['Mortar Smooth'].default_value=.4
            b2=n.new('ShaderNodeBump');b2.invert=True;b2.inputs['Strength'].default_value=.9;b2.inputs['Distance'].default_value=.08
            l.new(br.outputs['Fac'],b2.inputs['Height']);l.new(bm.outputs[0],b2.inputs['Normal']);last=b2
        l.new(last.outputs[0],b.inputs['Normal'])
    return m
P=math.pi/2
NEON=(.0,.78,.80);PINK=(1,.05,.34)
stein=mat('stein',(.027,.026,.028),.42,0,.16,7,var=.2)
stein2=mat('stein2',(.030,.029,.034),.30,0,.08,9,var=.14)
glatt=mat('glatt',(.011,.011,.014),.16,.3,.03,5,var=.1)
floor=mat('floor',(.008,.008,.011),.085,0,.018,1.6,var=.1)
bronze=mat('bronze',(.62,.38,.15),.3,1,.06,6,var=.22)
neon=mat('neon',(0,0,0),1,emit=NEON,es=float(a.get('n',3.2)))
neonz=mat('neonz',(0,0,0),1,emit=NEON,es=1.5)
warm=mat('warm',(0,0,0),1,emit=(1,.50,.16),es=4.2)
fackel=mat('fackel',(0,0,0),1,emit=(1,.52,.18),es=6)
pink=mat('pink',(0,0,0),1,emit=PINK,es=float(a.get('p',3.4)))
bmats=[mat('b%d'%i,c,.5,0,.05,8,var=.2) for i,c in enumerate([(.13,.05,.024),(.06,.05,.04),(.03,.055,.055),(.17,.105,.05),(.08,.03,.03)])]+[neonz]
def add(o,m):
    sc.collection.objects.link(o);o.data.materials.append(m);return o
class Boxes:
    def __init__(s):s.v=[];s.f=[]
    def box(s,x0,x1,y0,y1,z0,z1):
        k=len(s.v);s.v+=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
        s.f+=[tuple(k+i for i in q) for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    def bar(s,p,q,w,y0,y1):
        d=Vector((q[0]-p[0],q[1]-p[1]));L=d.length
        if L<1e-6:return
        d/=L;n=Vector((-d.y,d.x))*w/2;p=Vector(p)-d*w*.3;q=Vector(q)+d*w*.3
        c=[p+n,p-n,q-n,q+n];k=len(s.v)
        s.v+=[(t.x,y0,t.y) for t in c]+[(t.x,y1,t.y) for t in c]
        s.f+=[tuple(k+i for i in r) for r in((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))]
    def obj(s,n,m,bev=0):
        me=bpy.data.meshes.new(n);me.from_pydata(s.v,[],s.f);me.update();o=add(bpy.data.objects.new(n,me),m)
        bpy.context.view_layer.objects.active=o
        if bev:
            b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=2
        return o
def tor(w,h):
    k=.46*w;t=h+.82*w
    return [(w*1.10,0),(w,h),(k,t),(-k,t),(-w,h),(-w*1.10,0)]
def flat(name,loops,y,dep,m,bev=.03):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='2D';cu.fill_mode='BOTH';cu.extrude=dep/2;cu.bevel_depth=bev;cu.bevel_resolution=2
    for L in loops:
        s=cu.splines.new('POLY');s.points.add(len(L)-1)
        for p,(x,z) in zip(s.points,L):p.co=(x,z,0,1)
        s.use_cyclic_u=True
    o=add(bpy.data.objects.new(name,cu),m);o.rotation_euler=(P,0,0);o.location=(0,y,0);return o

w0,h0=3.1,6.9;n=6;st=.60;dh=.36
W_=lambda i:w0+i*st
H_=lambda i:h0+i*dh
for i in range(n):
    y=2.1-i*.46
    flat('o%d'%i,[tor(W_(i+1),H_(i+1)),tor(W_(i),H_(i))],y,1.0,stein2 if i%2 else glatt,.022)
    f=y-.535
    if i in(1,4):flat('n%d'%i,[tor(W_(i)+.36,H_(i)+.22),tor(W_(i)+.27,H_(i)+.165)],f,.05,neon,.004)
    if i in(0,3):flat('b%d'%i,[tor(W_(i)+.34,H_(i)+.20),tor(W_(i)+.285,H_(i)+.17)],f,.04,bronze,.006)
aussen=tor(W_(n),H_(n))
def in_tor(x,z,r=.0):
    w=W_(n)+r;h=H_(n)+r*.6;k=.46*w;t=h+.82*w
    if z>t:return False
    if z<=h:return abs(x)<w*1.10-(w*.10)*z/h
    return abs(x)<w-(w-k)*(z-h)/(t-h)
# Rückwand aus großen, unterschiedlich tiefen Platten, dahinter glimmt es
flat('wall',[[(-26,0),(26,0),(26,36),(-26,36)],aussen],.9,.5,stein,.01)
B=Boxes();N=Boxes()
z=0;zeile=0
hs=[1.5,2.3,1.1,2.9,1.7,2.3,1.3,2.9,1.9,2.6,2.2,3]
for hh in hs:
    x=-14.0;zeile+=1
    while x<14:
        b=random.choice([1.6,2.4,3.2,4.0])
        ecken=[(x+b*u/6,z+hh*v/4) for u in range(7) for v in range(5)]
        if not any(in_tor(*e,.12) for e in ecken):
            d=random.choice([0,.12,.12,.3,.5]);B.box(x+.022,x+b-.022,.2-d,.7,z+.022,z+hh-.022)
        x+=b
    z+=hh
B.obj('platten',stein,.018)
# Feine Leiterbahnen auf der Wand, rechtwinklig mit 45-Grad-Knick
for s in(-1,1):
    for k,(x0,z0,hz,dx,hz2) in enumerate([(8.0,0,5.2,1.1,6.5),(8.35,0,4.6,1.1,4.2),(8.7,0,3.9,1.1,2.4)]):
        T=N
        p=[(s*x0,z0),(s*x0,z0+hz),(s*(x0+dx),z0+hz+dx),(s*(x0+dx),z0+hz+dx+hz2)]
        for q,r in zip(p,p[1:]):T.bar(q,r,.045,-.36,-.32)
        e=p[-1];T.box(e[0]-.11,e[0]+.11,-.38,-.32,e[1],e[1]+.22)
N.obj('bahnen',neonz)
# Sturz: waagrechte Bänder
B=Boxes()
for z,d in((15.6,.9),(16.5,.55),(18.9,1.2),(23,.8)):B.box(-26,26,-d,.3,z,z+.55)
B.obj('sturz',stein2,.03)
N=Boxes();N.box(-26,26,-.62,-.57,16.28,16.34);N.obj('sturzl',neon)
B=Boxes()
for i in range(-22,23):
    x=i*.62;B.bar((x-.24,17.3),(x,17.85),.05,-.62,-.5);B.bar((x,17.85),(x+.24,17.3),.05,-.62,-.5);B.bar((x-.24,18.3),(x,17.85),.05,-.62,-.5);B.bar((x,17.85),(x+.24,18.3),.05,-.62,-.5)
B.obj('fries',bronze,.008)
# Torflügel: Platten mit Leiterbahn-Relief
def chev(o,zc,r,w,y0,y1,s):
    o.bar((s*.14,zc+r),(s*r,zc+.14*r/ r),w,y0,y1);o.bar((s*r,zc),(s*.14,zc-r),w,y0,y1)
if not OPEN:
    D=Boxes();D.box(-4.2,-.05,2.42,2.8,0,11);D.box(.05,4.2,2.42,2.8,0,11);D.obj('leaf',glatt,.02)
    R=Boxes();Q=Boxes();G=Boxes()
    for s in(-1,1):
        def bb(o,x0,x1,*r):o.box(min(s*x0,s*x1),max(s*x0,s*x1),*r)
        for z0,z1 in((.35,1.9),(2.0,3.0),(6.3,7.1),(7.2,9.6)):
            bb(R,.28,1.35,2.30,2.43,z0,z1);bb(R,1.45,3.5,2.34,2.43,z0,z1)
        for r,w,o in((2.45,.06,Q),(2.05,.06,Q),(1.62,.05,Q),(1.15,.05,Q)):
            zc=4.65;o.bar((s*.16,zc+r*.62),(s*r,zc),w,2.30,2.42);o.bar((s*r,zc),(s*.16,zc-r*.62),w,2.30,2.42)
        for j in range(5):Q.bar((s*(.5+j*.34),.55),(s*(.5+j*.34),1.7),.035,2.26,2.31)
        zc=4.65;r=.72;G.bar((s*.12,zc+r*.62),(s*r,zc),.07,2.28,2.40);G.bar((s*r,zc),(s*.12,zc-r*.62),.07,2.28,2.40)
        bb(R,.06,.17,2.28,2.43,0,11)
    R.obj('rel',stein2,.02);Q.obj('linien',bronze,.008);G.obj('kern',pink)
    e=Boxes();e.box(-.045,.045,2.75,2.78,0,11);e.obj('seam',pink)
else:
    bk=mat('bk',(0,0,0),1,emit=(.95,.09,.30),es=.30)
    e=Boxes();e.box(-9,9,27,27.1,0,16);e.obj('back',bk)
    nt=bk.node_tree;t=nt.nodes.new('ShaderNodeTexCoord');x=nt.nodes.new('ShaderNodeSeparateXYZ');m=nt.nodes.new('ShaderNodeMapRange');nt.links.new(t.outputs['Object'],x.inputs[0]);nt.links.new(x.outputs['Z'],m.inputs[0])
    m.inputs[1].default_value=0;m.inputs[2].default_value=8.5;m.inputs[3].default_value=1.0;m.inputs[4].default_value=.05;nt.links.new(m.outputs[0],nt.nodes['Principled BSDF'].inputs['Emission Strength'])
    for i in range(1,7):
        y=3+i*3.4;flat('in%d'%i,[[(-9,0),(9,0),(9,16),(-9,16)],tor(3.25,7.0)],y,.7,glatt,.03)
        flat('inl%d'%i,[tor(3.43,7.12),tor(3.36,7.08)],y-.38,.03,neon if i%2 else bronze,.003)
    S3=Boxes();K=Boxes()
    for x,hh,y in((-1.85,3.3,7.4),(0,4.5,9.2),(1.85,3.3,7.4)):
        S3.box(x-.55,x+.55,y,y+.25,.2,hh);S3.box(x-.75,x+.75,y-.2,y+.45,0,.2)
        K.box(x-.55,x+.55,y-.02,y,hh-.03,hh);K.box(x-.55,x-.525,y-.02,y,.2,hh);K.box(x+.525,x+.55,y-.02,y,.2,hh)
    S3.obj('stelen',glatt,.01);K.obj('kanten',neon)
F=Boxes();F.box(-26,26,-60,34,-.5,0);F.obj('floor',floor)
F=Boxes()
for i in range(-8,9):F.box(i*3.2-.012,i*3.2+.012,-60,.2,0,.004)
for i in range(-18,1):F.box(-26,26,i*3.2-.012,i*3.2+.012,0,.004)
F.obj('fugen',stein)
# Regale
piers=Boxes();shel=Boxes();books=[Boxes() for _ in bmats];led=Boxes();slit=Boxes();brz=Boxes()
X=12.0;dp=2.4;bay=4.6;lv=4.3
for s in(-1,1):
    def bx(B,x0,x1,*r):
        p,q=s*x0,s*x1;B.box(min(p,q),max(p,q),*r)
    bx(piers,X+dp,X+dp+1,-46,0,0,36)
    for k in range(10):
        y=-1.3-k*bay
        bx(piers,X-.6,X+dp,y-.5,y+.5,0,36);bx(piers,X-.75,X-.6,y-.5,y-.12,0,36);bx(piers,X-.75,X-.6,y+.12,y+.5,0,36)
        bx(slit,X-.66,X-.62,y-.035,y+.035,.5,30)
        for v in range(6):
            z=v*lv+.9
            bx(shel,X-.15,X+dp,y-bay+.5,y-.5,z-.3,z);bx(shel,X+.05,X+dp,y-bay+.5,y-.5,z+1.9,z+2.0)
            bx(brz,X-.17,X-.14,y-bay+.5,y-.5,z-.05,z-.01)
            bx(led,X+.06,X+.09,y-bay+.55,y-.55,z+lv-.34,z+lv-.315)
            for zz,mh in((z,1.6),(z+2.0,1.5)):
                yy=y-bay+.62
                while yy<y-.75:
                    t=random.uniform(.09,.30);hh=mh*random.uniform(.6,1)
                    if random.random()<.09:yy+=random.uniform(.2,.6);continue
                    m=5 if random.random()<.045 else random.randrange(5)
                    bx(books[m],X+random.uniform(.25,.45),X+1.5,yy,min(yy+(t if m<5 else .05),y-.6),zz,zz+hh);yy+=(t if m<5 else .05)+.012
piers.obj('piers',stein2,.03);shel.obj('shel',glatt,.015);slit.obj('slit',neon);led.obj('led',warm);brz.obj('brz',bronze)
for B,m in zip(books,bmats):
    if B.v:B.obj('books',m,.008)
# Monolithe
M=Boxes();K=Boxes()
for s in(-1,1):
    for x,hh,y in((9.3,3.4,-2.6),(10.3,2.2,-3.6)):
        M.box(s*x-.34,s*x+.34,y-.34,y+.34,0,hh);K.box(s*x-.03,s*x+.03,y-.352,y-.34,.35,hh-.35)
M.obj('mono',glatt,.02);K.obj('monol',fackel)
def licht(typ,loc,e,col,size,rot=None):
    L=bpy.data.lights.new('l',typ);L.energy=e;L.color=col
    if typ=='AREA':L.size=size
    else:L.shadow_soft_size=size
    o=bpy.data.objects.new('l',L);sc.collection.objects.link(o);o.location=loc
    if rot:o.rotation_euler=rot
    return o
for s in(-1,1):
    licht('POINT',(s*9.5,-4.6,4.2),1250,(1,.50,.20),.5)
    licht('POINT',(s*9.3,-9,2.5),380,(1,.55,.25),.6)
    licht('POINT',(s*7.2,-7.5,12.5),900,(.12,.80,.86),1.6)
    licht('POINT',(s*9.2,-17,5),520,(1,.55,.25),.8)
    licht('POINT',(s*9.2,-12,12),330,(1,.55,.25),.8)
licht('AREA',(0,-10,28),3800,(.66,.78,.95),7,(math.radians(-22),0,0))
licht('AREA',(0,-13,8.5),560,(1,.68,.40),6,(math.radians(78),0,0))
if OPEN:
    o=licht('AREA',(0,9,9),420,(1,.25,.45),6,(-P*.9,0,0));o.visible_glossy=False;o.visible_camera=False
wld=bpy.data.worlds.new('w');sc.world=wld;wld.use_nodes=True;wld.node_tree.nodes['Background'].inputs[0].default_value=(.005,.006,.009,1)
# Kamera
cam=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',cam);sc.collection.objects.link(o);sc.camera=o
if PORT:
    o.location=(0,-27,3.0);o.rotation_euler=(P,0,0);cam.sensor_fit='HORIZONTAL';cam.lens=54;cam.shift_y=.36
else:
    o.location=(0,-25,3.0);o.rotation_euler=(P,0,0);cam.lens=25;cam.shift_y=.105
r=sc.render;r.engine='CYCLES';sc.cycles.samples=S;sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.max_bounces=5;sc.cycles.sample_clamp_indirect=4
r.resolution_x=W;r.resolution_y=H;r.filepath=out;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Punchy';sc.view_settings.exposure=float(a.get('ev',.3))
from bpy_extras.object_utils import world_to_camera_view as wc
for nme,p in(('fuss',(w0*1.1,1.6,0)),('schulter',(w0,1.6,h0)),('first',(w0*.46,1.6,h0+.82*w0))):
    q=wc(sc,o,Vector(p)) if bpy.context.view_layer.update() is None else 0;print('PT',nme,round(q.x,4),round(1-q.y,4))
bpy.ops.render.render(write_still=True)
