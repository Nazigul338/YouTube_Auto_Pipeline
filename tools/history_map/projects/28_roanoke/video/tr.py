import glob,pickle,os,subprocess,numpy as np
from faster_whisper import WhisperModel
M=WhisperModel('small',compute_type='int8')
for p in range(1,11):
    g=glob.glob(f'p{p}/*.wav');c=f'p{p}/w.pkl'
    if not g:continue
    if not os.path.exists(c):
        a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',g[0],'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
        pickle.dump([(w.word.strip(),w.start,w.end) for s in M.transcribe(a,language='es',word_timestamps=True,condition_on_previous_text=False)[0] for w in s.words],open(c,'wb'))
    h=pickle.load(open(c,'rb'));print(p,round(h[-1][2],1),len(h),len(open(f'p{p}.txt').read().split()),' '.join(x[0] for x in h))
