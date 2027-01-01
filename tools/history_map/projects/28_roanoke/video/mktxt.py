import json
W=json.load(open('timeline.json'));st={}
for p,s,e,t in W['segs']:st.setdefault(p,t)
import unicodedata,re
n=lambda x:re.sub(r'[^a-z0-9 ]','',unicodedata.normalize('NFD',x.lower()).encode('ascii','ignore').decode())
ws=[n(w[0]) for w in W['w']]
def at(s):
    q=n(s).split();return next(W['w'][i][1] for i in range(len(ws)) if ws[i:i+len(q)]==q)
C=[(0,'Un hombre en una playa vacía'),(st[2],'La isla de Roanoke en el mapa'),(st[3],'El primer grupo y sus enemigos'),(st[4],'1587: llegan las familias'),(st[5],'Virginia Dare y la señal secreta'),(st[6],'Tres años sin poder volver'),(st[7],'CRO y CROATOAN: las pistas'),(at('Pero el tiempo empeora'),'La tormenta'),(st[8],'Los cuatro sospechosos'),(st[9],'La teoría de Croatoan'),(at('Y hay otra pista'),'El fuerte escondido en el mapa'),(st[10],'Las piedras falsas y el final')]
c='\n'.join(f'{int(t)//60}:{int(t)%60:02d} {x}' for t,x in C)
open('28_roanoke.txt','w').write(f'''TÍTULO:
La colonia perdida de Roanoke: el misterio que sigue sin resolverse

TÍTULOS ALTERNATIVOS:
- 115 personas desaparecieron y dejaron una palabra: CROATOAN
- Roanoke en el mapa: las 6 pistas de la colonia perdida

DESCRIPCIÓN:
En agosto de 1590, John White volvió a la isla de Roanoke a buscar a su hija, a su nieta y a más de cien colonos. Encontró las casas desmontadas y una palabra grabada en un poste: Croatoan. Sobre un mapa animado, con personajes en 2D y 3D, seguimos seis pistas y cuatro sospechosos: España, el hambre, una masacre y la isla de Croatoan, hoy Hatteras. Separamos lo que está documentado de lo que sigue en duda, incluidos los hallazgos presentados en 2025.

CAPÍTULOS:
{c}

FUENTES:
- National Park Service, Fort Raleigh National Historic Site: la colonia de 1587, el viaje de 1590 y las principales teorías
- Relato de John White sobre el viaje de 1590 (publicado por Richard Hakluyt; Encyclopedia Virginia)
- NCpedia y Departamento de Recursos Naturales y Culturales de Carolina del Norte: Croatoan, Aquascogoc, piedras de Dare
- John Lawson, A New Voyage to Carolina (1709)
- Stahle y otros, Science (1998): la sequía de 1587-1589 en los anillos de los árboles
- British Museum y First Colony Foundation: el mapa de John White y el parche (2012)
- Live Science y National Geographic: las escamas de hierro de Hatteras (2025) y las dudas de otros arqueólogos
- Mapas: Natural Earth; imagen de la Tierra: NASA Blue Marble

NOTA DE TRANSPARENCIA:
Narración con voz generada por IA (Google Gemini TTS). Música y efectos sintetizados. Las ilustraciones y animaciones son recreaciones, no imágenes de archivo: la ropa, las casas y el aspecto de las personas, también el de los pueblos nativos, son aproximados. Según White, la palabra completa estaba en un poste de la empalizada; en un árbol solo leyó CRO. Los mapas usan la costa actual, que ha cambiado desde el siglo XVI, y las rutas y la posición de las aldeas son aproximadas. El número de colonos varía según la fuente (115-117). Nadie ha demostrado qué les pasó. Video educativo.

#Historia #Roanoke #Misterio #MapaAnimado #Croatoan

ETIQUETAS:
roanoke, colonia perdida de roanoke, croatoan, john white, virginia dare, walter raleigh, manteo, isla hatteras, carolina del norte, misterios de la historia, misterios sin resolver, colonias inglesas, jamestown, piedras de dare, historia en mapas, mapa animado, documental en español
''');print(c)
