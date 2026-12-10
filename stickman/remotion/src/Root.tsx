import React from 'react';
import {Composition} from 'remotion';
import {StickFilm} from './StickFilm';
import type {FilmProps} from './StickFilm';

const defaults: FilmProps = {scenes: []};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="StickFilm"
    component={StickFilm}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={300}
    defaultProps={defaults}
    calculateMetadata={({props}) => ({
      durationInFrames: Math.max(1, props.scenes.reduce((a, s) => a + s.frames, 0)),
    })}
  />
);
