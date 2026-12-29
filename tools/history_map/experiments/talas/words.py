import json,subprocess
import numpy as np
from faster_whisper import WhisperModel
M=WhisperModel('small',compute_type='int8')
W=[(w.word.strip(),round(w.start,2),round(w.end,2)) for s in M.transcribe(np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i','tts/Rasalgethi.mp3','-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32),language='es',word_timestamps=True,condition_on_previous_text=False)[0] for w in s.words]
json.dump(W,open('words.json','w'),ensure_ascii=False)
print(' '.join(f'{w}@{a}-{b}' for w,a,b in W))
