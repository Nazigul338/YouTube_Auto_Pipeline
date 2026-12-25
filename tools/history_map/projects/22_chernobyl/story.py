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
beat(S(95),[23,56],4.6,move=1.6,routes=[line([NPP,[27,54],[24,57],[20,59],FOR],GRN,.6,4.2)],overlays=[cloud(NPP[0],NPP[1],2.5)],pins=[pin(NPP,'Chernóbil',0,'right','exclaim'),pin(FOR,'Forsmark, Suecia',ws('suecia',95,-S(95)),'left','exclaim',1.4)],bigText=[big('+1.000 KM',ws('mil',95,-S(95)),y=.80,size=130,color=GOLD)])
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
# —— full-screen pictures (user's collage)
def sc(n,t0,t1,motion='kenburns',dir=1,card=None):
    f=root/f'public/img/ch_{n:02d}.png';w,h=Image.open(f).size
    return dict(src=f'img/ch_{n:02d}.png',t0=round(t0,2),t1=round(t1,2),ratio=round(w/h,3),fade=.3,motion=motion,dir=dir,**({'card':card} if card else {}))
card=lambda s,t,u,c=GOLD:dict(side=s,title=t,sub=u,color=c)
SC=[sc(7,0,2.6),sc(9,2.6,T[1]-.1,'pan'),sc(8,T[1]-.1,T[2]-.1,'kenburns',-1),sc(10,T[2]-.1,T[3]-.1),sc(16,T[3]-.1,T[4]-.1,'pan',-1),
 sc(1,S(9),T[11]-.1,card=card('left','Central de Chernóbil','4 reactores en marcha · 2 en construcción')),
 sc(4,S(20),ws('sube',22,-.0)+1.0,card=card('right','RBMK','A baja potencia: inestable',RED)),
 sc(5,S(23)+1.6,T[25]-.1,'pan'),
 sc(2,S(26),T[28]-.1,'pan',-1),
 sc(6,S(29),T[31]-.1),
 sc(3,S(31),T[33]-.1,'pan',card=card('left','25 de abril','La potencia empieza a bajar')),
 sc(7,S(34),T[35]+1.2,'pan',-1),
 sc(2,T[37]-.1,T[38]-.1),
 sc(6,S(39),T[40]-.1,'pan',-1),
 sc(9,S(43),T[45]-.1,card=card('left','Barras de control','Los «frenos» del reactor')),
 sc(3,S(47),T[49]-.1),
 sc(16,S(49),T[50]-.1),
 sc(8,S(50),T[52]-.1,card=card('right','01:23:04','Empieza la prueba')),
 sc(7,S(56),T[58]-.1,card=card('left','01:23:40','Parada de emergencia',RED)),
 sc(9,S(58),T[60]-.1,'kenburns',-1),
 sc(10,S(67),T[69]-.1),
 sc(11,S(69),T[71]-.1,'pan'),
 sc(3,S(73),T[74]-.1,'pan',-1),
 sc(12,S(75),T[79]-.1,'pan',card=card('left','Los primeros bomberos','Sin trajes contra la radiación')),
 sc(12,S(79),T[80]-.1,'kenburns',-1),
 sc(21,S(80),T[81]-.1),
 sc(16,S(83),T[86]-.1,card=card('left','Sábado en Prípiat','Nadie explica nada')),
 sc(20,S(86),T[88]-.1),
 sc(15,S(90),T[92]-.1,'pan'),
 sc(20,S(92),T[94]-.1,'pan',-1),
 sc(13,S(104),T[106]-.1,'pan',card=card('right','Liquidadores','Cientos de miles de personas')),
 sc(17,S(106),T[109]-.1,card=card('left','El sarcófago','Levantado en 7 meses')),
 sc(21,S(111),T[113]-.1,'pan',-1),
 sc(20,S(115),T[116]-.1),
 sc(11,S(121),T[122]-.1),
 sc(18,S(124),T[125]-.1,'pan',card=card('right','Nuevo Sarcófago Seguro','Colocado en 2016')),
 sc(18,S(125),T[127]-.1,'kenburns',-1,card('left','Febrero de 2025','Un dron daña la cubierta',RED)),
 sc(19,S(128),T[131]-.1,'pan'),
 sc(16,T[133]-.1,D-10.2,'pan',-1)]
def d3(id,shot,a,b,at,why,title=None,sub=None):return dict(id='c22_'+id,scene='chernobyl',shot=shot,t0=round(a,2),t1=round(b,2),at=at,why=why,**({'tag':dict(title=title,sub=sub)} if title else {}))
S3=[d3('pripyat','pripyat',T[13]-.1,min(T[16]-.1,T[13]+7.8),[30.056,51.406],'the living city before the night: what was lost','Prípiat','Una ciudad joven'),
 d3('core','core',T[17]-.1,T[17]+7.8,NPP,'the inside of an RBMK: graphite, channels and rods cannot be shown on a map','Reactor RBMK','Representación simplificada'),
 d3('rods','rods',T[60]-.1,T[60]+7.8,NPP,'the emergency button moment: graphite tips entering the core','AZ-5','Las puntas eran de grafito'),
 d3('arch','arch',T[122]-.1,T[122]+7.8,NPP,'the giant arch sliding over the old cover: scale and movement','El arco de acero','Deslizado sobre raíles · 2016'),
 d3('wheel','wheel',D-10.2,D-2.4,[30.056,51.406],'the quiet ending: the ferris wheel that never opened')]
# the basemap has no rivers: draw the ones around the plant, or close views are an empty green field
def path(pts,close=False):return 'M'+'L'.join(f'{x*K:.3f} {Y(y):.3f}' for x,y in pts)+('Z' if close else '')
def river(pts,w):return dict(d=path(pts),t=0,color='#63BCE4',width=w,solid=True)
RIV=[river([[23.9,51.9],[25,52],[26.1,52.12],[27.2,52.08],[28.3,52.06],[29.2,51.86],[29.7,51.62],[30.06,51.42],[30.25,51.27],[30.45,51.12]],7),
 river([[30.3,54.5],[30.4,53.9],[30.02,53.1],[30.3,52.5],[30.62,51.9],[30.5,51.45],[30.47,51.08]],9),
 river([[30.53,50.62],[30.56,50.4],[31.1,49.92],[31.8,49.5],[32.5,49.2],[33.45,49.05],[34.6,48.52],[35.12,47.85],[34.4,47.5],[33.35,46.78],[32.4,46.6]],9),
 river([[33.3,52.35],[32.3,51.9],[31.3,51.5],[30.95,50.98],[30.55,50.62]],5),
 dict(d=path([[30.35,51.14],[30.5,51.16],[30.62,50.98],[30.6,50.7],[30.47,50.58],[30.42,50.8],[30.28,50.98]],True),t=0,fill='#63BCE4',fillOpacity=1,noStroke=True)]
for b_ in B:
    if b_['camera']['zoom']>17:b_['camera']['zoom']=17
    z=b_['camera']['zoom'];c=b_['camera']['center']
    if z>=8 and math.dist(c,NPP)<6:
        b_['overlays']=RIV+b_.get('overlays',[])
        if not b_.get('pins'):b_['pins']=[pin(NPP,'Chernóbil',0,'left','exclaim',1.3),pin(KYIV,'Kiev',0,'right','city',1.1)]
    if T[31]-.3<=b_['start']<T[71]:
        for x in b_.get('bigText',[]):x.update(x=min(x['x'],.37),size=min(x['size'],92))
# close views of an empty field say little: after the big text has been read, a picture of the same moment takes over
def fill(n,a,b,motion='kenburns',dir=1,hold=2.6):
    t0,t1=T[a]-.1+hold,T[b]-.1
    for x,y in sorted([(c['t0'],c['t1']) for c in SC]+[(c['t0'],c['t1']) for c in S3]):
        if x<=t0<y:t0=y
        elif t0<x<t1:t1=x
    if t1-t0>=1.8:SC.append(sc(n,t0,t1,motion,dir))
for a_ in [(16,11,13,'pan',1,3.5),(1,15,17,'kenburns',1,1.2),(4,19,20,'pan',-1,2.6),(1,25,26,'kenburns',-1,2.0),(5,28,29,'kenburns',1,3.6),
           (6,40,43,'kenburns',-1,4.5),(9,45,47,'kenburns',-1,4.0),(3,52,55,'pan',1,6.0),(8,55,56,'kenburns',1,0),(10,64,67,'kenburns',-1,3.0),(11,71,73,'kenburns',-1,.6),
           (3,74,75,'pan',-1,.8),(21,81,83,'kenburns',1,4.0),(16,88,89,'kenburns',-1,3.0),(12,102,104,'pan',-1,3.0),(5,116,119,'pan',1,6.0),(1,119,121,'kenburns',1,3.0),(17,123,124,'pan',-1,.5),(19,127,128,'kenburns',1,1.5),(20,113,115,'kenburns',1,8.0)]:
    n_,x,y,m,d,h=a_;fill(n_,x,y,m,d,h)
for b_ in B:
    if b_['camera']['zoom']>17:b_['camera']['zoom']=17
SC.sort(key=lambda c:c['t0'])
# a picture held for more than 8.5 s changes framing half-way (second motion, closer)
L=[]
for c in SC:
    if c['t1']-c['t0']>8.5:
        m=round((c['t0']+c['t1'])/2,2);L+=[dict(c,t1=m),{k:v for k,v in dict(c,t0=m,motion='pan' if c['motion']=='kenburns' else 'kenburns',dir=-c['dir'],fade=.15).items() if k!='card'}]
    else:L.append(c)
SC=L
# the power panel sits top right: during that night the title card goes to the left (card side = side of the picture)
for c in SC:
    if c.get('card') and T[31]-1<c['t0']<T[71]:c['card']=dict(c['card'],side='right')
# night of 25–26 April: thermal power, approximate values from the accident chronology
P=[(S(31),'25/04 01:00',3200),(T[32]+.3,'25/04 13:00',1600),(T[35],'25/04 23:10',1600),(S(39),'26/04 00:28',30),(T[44],'26/04 01:00',200),(S(50),'01:23:04',200),(T[63],'01:23:40',200)]
power=[dict(t=round(a,2),time=b,mw=c) for a,b,c in P];power[-1].update(over=True,end=round(T[71],2),clockAt=round(T[56],2))
TH=dict(cap='pop',capColor='#FFFFFF',capAccent=GOLD,capStroke='#0E1014',struct=dict(intro='none',progress='potencia',frame='vignette',outro='bars'))
json.dump(dict(title='Chernóbil: pulsaron el botón y fue peor',fps=30,durationSec=D,satellite='paint',basemap='basemap/none.geojson',cast={},beats=B,words=words,sfx=[],scenes=SC,scenes3d=S3,power=power,theme=TH),open(here/'story.json','w'),ensure_ascii=False,indent=1)
print(len(B),'beats',D);print('3D',[(s['shot'],s['t0'],round(s['t1']-s['t0'],1)) for s in S3]);print('pics',len(SC),'long',[(s['src'][7:9],round(s['t1']-s['t0'],1)) for s in SC if s['t1']-s['t0']>8 or s['t1']-s['t0']<1.5])
print('longest beats',sorted([(round(b['end']-b['start'],1),b['start']) for b in B])[-6:])
