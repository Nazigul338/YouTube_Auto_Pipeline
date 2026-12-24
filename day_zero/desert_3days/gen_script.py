import json
L = {1: [('n','Two bottles of water. One dead engine. And nobody knows which road they took.'),('n','Nadia only wanted to show her little brother a shortcut.'),('sami','Are you sure this is the right way?'),('n','An hour later the pavement was gone, and the back wheels were buried in sand.'),('nadia','No, no, no. Come on!'),('n','No signal. No shade. And the sun was still climbing.')],
 2: [('n',"Nadia's first idea was simple. Walk back to the highway."),('nadia',"It's only a few miles. We can make it."),('n','Then she remembered one rule. A car is easy to spot. A person walking is not.'),('n','So they stayed.'),('n','They opened the hood, and laid out rocks in a giant X that could be seen from the sky.'),('n','Then they did something that felt wrong. They stopped moving.'),('n','Through the hottest hours, they sat in the shade and saved their strength.')],
 3: [('n','At night, the desert turned cold.'),('sami',"Nadia, I'm scared."),('nadia','Me too. But we do this together.'),('n','By noon the next day, one bottle was empty.'),('n','Then, far away, Sami saw a shining lake.'),('sami','Water! Look! We have to go!'),('n','There was no lake. Only hot air bending the light.'),('n','Nadia held his hand until it faded.')],
 4: [('n','On the third morning, they heard an engine in the sky.'),('n','Nadia found her little mirror, and caught the sun.'),('n','Flash. Flash. Flash.'),('n','The plane turned.'),('ortiz',"You stayed with the car. That's why we found you."),('n','Tell someone your route. Carry more water than you need.'),('n',"And if you're stranded, stay where they can find you.")]}
lines, cnt = [], {}
for ch, ls in L.items():
    cnt = {}
    for who, text in ls:
        w = 'narrator' if who == 'n' else who; cnt[who] = cnt.get(who, 0) + 1
        lines.append({'id': f'c{ch}_{who}{cnt[who]}', 'ch': ch, 'who': w, 'text': text})
json.dump({'title': 'Stranded in the Desert', 'voices': {'narrator': {'name': '', 'color': '#ffffff'}, 'nadia': {'name': 'Nadia', 'color': '#7fe0d0'}, 'sami': {'name': 'Sami', 'color': '#ffd24a'}, 'ortiz': {'name': 'Ranger', 'color': '#c8e08a'}}, 'lines': lines}, open('script.json', 'w'), indent=1)
