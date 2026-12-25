"""Video 22 — Chernobyl (ES, 16:9, ~8 min). Format: the chain of decisions of one night, with the reactor's power drawn
as it happens. Map + 20 collage pictures full screen + 6 selected 3D shots. Writes story.json."""
import json,pathlib,re,math
from PIL import Image
here=pathlib.Path(__file__).parent;root=here.parent.parent
J=json.loads((here/'words.json').read_text());words=J['words'];D=round(J['duration'],2)
T=[];i=0
for k,w in enumerate(words):
    if k==i:T.append(w['start'])
    if re.search(r'[.?!…]$',w['w']):i=k+1
assert len(T)==136,len(T)
def ws(x,n,d=0.):
    c=[w['start'] for w in words if w['start']>=T[n]-.01 and w['w'].strip('.,¿?:').lower()==x.lower()];return c[0]+d
S=lambda n,o=-.1:max(0,T[n]+o)
GOLD,RED,CR,TEA,GRN='#FFD21E','#FF5A45','#FFF6E2','#8FE3E8','#9CE37D'
NPP=[30.10,51.39];KYIV=[30.52,50.45];FOR=[18.17,60.40]
def big(s,t=.25,y=.13,size=96,color=CR,x=.5):return dict(text=s,t=round(max(.05,t),2),x=x,y=y,size=size,rotate=0,color=color)
pin=lambda at,l,t=.3,side='right',icon='city',size=.95:dict(at=at,label=l,t=round(t,2),icon=icon,size=size,labelSide=side)
line=lambda p,c=GOLD,t0=.2,t1=2.5,kind='line':dict({'from':p[0],'to':p[-1]},path=p,color=c,kind=kind,t0=t0,t1=t1,size=.7)
K=1920/360;Y=lambda la:-math.degrees(math.asinh(math.tan(math.radians(la))))*K
def cloud(lon,lat,r,t=.1,color='#B7E04A',op=.34):
    R=r*K;return dict(d=f'M{lon*K-R:.3f} {Y(lat):.3f}a{R:.3f} {R:.3f} 0 1 0 {2*R:.3f} 0a{R:.3f} {R:.3f} 0 1 0 {-2*R:.3f} 0Z',t=round(t,2),fill=color,fillOpacity=op,pulse=True,noStroke=True)
B=[]
def beat(t,center,zoom,move=1.2,drift=.05,**k):
    t=round(max(0,t),2)
    if B:B[-1]['end']=t
    B.append(dict(start=t,end=D,camera=dict(center=center,zoom=zoom,move=move,drift=drift),**k))
# —— map beats (pictures and 3D shots cover the map at the other moments)
beat(0,NPP,14,drift=.1)
beat(S(4),NPP,16,move=.01,drift=.14,pins=[pin(NPP,'Chernóbil',.2,'right','exclaim',1.4)],bigText=[big('¿CÓMO SE LLEGA A ESTO?',.1,size=100)])
beat(S(5),NPP,22,drift=.1,bigText=[big('DECISIÓN A DECISIÓN',.3,size=116,color=GOLD)])
beat(S(6),[34,50],4.2,move=.01,drift=.10,bigText=[big('UCRANIA · 1986',.2,size=130)])
beat(S(7),[52,54],1.9,move=1.4,bigText=[big('UNIÓN SOVIÉTICA',.2,size=120,color=RED)])
beat(S(8),[30.3,50.9],17,move=1.6,pins=[pin(KYIV,'Kiev',.3,'right'),pin(NPP,'Central de Chernóbil',ws('central',8,-S(8)),'left','exclaim',1.3)])
beat(S(11),NPP,28,move=1.2,pins=[pin([30.056,51.406],'Prípiat · a 3 km',.2,'top','city',1.5),pin(NPP,'Central',.9,'right','exclaim')],bigText=[big('≈ 50.000 HABITANTES',ws('casi',12,-S(11)),y=.78,size=96,color=GOLD)])
beat(S(23),NPP,20,drift=.06,bigText=[big('UN SECRETO',.2,size=150,color=RED)])
beat(S(25),NPP,22,drift=.08,pins=[pin(NPP,'Reactor n.º 4',.2,'right','exclaim',1.4)],bigText=[big('UNA PRUEBA DE SEGURIDAD',.6,size=92,color=GOLD)])
beat(S(28),NPP,22,drift=.08,bigText=[big('SIN ELECTRICIDAD…',.2,size=104),big('¿BASTA LA INERCIA DE LA TURBINA?',1.6,y=.25,size=70,color=GOLD)])
beat(S(33),[30.3,50.9],17,move=1.0,routes=[line([KYIV,[30.55,50.9],NPP],RED,.4,2.2)],pins=[pin(KYIV,'Kiev',0,'right','phone',1.4),pin(NPP,'Chernóbil',0,'left')],bigText=[big('«ESPEREN»',ws('hay',33,-S(33)),size=150,color=RED)])
beat(S(36),[30.3,50.9],19,drift=.06,pins=[pin(NPP,'Turno de noche',.3,'right','question',1.5)],bigText=[big('OTRO EQUIPO',.4,size=130)])
beat(S(40),NPP,26,move=1.0,pins=[pin(NPP,'Reactor n.º 4',0,'right','exclaim',1.3)],bigText=[big('XENÓN: EL «VENENO»',ws('xenón',40,-S(40)),size=110,color=GRN)])
beat(S(45),NPP,30,drift=.07,bigText=[big('MUY POCAS BARRAS',.2,size=124,color=RED),big('protecciones desconectadas',T[46]-S(45),y=.245,size=62)])
beat(S(52),NPP,30,drift=.07,bigText=[big('MENOS AGUA',T[53]-S(52),x=.26,y=.2,size=90,color=TEA),big('MÁS BURBUJAS',ws('aparecen',54,-S(52)),x=.5,y=.5,size=90),big('MÁS POTENCIA',T[55]-S(52),x=.72,y=.2,size=90,color=RED)])
beat(S(64),NPP,32,drift=.1,overlays=[cloud(NPP[0],NPP[1],.25,.1,'#FF7A22',.5)],bigText=[big('¡SE DISPARA!',.1,size=170,color=RED)])
beat(S(74),NPP,28,drift=.08,bigText=[big('«NO PODÍA EXPLOTAR»',.1,size=108)])
beat(S(81),NPP,20,drift=.05,bigText=[big('134 enfermos por radiación',.3,size=88,color=GOLD),big('28 MUERTOS EN MESES',T[82]-S(81),y=.27,size=120,color=RED)])
beat(S(88),[30.056,51.406],30,move=.01,drift=.12,overlays=[cloud(30.07,51.40,.12,.1,'#B7E04A',.3),cloud(30.05,51.406,.2,.9,'#B7E04A',.22)],bigText=[big('NO SE VE. NO HUELE.',.3,size=110,color=GRN)])
beat(S(89),[30.3,50.9],17,move=1.2,routes=[line([[30.056,51.406],[29.85,51.2],[29.9,50.85],[30.1,50.6],KYIV],GOLD,.5,3.6,'march')],pins=[pin([30.056,51.406],'Prípiat',.1,'top'),pin(KYIV,'Kiev',.8,'right')],bigText=[big('27 DE ABRIL: EVACUACIÓN',.3,size=92,x=.42)])
beat(S(94),[24,55],4.4,move=1.0,pins=[pin(NPP,'Chernóbil',.1,'right','exclaim')],bigText=[big('EL MUNDO NO SABE NADA',.2,size=96)])
beat(S(95),[23,56],4.6,move=1.6,routes=[line([NPP,[27,54],[24,57],[20,59],FOR],GRN,.6,4.2)],overlays=[cloud(NPP[0],NPP[1],2.5)],pins=[pin(NPP,'Chernóbil',0,'right','exclaim'),pin(FOR,'Forsmark, Suecia',ws('suecia',95,-S(95)),'left','exclaim',1.4)],bigText=[big('+1.000 KM',ws('mil',95,-S(95)),y=.20,size=130,color=GOLD)])
beat(S(98),[30,54],3.4,move=1.2,pins=[pin([37.6,55.75],'Moscú admite el accidente',.3,'top','scroll',1.4),pin(NPP,'Chernóbil',0,'right','exclaim')])
beat(S(99),[15,54],3.0,move=1.3,drift=.03,overlays=[cloud(30,52,5,.2),cloud(22,58,6,1.0,op=.28),cloud(17,62,6,1.8,op=.26),cloud(20,52,5,2.5,op=.28),cloud(11,50.5,5,3.3,op=.24),cloud(12,44,4.5,4.0,op=.22)],pins=[pin([16,62],'Escandinavia',ws('escandinavia',100,-S(99)),'top','question'),pin([19.5,52],'Polonia',ws('polonia',100,-S(99)),'top','question'),pin([10,51],'Alemania',ws('alemania',100,-S(99)),'left','question'),pin([12.5,43],'Italia',ws('italia',100,-S(99)),'left','question')])
beat(S(102),NPP,24,move=1.0,overlays=[cloud(NPP[0],NPP[1],.3,.1,'#FF7A22',.45)],bigText=[big('≈ 10 DÍAS ARDIENDO',.3,size=116,color=RED),big('arena · plomo · boro',T[103]-S(102)+1.2,y=.245,size=70)])
beat(S(109),NPP,9,move=1.4,bigText=[big('¿CUÁNTAS VÍCTIMAS?',.2,size=130,color=GOLD),big('no hay una sola respuesta',T[110]-S(109),y=.26,size=64)])
beat(S(113),NPP,9,drift=.08,bigText=[big('hasta ≈ 4.000 muertes por cáncer',ws('hasta',113,-S(113)),size=72,color=GOLD),big('estimación OMS, población más expuesta',ws('hasta',113,-S(113))+.6,y=.215,size=46),big('otros estudios: muchas más',T[114]-S(113),y=.31,size=64,color=RED)])
beat(S(116),[30.3,50.9],17,move=.01,drift=.08,pins=[pin(NPP,'1987: juicio',.3,'right','scroll',1.6)],bigText=[big('¿DE QUIÉN FUE LA CULPA?',.4,size=100)])
beat(S(117),[30.3,50.9],19,drift=.06,bigText=[big('¿OPERADORES?',.3,x=.28,y=.2,size=96),big('DISEÑO DEFECTUOSO',ws('diseño',118,-S(117)),x=.7,y=.2,size=80,color=RED),big('Y UNA CULTURA DEL SILENCIO',ws('cultura',118,-S(117)),y=.34,size=80,color=GOLD)])
beat(S(119),NPP,22,drift=.05,pins=[pin(NPP,'Último reactor apagado: 2000',ws('año',120,-S(119)),'right','check',1.4)])
beat(S(127),[29.9,51.3],19,move=.01,drift=.08,overlays=[cloud(NPP[0],NPP[1],.45,.3,'#FF7A22',.3)],bigText=[big('ZONA DE EXCLUSIÓN',.3,size=110,color=GOLD)])
CH=[('DISEÑO CON DEFECTO','diseño'),('UN SECRETO','secreto'),('PRUEBA APLAZADA','prueba'),('EQUIPO SIN PREPARAR','equipo'),('REGLAS ROTAS','reglas'),('SILENCIO','silencio')]
beat(S(131),NPP,12,move=1.0,drift=.04,bigText=[big('NO FUE UN SOLO ERROR',.2,y=.1,size=88,color=RED)]+[big(a,ws(b,132,-S(131)),x=.3 if i<3 else .72,y=.3+.17*(i%3),size=62,color=GOLD if i==5 else CR) for i,(a,b) in enumerate(CH)])
beat(S(16),NPP,30,drift=.1,pins=[pin(NPP,'Reactor RBMK',.2,'right','exclaim',1.5)],bigText=[big('RBMK',.2,size=170,color=GOLD)])
beat(S(19),NPP,30,drift=.08,bigText=[big('ENORME Y POTENTE',.2,size=110)])
beat(S(24),NPP,24,drift=.08,bigText=[big('INFORMACIÓN SECRETA',.1,size=110,color=RED)])
beat(S(58),NPP,32,drift=.08)
beat(S(65),NPP,32,drift=.1,overlays=[cloud(NPP[0],NPP[1],.2,0,'#FF7A22',.55)],bigText=[big('COMBUSTIBLE ROTO',.1,x=.3,y=.2,size=84,color=GOLD),big('AGUA → VAPOR',T[66]-S(65),x=.7,y=.34,size=84,color=TEA)])
beat(D-2.5,[30.056,51.406],30,move=.01,drift=.1,pins=[pin([30.056,51.406],'Prípiat',.1,'right','city',1.6)])
B.sort(key=lambda b:b['start'])
for i,b in enumerate(B):b['end']=B[i+1]['start'] if i+1<len(B) else D
# —— the sequence: every picture of the collage appears once only; diagrams, 3D shots and the map fill the rest
def sc(n,t0,t1,motion,dir,card):
    f=root/f'public/img/ch_{n:02d}.png';w,h=Image.open(f).size
    return dict(src=f'img/ch_{n:02d}.png',t0=round(t0,2),t1=round(t1,2),ratio=round(w/h,3),fade=.25,motion=motion,dir=dir,**({'card':card} if card else {}))
card=lambda s,t,u,c=GOLD:dict(side=s,title=t,sub=u,color=c)
d3T={'pripyat':([30.056,51.406],'the living city before the night','Prípiat','Una ciudad joven'),'core':(NPP,'the inside of an RBMK cannot be shown on a map','Reactor RBMK','Representación simplificada'),
 'turbine':(NPP,'the spinning turbine is the whole point of the test','La turbina','Representación ilustrativa'),'rods':(NPP,'graphite tips entering the core','AZ-5','Las puntas eran de grafito'),
 'blast':(NPP,'the lid lifting: scale of the explosion','La explosión','Recreación'),'buses':([30.056,51.406],'the column of buses leaving the city','27 de abril','Recreación'),
 'sarcophagus':(NPP,'the cover being assembled over the ruin','El sarcófago','1986 · Recreación'),'arch':(NPP,'the arch sliding: scale and movement','El arco de acero','Deslizado sobre raíles · 2016'),
 'forest':([30.056,51.406],'nature back in the empty city','Zona de exclusión','Recreación'),'wheel':([30.056,51.406],'the wheel that never opened',None,None)}
# (first sentence, what to show, arg). Each entry lasts until the next one. P picture · G diagram · D 3D · M map
SEQ=[(0,'G','button'),(1,'P',(7,)),(2,'P',(10,)),(3,'G','distance'),(4,'G','domino'),(6,'M',0),(9,'P',(1,'kenburns',1,card('left','Central de Chernóbil','4 reactores en marcha · 2 en construcción'))),
 (11,'M',0),(12,'G','population'),(13,'D','pripyat'),(16,'D','core'),(18,'P',(4,'kenburns',1,card('right','RBMK','Barras de control: los «frenos»'))),(20,'G','bubbles'),(23,'P',(5,'pan')),(25,'P',(2,'pan',-1)),(27,'D','turbine'),(29,'G','generators'),
 (31,'P',(3,'pan',1,card('right','25 de abril','La potencia empieza a bajar'))),(33,'M',0),(35,'G','shift'),(38,'P',(6,)),(40,'G','xenon'),(43,'P',(9,'kenburns',1,card('right','Barras fuera','Los operadores quitan los frenos'))),(45,'G','rodcount'),(47,'G','panel'),(49,'M',0),(50,'P',(8,)),(52,'G','pumps'),(56,'G','az5'),(60,'D','rods'),(63,'G','spike'),
 (67,'D','blast'),(71,'G','candles'),(73,'G','stamp'),(75,'P',(12,'pan',1,card('left','Los primeros bomberos','Sin trajes contra la radiación'))),(78,'G','dosimeter'),(81,'G','ars'),(83,'P',(16,'pan',-1,card('left','Sábado en Prípiat','Nadie explica nada'))),(87,'G','invisible'),(89,'G','calendar'),(90,'P',(15,'pan')),(92,'D','buses'),
 (94,'M',0),(101,'G','milk'),(102,'G','days'),(104,'P',(13,'pan',1,card('right','Liquidadores','Cientos de miles de personas'))),(106,'D','sarcophagus'),(107,'P',(17,)),(109,'G','victims'),(111,'P',(21,'pan',-1)),(113,'G','estimates'),(115,'P',(20,)),(116,'G','verdict'),(119,'G','reactors'),
 (121,'P',(11,)),(122,'D','arch'),(124,'P',(18,'pan')),(125,'G','damage'),(127,'D','forest'),(130,'P',(19,'kenburns',-1)),(131,'G','chain'),(133,'D','wheel')]
SC=[];S3=[];GR=[];early=None
for i,(n,kind,arg) in enumerate(SEQ):
    a=0 if n==0 else T[n]-.12;b=T[SEQ[i+1][0]]-.12 if i+1<len(SEQ) else D-2.4
    if early is not None and kind!='M':a=early   # no empty map between a 3D shot and what follows
    early=None
    if kind=='P':
        num,*o=arg;o=list(o)+['kenburns',1,None][len(o):];SC.append(sc(num,a,b+.2,*o))
    elif kind=='G':GR.append(dict(t0=round(a,2),t1=round(b+.15,2),kind=arg,night=bool(T[31]-.3<=a<T[71]-.5)))
    elif kind=='D':
        at,why,ti,su=d3T[arg];b3=min(b,a+(6.2 if arg=='pripyat' else 7.9))
        if arg=='wheel':a=b-7.8;b3=b
        elif arg!='pripyat' and 0<b-b3<6:early=b3
        S3.append(dict(id='c22_'+arg,scene='chernobyl',shot=arg,t0=round(a,2),t1=round(b3,2),at=at,why=why,**({'tag':dict(title=ti,sub=su)} if ti else {})))
# the power panel sits top right: during that night the title card goes to the left (card side = side of the picture)
for c in SC:
    if c.get('card') and T[31]-1<c['t0']<T[71]:c['card']=dict(c['card'],side='right')
# night of 25–26 April: thermal power, approximate values from the accident chronology
P=[(S(31),'25/04 01:00',3200),(T[32]+.3,'25/04 13:00',1600),(T[35],'25/04 23:10',1600),(S(39),'26/04 00:28',30),(T[44],'26/04 01:00',200),(S(50),'01:23:04',200),(T[63],'01:23:40',200)]
power=[dict(t=round(a,2),time=b,mw=c) for a,b,c in P];power[-1].update(over=True,end=round(T[71],2),clockAt=round(T[56],2))
TH=dict(cap='pop',capColor='#FFFFFF',capAccent=GOLD,capStroke='#0E1014',struct=dict(intro='none',progress='potencia',frame='vignette',outro='bars'))
json.dump(dict(title='Chernóbil: pulsaron el botón y fue peor',fps=30,durationSec=D,satellite='paint',basemap='basemap/none.geojson',cast={},beats=B,words=words,sfx=[],scenes=SC,scenes3d=S3,graphics=GR,power=power,theme=TH),open(here/'story.json','w'),ensure_ascii=False,indent=1)
print(len(B),'beats',D);print('3D',[(s['shot'],s['t0'],round(s['t1']-s['t0'],1)) for s in S3]);print('graphics',len(GR),'pics',len(SC),'unique',len({c['src'] for c in SC}),'long',[(s['src'][7:9],round(s['t1']-s['t0'],1)) for s in SC if s['t1']-s['t0']>8 or s['t1']-s['t0']<1.5])
print('longest beats',sorted([(round(b['end']-b['start'],1),b['start']) for b in B])[-6:])
