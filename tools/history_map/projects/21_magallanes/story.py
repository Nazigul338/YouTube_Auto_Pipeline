"""Video 21 — «Salieron 5 naves. Solo 1 dio la vuelta al mundo» (ES, 16:9, ~8 min). Format: ship's log (day counter + ships left).
Map = main picture; 9 collage pictures full screen; 7 selected 3D shots. Writes story.json."""
import json,pathlib,re,math,datetime as dt
from PIL import Image
here=pathlib.Path(__file__).parent;root=here.parent.parent
J=json.loads((here/'words.json').read_text());words=J['words'];D=round(J['duration'],2)
T=[];i=0
for k,w in enumerate(words):
    if k==i:T.append(w['start'])
    if re.search(r'[.?!…]$',w['w']):i=k+1
def ws(x,after,n=0):
    c=[w['start'] for w in words if w['start']>=after-.01 and w['w'].strip('.,¿?:').lower()==x.lower()];return c[n]
G,R,CR,TEA='#FFC445','#FF7055','#FFF6E2','#8FE3E8'
MOL=[127.4,.7];SAN=[-6.4,36.8]
ATL=[[-6.6,36.6],[-16.5,28.5],[-21,14],[-26,0],[-31.5,-9],[-38,-19],[-42.6,-23.2]]
RIO=[[-42.6,-23.3],[-45,-28],[-50,-33],[-54.2,-35.6],[-56.4,-34.95]]
JUL=[[-54.2,-35.7],[-56.5,-39.5],[-61,-42.5],[-63.5,-45.5],[-65.2,-48],[-67.2,-49.4]]
SOU=[[-67.2,-49.4],[-67.3,-50.8],[-67.6,-52.4]]
STR=[[-67.6,-52.4],[-69.5,-52.55],[-70.4,-52.8],[-70.8,-53.3],[-70.95,-53.85],[-71.7,-53.85],[-72.7,-53.55],[-73.7,-53.1],[-75.5,-52.4]]
PAC=[[-75.5,-52.4],[-79,-44],[-87,-32],[-106,-22],[-136,-15],[-162,-4],[-184,7],[-201,12.6],[-215.3,13.2]]
PHI=[[-215.3,13.2],[-222,12],[-229,11],[-233.6,10.6],[-236,10.2]]
CEB=[[-236,10.2],[-237.4,8.2],[-240.4,7.2],[-243.6,5.6],[-241,4.6],[-236.5,4.2],[-233.6,2.2],[-232.7,.7]]
IND=[[-232.7,.6],[-233.4,-4],[-235.4,-9.6],[-245,-18],[-262,-31],[-284,-37],[-305,-38.5],[-326,-36.5],[-341.6,-36]]
AFR=[[-341.6,-36],[-347,-28],[-356,-14],[-369,-2],[-378,6],[-383.4,14.6]]
HOM=[[-383.4,14.9],[-388,22],[-390,31],[-384,37.5],[-374,37.3],[-366.6,36.6]]
IBE=[[-6.6,36.6],[-10.5,34],[-16.5,30],[-20,25],[-22,19],[-23,14]]
POR=[[-9.6,38.4],[-18,28],[-21,14],[-14,3],[-6,-8],[2,-24],[14,-36.5],[27,-36],[38,-26],[44,-12],[56,2],[73,9],[80,4.6],[92,6],[98,5.4],[103.6,1],[107,-4],[117,-5.5],[125,-2],[127.2,.5]]
MANO=[[127.2,.6],[121,-5.4],[110,-5.4],[106,-3],[103.4,1],[98,5.6],[88,6.5],[80,5],[75,10.5],[64,14],[52,13.4],[43.6,12.2],[38.4,20],[34.2,27],[32.4,30.6],[27,33.4],[20,36.5],[18.6,40.4],[13,44.9]]
leg=lambda p,c=G,kind='line',t0=-2,t1=-1,n=1,**k:dict({'from':p[0],'to':p[-1]},path=p,color=c,kind=kind,t0=round(t0,2),t1=round(t1,2),count=n,sailFlag='old',size=.6,gap=.09,spread=18,**k)
def big(s,t=.25,y=.13,size=96,color=CR,x=.5):return dict(text=s,t=round(max(.05,t),2),x=x,y=y,size=size,rotate=0,color=color)
pin=lambda at,l,t=.3,side='right',icon='city',size=.95:dict(at=at,label=l,t=round(t,2),icon=icon,size=size,labelSide=side)
B=[]
def beat(t,center,zoom,move=1.2,drift=.04,**k):
    t=round(max(0,t),2)
    if B:
        q=B[-1]['camera'];d=math.dist(q['center'],center)
        if d>30 and max(q['zoom'],zoom)>8:move=.01     # a long close pan would only show empty sea
        B[-1]['end']=t
    B.append(dict(start=t,end=D,camera=dict(center=center,zoom=zoom,move=move,drift=drift),**k))
S=lambda n,o=-.1:T[n]+o
past=lambda *L:[leg(p,G) for p in L]
# —— hook
beat(0,[-13,29.5],6.4,drift=.12,routes=[leg(IBE,G,'ship',-8,9,5)],bigText=[big('5 NAVES',.35,x=.32,size=130)])
beat(S(1),[-13,27],5.4,move=1.4,routes=[leg(IBE,G,'ship',-8-S(1),9-S(1),5)],bigText=[big('OTRO LO TERMINÓ',.2,size=110,color=G,x=.4)])
beat(S(2),[-190,4],.9,move=1.7,drift=.02,routes=past(ATL,RIO,JUL,SOU,STR,PAC,PHI,CEB)+[leg(IND+AFR[1:]+HOM[1:],R,'ship',.5,3.0,1)],bigText=[big('5 SALIERON  ·  1 VOLVIÓ',ws('solo',T[2])-S(2),size=104)])
beat(S(3),[-190,4],.96,move=1,drift=.02,routes=past(ATL,RIO,JUL,SOU,STR,PAC,PHI,CEB)+[leg(IND+AFR[1:]+HOM[1:],R)],bigText=[big('FALTA 1 DÍA',ws('faltaba',T[3])-S(3),size=150,color=R)])
beat(S(4),[-23,13],6,drift=.10,pins=[pin([-23.6,15],'¿Miércoles o jueves?',.4,'right','question',1.5)])
beat(S(5),[-6.6,37],16,move=.01,drift=.12,pins=[pin([-6,37.39],'Sevilla',.2),pin([-6.35,36.78],'Sanlúcar de Barrameda',.6)])
# —— why: cloves
beat(S(6),[118,2],5.2,move=.01,drift=.10,bigText=[big('EL CLAVO DE OLOR',.15,size=110,color=G)])
beat(S(7),[124,1],7,move=1.3,drift=.12,pins=[pin(MOL,'Las Molucas',ws('molucas',T[7])-S(7)-.4,'right','gold',1.3)],bigText=[big('5 SIGLOS ATRÁS',.3,size=92)])
beat(S(8),[70,18],2.6,move=1.6,routes=[leg(MANO,G,'line',.3,3.6)],pins=[pin(MOL,'Molucas',0,'bottom'),pin([75.8,11.2],'Calicut',1.7),pin([31.2,30],'El Cairo',2.6,'left'),pin([12.4,45.4],'Venecia',3.3,'top')],bigText=[big('EL PRECIO SUBE',ws('cada',T[8])-S(8),size=104,color=R)])
beat(S(9),[58,4],2.05,move=1.2,routes=[leg(POR,TEA,'ship',.2,4.6,2)],pins=[pin([-9.1,38.7],'Lisboa',.1,'top'),pin(MOL,'Molucas',0,'bottom')],bigText=[big('LA RUTA DE PORTUGAL',.4,size=96,color=TEA)])
def mer(lon,c=CR,w=6,t=.2,a=-68,b=74,solid=False):
    k=1920/360;y=lambda la:-math.degrees(math.asinh(math.tan(math.radians(la))))*k
    return dict(d=f'M{lon*k:.4f} {y(a):.4f}L{lon*k:.4f} {y(b):.4f}',t=round(t,2),color=c,width=w,solid=solid)
beat(S(11),[-38,12],2.5,move=1.4,overlays=[mer(-46.5,R,8,ws('línea',T[11])-S(11)-.5)],bigText=[big('1494 · EL OCÉANO, REPARTIDO',.3,size=88),big('CASTILLA',ws('oeste',T[11])-S(11),y=.45,x=.24,size=92,color=R),big('PORTUGAL',ws('este',T[11])-S(11),y=.45,x=.70,size=92,color=TEA)])
beat(S(12),[-120,8],1.55,move=1.6,routes=[leg([SAN,[-30,20],[-75,2],[-120,-6],[-170,0],[-232.6,.7]],R,'line',1.6,4.9)],pins=[pin(SAN,'España',.2,'top'),pin([-232.6,.7],'Molucas',4.6,'bottom')],bigText=[big('¿AL ESTE… POR EL OESTE?',.4,size=100,color=G)])
# —— the man and the plan
beat(S(13),[-8,40],9,move=.01,drift=.10)
beat(S(14)+3.0,[-6,40],11,move=1,drift=.06,pins=[pin([-9.1,38.7],'Portugal: no',.1,'bottom','cross',1.2)])
beat(S(15),[-4,41],13,move=1.0,pins=[pin([-4.73,41.65],'Valladolid, 1518',.3,'top','crown',1.4)],bigText=[big('CARLOS I DICE QUE SÍ',.6,size=100,color=G)])
beat(S(16),[-110,8],1.5,move=.01,bigText=[big('NO PROMETIÓ LA VUELTA AL MUNDO',.7,size=84,color=R)],routes=[leg([SAN,[-30,20],[-75,2],[-120,-6],[-170,0],[-232.6,.7]],CR)])
beat(S(17),[-110,8],1.5,drift=.05,bigText=[big('IR A LAS MOLUCAS… Y VOLVER',.2,size=92,color=G)],routes=[leg([SAN,[-30,20],[-75,2],[-120,-6],[-170,0],[-232.6,.7]],CR),leg([[-232.6,-3],[-170,-5],[-120,-12],[-75,-5],[-30,14],[-9,34]],G,'line',.4,2.2)])
# —— departure
beat(S(18),[-6.8,36.6],16,move=.01,drift=.04,pins=[pin([-6.35,36.78],'Sanlúcar de Barrameda',0)])
beat(S(19)+.1,[-11,33],10,move=1.2,routes=[leg(ATL[:3],G,'ship',-2,14,5)],bigText=[big('≈ 240 HOMBRES',1.2,size=110,x=.42)])
beat(S(20),[-14,30],8.5,routes=[leg(ATL[:3],G,'ship',-4.4,11.6,5)],bigText=[big('ANTONIO PIGAFETTA',ws('antonio',T[20])-S(20)-.3,size=96,x=.42),big('el cronista del viaje',ws('antonio',T[20])-S(20)+.4,y=.225,size=48,x=.42)])
beat(S(21),[-14,29],8,routes=[leg(ATL[:3],G,'ship',-8.7,7.3,5)],bigText=[big('JUAN SEBASTIÁN ELCANO',ws('juan',T[21])-S(21)-.3,size=92,x=.42,color=G)])
n=lambda w:ws(w,T[22])-S(22)
SHIPS=[('TRINIDAD','trinidad',.17,[-25.4,31.2]),('SAN ANTONIO','san',.33,[-22,29]),('CONCEPCIÓN','concepción',.5,[0,0]),('SANTIAGO','santiago',.66,[0,0]),('VICTORIA','victoria',.82,[0,0])]
beat(S(22),[-20,20],7,routes=[leg(ATL[:4],G,'ship',-9,12,5)],bigText=[big(a,n(b),y=.34 if i%2 else .22,x=x,size=66,color=G if a=='VICTORIA' else CR) for i,(a,b,x,_) in enumerate(SHIPS)])
beat(S(25),[-27,4],4.6,move=1.2,routes=[leg(ATL,G,'ship',-3,8,5)],bigText=[big('26 METROS PARA VIVIR 3 AÑOS',.4,size=84)])
beat(S(26),[-43,-22],11,move=1.4,routes=[leg(ATL,G)],pins=[pin([-43.2,-22.9],'Río de Janeiro',.5,'top')],bigText=[big('DICIEMBRE DE 1519',.3,size=84,x=.42)])
beat(S(29),[-54,-34],12,move=1.3,routes=[leg(ATL,G),leg(RIO,G,'ship',.2,4.6,5)],bigText=[big('¿EL PASO?',ws('paso',T[29])-S(29)-.4,size=130,color=G)])
beat(S(31),[-56.5,-34.8],20,move=1.6,routes=past(ATL,RIO),pins=[pin([-57.2,-34.9],'Río de la Plata',ws('plata',T[33])-S(31)-.7,'top','cross',1.2)],bigText=[big('AGUA DULCE',.2,size=130,color=R)])
beat(S(34),[-61,-42],7,move=1.6,routes=past(ATL,RIO)+[leg(JUL,G,'ship',.4,5.2,5)],bigText=[big('EL INVIERNO GANA',1.5,size=104,color=TEA)])
beat(S(35),[-67,-49],15,move=1.4,routes=past(ATL,RIO,JUL),pins=[pin([-67.7,-49.3],'Bahía de San Julián',ws('san',T[35])-S(35)-.3,'left')],bigText=[big('31 DE MARZO DE 1520',.3,size=88,x=.42)])
# —— mutiny
beat(S(37),[-66.8,-49.4],24,move=1.0,routes=past(JUL),props=[dict(icon='exclaim',at=[-66.6,-49.0],t=.5,size=1.5),dict(icon='exclaim',at=[-65.9,-49.4],t=.8,size=1.5),dict(icon='exclaim',at=[-66.5,-49.85],t=1.1,size=1.5)],bigText=[big('3 DE 5 SE REBELAN',.4,size=110,color=R)])
beat(S(38),[-66.8,-49.4],22,drift=.06,routes=past(JUL),bigText=[big('MAGALLANES RECUPERA EL CONTROL',.3,size=76,x=.43)])
beat(S(39),[-66.8,-49.4],20,drift=.06,routes=past(JUL),pins=[pin([-67.7,-49.3],'Elcano: rebelde y perdonado',.4,'right','scroll',1.3)])
beat(S(41),[-68,-50],17,move=1.2,routes=past(JUL)+[leg([[-67.4,-49.4],[-67.6,-49.9],[-68.1,-50.15]],R,'ship',.3,2.6,1)],pins=[pin([-68.4,-50.1],'La Santiago',2.6,'bottom','cross',1.2)])
beat(S(42),[-68,-50],17,drift=.05,routes=past(JUL),bigText=[big('QUEDAN 4',.1,size=170,color=R)])
# —— strait
beat(S(43),[-67.5,-51.6],16,move=1.2,routes=past(JUL)+[leg(SOU,G,'ship',.2,2.6,4)],bigText=[big('21 DE OCTUBRE DE 1520',.2,size=88,x=.42)])
beat(S(44)+.2,[-69,-52.6],22,move=1.4,routes=past(JUL,SOU)+[leg(STR[:4],G,'ship',.2,5.2,4)],bigText=[big('AGUA SALADA',ws('salada',T[44])-S(44)-.5,size=130,color=TEA)])
beat(S(46),[-71,-53.2],19,move=1.3,routes=past(JUL,SOU)+[leg(STR,G,'ship',-1.6,8,4)],bigText=[big('ESTRECHO DE MAGALLANES',.3,size=86,x=.42)])
beat(S(48)+2.0,[-69.5,-53.6],17,drift=.05,routes=past(JUL,SOU,STR[:6]),pins=[pin([-68.6,-54.0],'Tierra del Fuego',-.5,'right','fire',1.4)])
beat(S(49),[-70.6,-53.2],22,move=1.0,routes=past(SOU,STR[:6]),pins=[pin([-70.7,-52.75],'¿San Antonio?',1.4,'right','question',1.4)])
beat(S(50),[-45,-12],2.7,move=1.8,routes=past(ATL,RIO,JUL,SOU,STR)+[leg([[-67.4,-52.2],[-60,-46],[-46,-34],[-30,-12],[-26,6],[-24,22],[-12,33],[-7,36.4]],R,'ship',.9,6,1)],bigText=[big('DESERTÓ',ws('tripulación',T[51])-S(50),size=140,color=R)])
beat(S(52),[-70.8,-53.2],16,move=.01,drift=.10,routes=past(SOU,STR),bigText=[big('QUEDAN 3',.05,size=170,color=R)])
beat(S(53),[-77,-51],11,move=1.4,routes=past(SOU,STR)+[leg(PAC[:3],G,'ship',-.4,9,3)],bigText=[big('28 DE NOVIEMBRE DE 1520',.2,size=84,x=.42)])
# —— Pacific
beat(S(56),[-115,-20],2.7,move=1.6,routes=past(STR)+[leg(PAC,G,'ship',-1.6,24,3)],bigText=[big('«FALTA POCO»',.4,size=110)])
beat(S(57),[-150,0],1.62,move=1.7,routes=past(STR)+[leg(PAC,G,'ship',-3.9,21.7,3)],bigText=[big('≈ 1/3 DEL PLANETA',ws('pacífico',T[57])-S(57)+.4,size=120,color=TEA)])
beat(S(58),[-150,0],1.62,drift=.03,routes=past(STR)+[leg(PAC,G,'ship',-9.2,16.4,3)],bigText=[big('EN LOS MAPAS, CASI NO EXISTÍA',.6,size=84)])
beat(S(59),[-150,4],1.75,move=1.1,routes=past(STR)+[leg(PAC,G,'ship',-12.7,12.9,3)],overlays=[mer(-118,R,9,1.0,-50,55)],pins=[pin([-118,30],'Asia, según muchos',1.2,'left','question',1.3),pin([-222,30],'Asia real',2.2,'left','check',1.3)])
beat(S(60),[-150,0],1.62,move=1.1,routes=past(STR)+[leg(PAC,G,'ship',-16,9.6,3)],bigText=[big('DISTANCIA: DESCONOCIDA',.6,size=96,color=R)])
beat(S(62),[-140,-12],2.3,move=1.4,routes=past(STR)+[leg(PAC,G,'ship',-13,18,3)],bigText=[big('3 MESES Y 20 DÍAS',.3,size=130,color=R),big('sin comida fresca',1.0,y=.235,size=56)])
beat(S(65),[-150,-8],2.6,move=1,routes=past(STR)+[leg(PAC,G,'ship',-21.2,11,3)],bigText=[big('CUERO DE LOS MÁSTILES',.3,size=92)])
beat(S(66),[-156,-6],2.8,routes=past(STR)+[leg(PAC,G,'ship',-24.9,7.3,3)],bigText=[big('1 RATA = ½ DUCADO',ws('rata',T[66])-S(66),size=120,color=G)])
beat(S(67),[-160,-4],3,routes=past(STR)+[leg(PAC,G,'ship',-28.4,14,3)],bigText=[big('ESCORBUTO',ws('escorbuto',T[68])-S(67)-.1,size=150,color=R),big('falta de vitamina C',ws('falta',T[68])-S(67),y=.245,size=56)])
beat(S(69),[-164,-2],2.8,routes=past(STR)+[leg(PAC,G,'ship',-34.8,7.6,3)],bigText=[big('19 MUERTOS',ws('19',T[69])-S(69),size=130,color=R)])
beat(S(70),[-150,-12],2.6,move=1.2,routes=past(STR)+[leg(PAC,G,'ship',-37.2,5.2,3)],pins=[pin([-138.8,-14.8],'Isla 1',ws('dos',T[70])-S(70)-.2,'top'),pin([-151.8,-10],'Isla 2',ws('dos',T[70])-S(70)+.2,'top')],bigText=[big('DESIERTAS',T[71]-S(70)+.8,size=130)])
beat(S(72),[-214,13],9,move=1.6,routes=past(PAC),pins=[pin([-215.2,13.45],'Guam',ws('guam',T[72])-S(72)-.4,'right')],bigText=[big('6 DE MARZO DE 1521',.4,size=88,x=.42),big('¡TIERRA!',ws('tierra',T[72])-S(72),y=.26,size=140,color=G)])
# —— Philippines
beat(S(73),[-227,11],7,move=1.4,routes=past(PAC)+[leg(PHI,G,'ship',.2,3.4,3)],pins=[pin([-237.6,13.4],'Filipinas',.8,'top')])
beat(S(74),[-247,6],5.6,move=1.4,routes=past(PAC,PHI)+[leg([[-257.8,2.2],[-255,.6]],CR)],pins=[pin([-257.8,2.2],'Malaca',ws('malaca',T[74])-S(74)-.5,'bottom')],bigText=[big('ENRIQUE, EL INTÉRPRETE',ws('enrique',T[74])-S(74)-.3,size=92)])
beat(S(75),[-236,10.4],13,move=1.4,routes=past(PHI),bigText=[big('¡LO ENTIENDEN!',ws('entendió',T[75])-S(75)-.5,size=140,color=G)])
beat(S(76),[-190,2],.95,move=1.8,drift=.02,routes=past(ATL,RIO,JUL,SOU,STR,PAC,PHI),bigText=[big('ASIA… POR EL OESTE',.7,size=110,color=TEA)])
MAC=[-235.98,10.3]
beat(S(78),[-236,10.4],15,move=1.6,pins=[pin([-236.1,10.3],'Cebú',.5,'left')],bigText=[big('UNA GUERRA AJENA',.5,size=110,color=R)])
beat(S(79),[-236,10.3],30,move=1.4,pins=[pin(MAC,'Mactán',.4,'right'),pin([-236.12,10.31],'Cebú',0,'left')],bigText=[big('LAPULAPU DICE NO',ws('lapulapu',T[79])-S(79),size=110)])
beat(S(80),[-236,10.3],34,drift=.08,pins=[pin(MAC,'Mactán',0,'right')],routes=[leg([[-235.7,9.85],[-235.75,10.05],[-235.9,10.2]],R,'march',.6,2.8)],bigText=[big('27 DE ABRIL DE 1521',.3,size=92,x=.42)])
beat(S(83),[-234.5,5],7.5,move=1.6,routes=past(PHI),pins=[pin([-235.98,10.3],'Magallanes †',0,'left','cross',1.2),pin([-232.6,.7],'Molucas',.6,'right','gold',1.2)])
beat(S(84),[-236,10.4],18,move=1.4,pins=[pin([-236.1,10.3],'Cebú',.2,'left','cross',1.2)],bigText=[big('LA EMBOSCADA',ws('emboscada',T[84])-S(84)-.2,size=120,color=R),big('más de 20 muertos',ws('más',T[84])-S(84),y=.235,size=56)])
beat(S(85),[-235.6,9.9],20,drift=.06,routes=past(PHI),bigText=[big('3 BARCOS, MUY POCA GENTE',.3,size=84)])
beat(S(86),[-235.7,9.9],22,drift=.06,routes=past(PHI),pins=[pin([-235.9,9.75],'La Concepción',.5,'bottom','fire',1.6)])
beat(S(87),[-235.7,9.9],22,drift=.03,bigText=[big('QUEDAN 2',.05,size=170,color=R)])
# —— Moluccas and the choice
beat(S(88),[-237,4],7,move=1.4,routes=past(PHI)+[leg(CEB,G,'ship',-.6,4.6,2)],pins=[pin([-232.6,.7],'Molucas',ws('molucas',T[88])-S(88)-.5,'right','gold',1.3)],bigText=[big('8 DE NOVIEMBRE DE 1521',.3,size=84,x=.42)])
beat(S(89),[-233,1],13,move=1.2,routes=past(CEB),pins=[pin([-232.6,.7],'Molucas',0,'right','gold',1.3)],bigText=[big('MÁS DE 2 AÑOS DESPUÉS',.3,size=92,x=.43)])
beat(S(90),[-232.8,.8],20,move=1.0,routes=past(CEB),pins=[pin([-232.6,.7],'Bodegas llenas',.3,'right','barrel',1.5)],bigText=[big('LA TRINIDAD HACE AGUA',ws('trinidad',T[90])-S(90),size=92,color=R)])
beat(S(92),[-190,4],1.12,move=1.8,drift=.02,routes=past(CEB)+[leg([[-232.4,1],[-215,14],[-190,26],[-160,30],[-130,24],[-108,14]],TEA,'line',.5,2.0),leg(IND+AFR[1:]+HOM[1:],R,'line',ws('oeste',T[92])-S(92)-.6,ws('puerto',T[92])-S(92))],bigText=[big('¿VOLVER?',.3,x=.68,y=.2,size=92,color=TEA),big('¿SEGUIR?',ws('seguir',T[92])-S(92),x=.24,y=.2,size=92,color=R)])
beat(S(93),[-290,-4],1.9,move=1.2,routes=past(CEB)+[leg(IND+AFR[1:]+HOM[1:],R)],bigText=[big('AL OESTE',.1,size=170,color=R)])
beat(S(94)+.3,[-190,4],.95,move=1.6,drift=.02,routes=past(ATL,RIO,JUL,SOU,STR,PAC,PHI,CEB)+[leg(IND+AFR[1:]+HOM[1:],R,'ship',.4,6.4,1)],bigText=[big('LA PRIMERA VUELTA AL MUNDO',ws('primera',T[94])-S(94)-.5,size=90,color=G)])
beat(S(95),[-205,12],3.2,move=1.4,routes=past(CEB)+[leg([[-232.4,1],[-222,10],[-212,22],[-203,34],[-200,40]],TEA,'ship',.2,3.0,1)],pins=[pin([-200,40],'Tormentas',3.2,'top','cross',1.3)],bigText=[big('LA TRINIDAD LO INTENTA',.3,size=88,color=TEA)])
beat(S(97),[-233,1],10,move=1.2,routes=past(CEB),bigText=[big('QUEDA 1',.05,size=190,color=R)])
beat(S(98),[-280,-22],2.5,move=1.7,routes=past(CEB)+[leg(IND,G,'ship',.2,4.4,1)],bigText=[big('EL ÍNDICO, SIN TOCAR TIERRA',.5,size=84)])
beat(S(99),[-341,-35],9,move=.8,drift=.03,routes=past(IND),pins=[pin([-341.5,-34.35],'Cabo de Buena Esperanza',0,'top')])
beat(S(101),[-358,-14],2.9,move=1.5,routes=past(IND)+[leg(AFR,G,'ship',-.4,4.6,1)],bigText=[big('MÁS DE 20 MUERTOS',.2,size=110,color=R)])
# —— the lost day
beat(S(102),[-381,14],11,move=1.6,routes=past(AFR),pins=[pin([-383.55,15],'Cabo Verde',ws('cabo',T[102])-S(102)-.3,'left')],bigText=[big('JULIO DE 1522',.3,size=92,x=.42)])
beat(S(103),[-383,15],15,drift=.06,routes=past(AFR),pins=[pin([-383.55,15],'Cabo Verde',0,'left')],bigText=[big('«VENIMOS DE AMÉRICA»',.3,size=92,x=.42)])
beat(S(104),[-383,15],18,drift=.06,routes=past(AFR),pins=[pin([-383.55,15],'¿Qué día es hoy?',.4,'left','question',1.5)])
beat(S(105),[-383,15],18,drift=.05,routes=past(AFR),bigText=[big('EN TIERRA: JUEVES',0.05,y=.17,size=104,color=R),big('A BORDO: MIÉRCOLES',T[106]-S(105),y=.31,size=104,color=G)])
beat(S(107),[-383,15],13,move=1.2,routes=past(AFR),pins=[pin([-383.55,15],'El diario de Pigafetta',.5,'left','scroll',1.6)],bigText=[big('NI UN DÍA SALTADO',ws('saltarse',T[107])-S(107)-.2,size=104)])
FULL=ATL+RIO[1:]+JUL[1:]+SOU[1:]+STR[1:]+PAC[1:]+PHI[1:]+CEB[1:]+IND[1:]+AFR[1:]+HOM[1:]
beat(S(108),[-190,4],.93,move=1.7,drift=.02,routes=[leg(FULL,G,'ship',2.6,17.5,1)],bigText=[big('PERSIGUIENDO AL SOL',ws('persiguiendo',T[109])-S(108),size=110,color=G)])
beat(S(110),[-190,4],.93,move=.6,drift=.02,routes=[leg(FULL,G,'ship',2.6-(S(110)-S(108)),17.5-(S(110)-S(108)),1)],bigText=[big('CADA DÍA: +1 MIN 20 S',ws('minuto',T[110])-S(110)-.3,size=110)])
beat(S(111),[-190,4],.93,move=.6,drift=.02,routes=[leg(FULL,G)],bigText=[big('1.082 DÍAS  →  24 HORAS',.6,size=110,color=R)])
beat(S(112),[-190,4],.93,move=.6,drift=.02,routes=[leg(FULL,G)],bigText=[big('UN AMANECER MENOS',.4,size=110,color=G)])
c0,c1,c2=S(114),ws('completa',T[115]),ws('día',T[116])
beat(S(113),[-190,2],.93,move=.6,drift=.01,routes=[leg(FULL,G,'ship',1.4,c2-S(113)-.2,1)])
beat(S(117),[-180,4],1.5,move=1.6,drift=.02,routes=[leg(FULL,G)],overlays=[mer(-180,R,9,.8)],bigText=[big('LÍNEA DE CAMBIO DE FECHA',ws('línea',T[117])-S(117),size=88,color=R)])
beat(S(118),[-180,4],1.7,drift=.03,routes=[leg(FULL,G),leg(PAC[4:],R,'ship',.2,3,3)],overlays=[mer(-180,R,9,0)])
# —— home
beat(S(119),[-383,15],14,move=.01,drift=.08,routes=past(AFR),pins=[pin([-383.55,15],'Descubiertos',.3,'left','exclaim',1.5)])
beat(S(120),[-382,22],6,move=1.4,routes=past(AFR)+[leg(HOM,G,'ship',1.8,8,1)],bigText=[big('ELCANO ESCAPA',ws('elcano',T[120])-S(120)-.2,size=110,color=G)])
beat(S(121),[-368,36.2],10,move=1.2,drift=.03,routes=past(AFR,HOM),pins=[pin([-366.35,36.78],'Sanlúcar',0)])
beat(S(122),[-367,36.7],15,move=1,drift=.05,routes=past(HOM),pins=[pin([-366.35,36.78],'Sanlúcar',0)],bigText=[big('240  →  18',.7,size=190,color=R)])
beat(S(124),[-366,37.2],14,drift=.05,pins=[pin([-366,37.39],'Sevilla',0)])
beat(S(126),[-330,16],2.4,move=1.6,routes=past(IND,AFR,HOM),pins=[pin([-383.55,15],'De Cabo Verde',1.6,'left'),pin([-232.6,.7],'De la Trinidad',4.0,'bottom')])
beat(S(127),[-190,4],.95,move=1.7,drift=.02,routes=[leg(FULL,G)],bigText=[big('≈ 35 PERSONAS',ws('35',T[127])-S(127)-.1,size=130,color=G)])
beat(S(128),[-364.7,41],12,move=.01,drift=.08,pins=[pin([-364.73,41.65],'El escudo de Elcano',.8,'top','shield',1.7)],bigText=[big('PRIMUS CIRCUMDEDISTI ME',ws('primus',T[128])-S(128),size=96,color=G)])
beat(S(129),[-364.7,41],13,drift=.05,bigText=[big('«EL PRIMERO QUE ME RODEÓ»',.1,size=96)])
beat(S(130),[-236,8],5,move=.01,drift=.10,bigText=[big('¿O QUIZÁ NO?',.05,size=170,color=R)])
E1=[[-257.8,2.2],[-262,6],[-280,4.6],[-287,8],[-304,2],[-316,-12],[-322,-26],[-333,-36],[-346,-36.5],[-358,-24],[-366,-8],[-374,3],[-381,14],[-378,28],[-369.6,38.4]]
sh=lambda P,d:[[x+d,y] for x,y in P]
beat(S(131),[-190,4],.95,move=1.7,drift=.02,routes=[leg(E1,TEA,'ship',ws('asia',T[131])-S(131)-.8,ws('antes',T[131])-S(131),1),leg(sh(E1,360),TEA),leg(ATL+RIO[1:]+JUL[1:]+SOU[1:]+STR[1:]+PAC[1:]+PHI[1:],G,'ship',ws('vuelto',T[131])-S(131)-.4,ws('lado',T[131])-S(131)+.4,1)],pins=[pin([-257.8,2.2],'Malaca',.6,'bottom')],bigText=[big('EL VIAJE DE ENRIQUE',.4,size=104,color=TEA)])
beat(S(132),[-236.4,9.6],12,move=1.4,routes=past(PHI),pins=[pin([-236.1,10.3],'Aquí se pierde su rastro',.5,'left','question',1.6)])
beat(S(133),[-247,6],6,move=1.4,routes=past(PHI)+[leg([[-236.2,10],[-240,7],[-246,6.6],[-252.5,4.4],[-255.6,1.6],[-257.6,2.1]],R,'line',.6,2.4)],pins=[pin([-257.8,2.2],'Malaca',.4,'left','question',1.4)],bigText=[big('¿EL PRIMERO?',ws('primero',T[133])-S(133),size=130,color=G)])
beat(S(134),[-250,5],7,drift=.05,routes=past(PHI),bigText=[big('ENRIQUE',.05,size=190,color=TEA)])
beat(S(135),[-250,5],6.4,drift=.05,bigText=[big('NADIE LO SABE',.05,size=130)])
beat(S(136),[-190,4],.92,move=1.6,drift=.015,routes=[leg(FULL,G)],bigText=[big('MAGALLANES',.1,x=.2,y=.17,size=84),big('ELCANO',T[137]-S(136),x=.5,y=.17,size=84,color=G),big('ENRIQUE',ws('tú',T[138])-S(136),x=.76,y=.30,size=84,color=TEA)])
# —— full-screen pictures (user's collage)
def sc(n,t0,t1,**k):
    f=root/f'public/img/mg_{n}.png';w,h=Image.open(f).size;return dict(dict(src=f'img/mg_{n}.png',t0=round(t0,2),t1=round(t1,2),ratio=round(w/h,3),fade=.45),**k)
card=lambda s,t,u,c=G:dict(side=s,title=t,sub=u,color=c)
SC=[sc('magallanes',T[13]+.1,T[14]+3.1,motion='kenburns',card=card('left','Fernando de Magallanes','Navegante portugués al servicio de España')),
 sc('flota',T[23]+.0,T[25]+.1,motion='pan'),
 sc('encuentro',T[27]+.0,T[29]-.1,motion='pan',dir=-1),
 sc('estrecho',T[43]+.8,T[44]+.4,motion='kenburns'),
 sc('regreso',T[63]-.05,T[65]-.0,motion='kenburns',dir=-1),
 sc('mactan',T[81]+.0,T[83]-.05,motion='pan'),
 sc('elcano',T[91]+.0,T[92]-.0,motion='kenburns',card=card('right','Juan Sebastián Elcano','Marino vasco, capitán de la Victoria')),
 sc('sevilla',T[123]+.0,T[124]+.0,motion='pan',dir=-1),
 sc('especias',T[124]+.6,T[126]-.1,motion='kenburns')]
# —— selected 3D
def d3(id,shot,a,b,at,why,title=None,sub=None):return dict(id='m21_'+id,scene='magellan',shot=shot,t0=round(a,2),t1=round(b,2),at=at,why=why,**({'tag':dict(title=title,sub=sub)} if title else {}))
S3=[d3('spices','spices',T[6]+1.0,T[7]-.15,MOL,'the cloves themselves: why kingdoms paid for this voyage','Clavo, nuez moscada','Las especias de las Molucas'),
 d3('departure','departure',T[18]+.6,T[19]+.35,[-6.9,36.4],'five ships and crews setting sail: scale a route line cannot show','20 de septiembre de 1519','Sanlúcar de Barrameda'),
 d3('winter','winter',T[36]-.1,T[37]-.35,[-67.2,-49.4],'five months of waiting in the cold: mood before the mutiny','Bahía de San Julián','Invierno de 1520'),
 d3('strait','strait',T[47]-.15,T[48]+1.9,[-70.9,-53.7],'night fires on the shore that gave Tierra del Fuego its name','El estrecho','Octubre – noviembre de 1520'),
 d3('calm','calm',T[54]-.1,T[56]-.35,[-79,-46],'the calm open ocean seen from above: how small the ships are','El Pacífico'),
 d3('storm','storm',T[99]+.5,T[101]-.2,[-341.6,-36],'the storm at the Cape that broke a mast','Cabo de Buena Esperanza','Mayo de 1522'),
 d3('return','return',T[121]+.5,T[122]+.1,[-367.2,36.5],'the single worn ship coming home: emotional turn of the story','La nao Victoria','6 de septiembre de 1522')]
day=lambda y,m,d:(dt.date(y,m,d)-dt.date(1519,9,20)).days
LOG=[(T[18],day(1519,9,20),5),(T[26],day(1519,12,13),5),(T[29]+1,day(1520,1,11),5),(T[35],day(1520,3,31),5),(T[41]+4,day(1520,5,22),4),(T[43],day(1520,10,21),4),(T[51]+1,day(1520,11,8),3),(T[53],day(1520,11,28),3),(T[62],day(1520,12,20),3),(T[72],day(1521,3,6),3),(T[73],day(1521,3,16),3),(T[80],day(1521,4,27),3),(T[86]+1.2,day(1521,5,2),2),(T[88],day(1521,11,8),2),(T[93],day(1521,12,21),2),(T[96]+1.8,day(1521,12,21),1),(T[99],day(1522,5,19),1),(T[102],day(1522,7,9),1),(T[119],day(1522,7,14),1),(T[121],day(1522,9,6),1)]
log=[dict(t=round(a,2),day=b,ships=c) for a,b,c in LOG]
TH=dict(cap='doc',capColor='#FFFDF5',capAccent=G,capStroke='#14202A',struct=dict(intro='none',progress='bitacora',frame='none',outro='vignette'))
json.dump(dict(title='Salieron 5 naves. Solo 1 dio la vuelta al mundo',fps=30,durationSec=D,satellite='paint',basemap='basemap/none.geojson',cast={},beats=B,words=words,sfx=[],scenes=SC,scenes3d=S3,log=log,clocks=dict(t0=round(T[113]+.4,2),a=round(c0+.4,2),b=round(c2,2),t1=round(T[117]-.1,2)),theme=TH),open(here/'story.json','w'),ensure_ascii=False,indent=1)
print(len(B),'beats',D);print([(s['src'][7:-4],s['t0'],round(s['t1']-s['t0'],1)) for s in SC]);print([(s['id'],s['t0'],round(s['t1']-s['t0'],1)) for s in S3])
print('longest beats',sorted([(round(b['end']-b['start'],1),b['start']) for b in B])[-6:])
