"""Rules for selected 3D scenes (user, 2026-12-24). python scripts/check_scenes3d.py story.json [--register VIDEO]
Map first and last, 3D 3–8 s each, at most 30 % of the film, ≥2 s of map between scenes, a reason for every scene,
and no shot that an earlier video already used (scenes3d/USED.json)."""
import json,pathlib,sys
root=pathlib.Path(__file__).resolve().parent.parent;USED=root/'scenes3d/USED.json'
def check(story,used,video=None):
    D=story['durationSec'];S=sorted(story.get('scenes3d',[]),key=lambda s:s['t0']);bad=[]
    share=sum(s['t1']-s['t0'] for s in S)/D
    if share>.30: bad.append(f'3D takes {share:.0%} of the film (limit 30%): the map must stay the main picture')
    if len({s['id'] for s in S})<len(S): bad.append('two scenes share one id')
    for a,b in zip(S,S[1:]):
        if b['t0']-a['t1']<2: bad.append(f"{a['id']} → {b['id']}: less than 2 s of map between them")
    if S and S[0]['t0']<2: bad.append('the film must open on the map')
    if S and D-S[-1]['t1']<2: bad.append('the film must end on the map')
    for s in S:
        d=s['t1']-s['t0']
        if not 3<=d<=8: bad.append(f"{s['id']}: {d:.1f} s (allowed 3–8)")
        if len(s.get('why','').split())<4: bad.append(f"{s['id']}: no reason given (why)")
        if not (root/f"scenes3d/scenes/{s['scene']}.js").exists(): bad.append(f"{s['id']}: scene module {s['scene']} is missing")
        o=used.get(f"{s['scene']}/{s['shot']}")
        if o and o!=video: bad.append(f"{s['id']}: this shot was already used in «{o}»")
    return share,bad
if __name__=='__main__':
    st=json.load(open(sys.argv[1]));used=json.loads(USED.read_text()) if USED.exists() else {};v=sys.argv[sys.argv.index('--register')+1] if '--register' in sys.argv else st['title']
    share,bad=check(st,used,v);print(f"3D scenes: {len(st.get('scenes3d',[]))}, {share:.0%} of the film");[print('❌',b) for b in bad]
    if bad: sys.exit(1)
    print('✅ 3D rules');
    if '--register' in sys.argv:
        used.update({f"{s['scene']}/{s['shot']}":v for s in st.get('scenes3d',[])});USED.write_text(json.dumps(used,ensure_ascii=False,indent=1)+'\n')
