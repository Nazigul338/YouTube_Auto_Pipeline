import React from 'react';
import {Composition} from 'remotion';
import {LivingReel, LivingProps, calcMeta} from './LivingReel';

const defaults: LivingProps = {total: 4, fps: 30, shots: []};

export const RemotionRoot: React.FC = () => (
  <Composition
    id="LivingReel"
    component={LivingReel}
    durationInFrames={120}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={defaults}
    calculateMetadata={calcMeta}
  />
);
