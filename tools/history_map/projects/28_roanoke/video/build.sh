python3 -c "
h=open('base.html').read().replace(\"import {feature} from '/topo.js';\",\"import {feature} from '/topo.js';import {r3} from '/s3d.js';\").replace('//SHOTS\n',open('shots.js').read());open('index.html','w').write(h)"
