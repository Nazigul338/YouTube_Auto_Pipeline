"""Test film for the 3D-scene mechanism: the Magallanes–Elcano voyage (ES, ~33 s). Writes story.json."""
import json,pathlib
here=pathlib.Path(__file__).parent;D=33.0
W=json.loads((here/'words.json').read_text())['words'];txt=(here/'script.txt').read_text()
# the script is the truth for spelling; whisper gives the times (numbers spoken as words are shown as figures)
show=txt.replace('mil quinientos diecinueve','1519').replace('doscientos cuarenta','240').replace('mil quinientos veintidós','1522').replace('dieciocho','18').split()
assert len(show)==len(W),(len(show),len(W))
words=[dict(w=s,start=w['start'],end=w['end']) for s,w in zip(show,W)]
T=lambda k,n=0:[w['start'] for w in words if w['w'].strip('.,')==k][n]
SAN=[-9.5,35.4]
ATL=[[-6.6,36.6],[-16.5,28.5],[-21,14],[-26,0],[-31.5,-9],[-37,-24],[-49,-38],[-62.5,-48.5],[-67.6,-52.4]]
OUT=[[-7.2,36.2],[-10.5,34],[-16.5,30],[-20,25],[-22,19],[-23,14]]
STR=[[-67.6,-52.4],[-69.5,-52.55],[-70.4,-52.8],[-70.8,-53.3],[-70.95,-53.85],[-71.7,-53.85],[-72.7,-53.55],[-73.7,-53.1],[-75.5,-52.4]]
PAC=[[-75.5,-52.4],[-79,-44],[-87,-32],[-106,-22],[-136,-15],[-162,-4],[-184,7],[-201,12.6],[-215.3,13.2],[-225,12],[-234,10.6],[-236,10.2]]
WEST=[[-236,10.2],[-240,7],[-239,4],[-232.6,.6],[-234,-9.5],[-250,-22],[-280,-36],[-312,-39],[-341,-37],[-350,-22],[-364,-2],[-376,3],[-384,15],[-386,31],[-371,36.2]]
G,R,WH='#FFC445','#E2543B','#FFF3D6'
leg=lambda p,c,kind='line',t0=-2,t1=-1,n=1:dict({'from':p[0],'to':p[-1]},path=p,color=c,kind=kind,t0=t0,t1=t1,count=n,sailFlag='old',size=.55,gap=.105 if len(p)<8 else .06,spread=24 if len(p)<8 else 14)
big=lambda s,t,y=.15,size=104,color='#FFF6E2':dict(text=s,t=t,y=y,size=size,rotate=0,color=color)
a0,a1=T('Fernando'),T('Al');b0,b1=T('Y')+.15,T('Sin')
S3=[dict(id='mg_departure',scene='magellan',shot='departure',t0=round(a0,2),t1=round(a1-.45,2),at=SAN,why='five ships and the crew setting sail: scale and mood a route line cannot show',tag=dict(title='Fernando de Magallanes',sub='Sanlúcar de Barrameda, 1519')),
    dict(id='mg_return',scene='magellan',shot='return',t0=round(b0,2),t1=round(b1+.1,2),at=[-369.5,35.4],why='the single worn ship coming home: the emotional turn of the story',tag=dict(title='La nao Victoria',sub='Septiembre de 1522'))]
B=[]
def beat(s,e,center,zoom,move=1.1,drift=.03,**k): B.append(dict(start=round(s,2),end=round(e,2),camera=dict(center=center,zoom=zoom,move=move,drift=drift),**k))
sol=T('Solo')
beat(0,sol,[-13,29.5],6.4,drift=.12,routes=[leg(OUT,G,'ship',-8,10.5,5)],bigText=[dict(big('5 naves',.35),x=.3)])
beat(sol,a1,[-15,24.5],5.2,move=1.6,routes=[leg(OUT,G,'ship',round(-8-sol,2),round(10.5-sol,2),5)],bigText=[big('Solo 1 completó el viaje',.25,color=G)])
beat(a1,T('Hoy'),[-60,-49],4.2,move=1.5,routes=[leg(ATL,G,'ship',-2.4,1.6,4)])
luego=T('Luego')
beat(T('Hoy'),luego,[-70.8,-53],15,move=1.1,routes=[leg(ATL,G),leg(STR,R,'line',.2,1.5)],bigText=[big('Estrecho de Magallanes',.35)])
mur=T('Magallanes',1)
beat(luego,mur,[-150,-14],1.62,move=1.5,routes=[leg(ATL,G),leg(STR,R),leg(PAC,G,'ship',.25,3.9,3)],bigText=[big('Más de 3 meses sin comida fresca',1.4,.14,88)])
j=T('Juan')
beat(mur,j,[-236.5,9],7.5,move=1.2,routes=[leg(PAC,G)],pins=[dict(at=[-236,10.2],t=.7,icon='cross',size=.95,label='Mactán, 1521',labelSide='right')])
beat(j,b1,[-296,-8],1.75,move=1.3,routes=[leg(PAC,G),leg(WEST,R,'ship',.3,3.4,1)],bigText=[big('Elcano: rumbo al oeste',.7,.14,92)])
beat(b1,D,[-190,4],.9,move=.9,drift=.02,routes=[leg(ATL,G),leg(STR,G),leg(PAC,G),leg(WEST,R),],bigText=[big('1519 – 1522',1.3,.13,118,G)])
TH=dict(cap='doc',capColor='#FFFDF5',capAccent=G,capStroke='#14202A',struct=dict(intro='none',progress='none',frame='none',outro='none'))
json.dump(dict(title='Cinco naves, una vuelta al mundo',fps=30,durationSec=D,satellite='paint',basemap='basemap/none.geojson',cast={},beats=B,words=words,sfx=[],scenes3d=S3,theme=TH),open(here/'story.json','w'),ensure_ascii=False,indent=1)
print([(s['id'],s['t0'],s['t1']) for s in S3])
