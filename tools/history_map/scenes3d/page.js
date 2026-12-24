import {makeStage} from './kit/base.js';import {shots} from 'scene-module';
const q=new URLSearchParams(location.search),W=+q.get('w'),H=+q.get('h'),s=shots[q.get('shot')];
if(!s)window.err='no such shot: '+q.get('shot');else{const st=makeStage(W,H,s.mood);st.tall=H>W;const pose=s.build(st);window.frame=(t,D)=>{pose(t,D);st.draw(t);return st.rend.domElement.toDataURL('image/jpeg',.97)};window.ready=true}
