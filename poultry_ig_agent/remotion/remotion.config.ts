import {Config} from '@remotion/cli/config';

// Instagram Reels 9:16 1080x1920, 30 fps. Үн/музыка — Python (FFmpeg) кошот; Remotion визуалды гана жасайт.
Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
Config.setCodec('h264');
Config.setPixelFormat('yuv420p');
Config.setCrf(18);
Config.setOverwriteOutput(true);
