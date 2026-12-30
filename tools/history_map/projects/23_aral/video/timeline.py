import json
d=json.load(open('sent.json'));S=d['s'];dur=d['dur']
# fill unmatched sentences, then add a short breath after every paragraph
for k,s in enumerate(S):
    if s['a'] is None: s['a']=S[k-1]['b'];s['b']=s['a']+1.5
PAUSE=2.3;LEAD=.4
base=[sum(dur[:i]) for i in range(4)]
cuts=[];prev=None
for s in S:
    key=(s['part'],s['para'])
    if prev and key!=prev['key']:
        end=base[prev['part']]+prev['b'];start=base[s['part']]+s['a']
        cuts.append((end+start)/2)
    prev={'key':key,'part':s['part'],'b':s['b']}
f=lambda t:t+LEAD+PAUSE*sum(t>c for c in cuts)
for s in S: s['t']=round(f(base[s['part']]+s['a']),3);s['e']=round(f(base[s['part']]+s['b']),3)
total=round(f(sum(dur))+5,2)
json.dump({'s':S,'cuts':cuts,'lead':LEAD,'pause':PAUSE,'total':total},open('timeline.json','w'),ensure_ascii=False)
print(len(S),total)
