import json,re
T=json.loads(re.search(r'const T=(.*?),DUR=',open('timing.js').read()).group(1));m=lambda x:f'{int(x//60)}:{int(x%60):02d}'
C=[(0,'Nobody ever asked about my shoes'),(T['p2_01']['s'],'A town where lies make you float'),(T['p3_01']['s'],"The first \"I'm fine\""),(T['p4_01']['s'],'Juno notices the cracks'),(T['p5_01']['s'],"The mayor's offer"),(T['p6_01']['s'],'The night the iron stopped working'),(T['p7_01']['s'],"Founder's Day storm"),(T['p8_01']['s'],'How I learned to come down')]
open('../DZ010_opisanie.txt','w').write(f"""DZ010

НАЗВАНИЕ (бирин тандаңыз):
1. In My Town, Every Lie Makes You Float
2. I Never Floated. Here's What I Hid in My Shoes
3. Every Lie Lifts You Off the Ground. I Told 3,106.

ОПИСАНИЕ:
In Milo's town, a lie lifts you off the ground, and you stay up there until you take it back. Milo is seventeen and has never floated once. They even gave him a medal for it. But nobody has ever asked what's inside his shoes.

An original animated story about a boy, a storm, and the two words people say most when they don't mean them: "I'm fine."

What's the lie you tell the most? Tell me in the comments.

CHAPTERS
{chr(10).join(m(a)+' '+b for a,b in C)}

This is an invented story. The characters, the town and the events are fictional. Story, characters, animation and music were made for this channel; the voices are AI-generated.

If "I'm fine" hasn't been true for a while, one honest sentence to someone you trust is a good place to start.

#animatedstory #storytime #animation

ТЕГИ:
animated story, original animation, storytime animated, every lie makes you float, short animated film, cartoon story, story about honesty, i'm fine, grief story, family story, emotional animation, 2d animation, fantasy town story, day zero stories

YOUTUBE ЖҮКТӨӨДӨ:
- Файл: DZ010_every_lie_makes_you_float.mp4
- Субтитр: DZ010_subtitles_en.srt (English)
- Обложка: DZ010_oblojka.jpg
- Аудитория: "Not made for kids" (окуя өспүрүмдөр жана чоңдор үчүн)
""")
