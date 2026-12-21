import React from 'react';
import {Composition} from 'remotion';
import {Card, calculateCardMetadata} from './Card';
import {calculateDocMetadata, DocFilm} from './DocFilm';
import {calculateDriftMetadata, PhotoDrift} from './PhotoDrift';
import {calculateCineMetadata, CineSequence} from './CineSequence';
import {calculateDiagramMetadata, Diagram} from './Diagram';
import {GuideSheet} from './Guide';
import {calculateHeroMetadata, HeroScene} from './HeroScene';
import {calculateDepthMetadata, calculateDepthShotMetadata, DepthCine, DepthShot} from './DepthCine';

// One registration; every real video passes its own props (look, text, route, transitions, captions) from the
// pipeline's per-video edit concept, so the output is never a fixed template.
export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="GuideSheet"
      component={GuideSheet}
      durationInFrames={30}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={{
        palette: {paper: '#efe3c8', ink: '#2b2118', accent: '#c4552d', accent2: '#d79a3b', soil: '#8a6a46',
                  soil2: '#6f5236', water: '#3f7fa6'},
      }}
    />
    <Composition
      id="HeroScene"
      component={HeroScene}
      durationInFrames={150}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateHeroMetadata}
      defaultProps={{seconds: 5, bg: 'cellar' as const, sprite: 'stand' as const, side: 'left' as const,
                     caption: 'Cool, dark and damp: a root cellar', props: ['jar', 'barrel', 'cabbage'], seed: 'hero-test'}}
    />
    <Composition
      id="Diagram"
      component={Diagram}
      durationInFrames={240}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateDiagramMetadata}
      defaultProps={{
        template: 'cellar' as const,
        seconds: 8,
        seed: 'diagram-test',
        palette: {paper: '#efe3c8', ink: '#2b2118', accent: '#c4552d', accent2: '#d79a3b', soil: '#8a6a46',
                  soil2: '#6f5236', water: '#3f7fa6'},
        title: 'Below the frost line',
        labels: ['Frost line', 'Root cellar', 'Stable and cool'],
        numbers: ['3–5 ft', '7–21 °C'],
        events: [],
      }}
    />
    <Composition
      id="DocTest"
      component={DocFilm}
      durationInFrames={450}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateDocMetadata}
      defaultProps={{
        seed: 'doc-test-1',
        look: {bg: '#0e1116', ink: '#f2ede4', accent: '#d9a441', grain: 0.8, font: 'DejaVu Sans, Arial, sans-serif'},
        kicker: 'Silicon Valley · 1983',
        title: 'The Spreadsheet War',
        subtitle: 'How one program changed the office forever',
        mapTitle: 'From Cambridge to every desk',
        route: [
          {x: 0.28, y: 0.38, label: 'Cambridge'},
          {x: 0.52, y: 0.56, label: 'New York'},
          {x: 0.74, y: 0.42, label: 'The world'},
        ],
        quote: 'Software became the reason to buy a computer.',
        highlight: 'reason',
        lowerThird: 'Remotion render test · 16:9 · 30 fps',
        transitions: ['iris', 'wipe'],
        sceneSeconds: [5.5, 5.5, 5],
        transitionSeconds: 0.5,
        captions: [
          {text: 'In', startMs: 600, endMs: 900, timestampMs: 750, confidence: null},
          {text: ' 1983,', startMs: 900, endMs: 1700, timestampMs: 1300, confidence: null},
          {text: ' one', startMs: 1700, endMs: 2100, timestampMs: 1900, confidence: null},
          {text: ' program', startMs: 2100, endMs: 2800, timestampMs: 2450, confidence: null},
          {text: ' changed', startMs: 2800, endMs: 3400, timestampMs: 3100, confidence: null},
          {text: ' everything.', startMs: 3400, endMs: 4600, timestampMs: 4000, confidence: null},
          {text: 'It', startMs: 6200, endMs: 6500, timestampMs: 6350, confidence: null},
          {text: ' spread', startMs: 6500, endMs: 7200, timestampMs: 6850, confidence: null},
          {text: ' city', startMs: 7200, endMs: 7700, timestampMs: 7450, confidence: null},
          {text: ' by', startMs: 7700, endMs: 8000, timestampMs: 7850, confidence: null},
          {text: ' city.', startMs: 8000, endMs: 9200, timestampMs: 8600, confidence: null},
          {text: 'And', startMs: 11000, endMs: 11400, timestampMs: 11200, confidence: null},
          {text: ' the', startMs: 11400, endMs: 11700, timestampMs: 11550, confidence: null},
          {text: ' office', startMs: 11700, endMs: 12300, timestampMs: 12000, confidence: null},
          {text: ' never', startMs: 12300, endMs: 12800, timestampMs: 12550, confidence: null},
          {text: ' looked', startMs: 12800, endMs: 13300, timestampMs: 13050, confidence: null},
          {text: ' back.', startMs: 13300, endMs: 14600, timestampMs: 13950, confidence: null},
        ],
        audio: null,
        syncMarks: [],
      }}
    />
    <Composition
      id="PhotoDrift"
      component={PhotoDrift}
      durationInFrames={900}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateDriftMetadata}
      defaultProps={{
        seed: 'drift-test', images: [] as string[], moves: [] as ('push-in' | 'pull-out' | 'pan-left' | 'pan-right' | 'rise' | 'descend')[],
        sceneSeconds: 8.1, transitionSeconds: 0.8, transitions: ['fade', 'fade', 'fade'],
        title: 'Ночной паром', subtitle: 'тест', accent: '#e8b04a', audio: null as string | null, grain: 0.7,
      }}
    />
    <Composition
      id="CineSequence"
      component={CineSequence}
      durationInFrames={900}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateCineMetadata}
      defaultProps={{
        seed: 'cine', shots: [] as {src: string; camera: 'dolly-in' | 'dolly-out' | 'truck-left' | 'truck-right' | 'pedestal-up' | 'rack-focus' | 'parallax-orbit'; focus: [number, number]; seconds: number}[],
        transitions: [] as string[], transitionSeconds: 0.5, title: 'Перед выходом', subtitle: 'тест', endCard: '', accent: '#d9a441',
        audio: null as string | null,
      }}
    />
    <Composition
      id="DepthCine"
      component={DepthCine}
      durationInFrames={900}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateDepthMetadata}
      defaultProps={{
        seed: 'depth', shots: [] as import('./DepthCine').DShot[], transitions: [] as string[], transitionSeconds: 0.5,
        title: '', subtitle: '', endCard: '', accent: '#d9a441', audio: null as string | null,
      }}
    />
    <Composition
      id="DepthShot"
      component={DepthShot}
      durationInFrames={105}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateDepthShotMetadata}
      defaultProps={{shot: {bg: '', mid: '', near: '', path: 'push-depth' as const, atmo: [] as ('rain' | 'fog' | 'dust' | 'beam' | 'flicker' | 'bokeh' | 'haze')[], focus: [0.5, 0.5] as [number, number], seconds: 3.5, seed: 'x'}}}
    />
    <Composition
      id="Card"
      component={Card}
      durationInFrames={90}
      fps={30}
      width={1920}
      height={1080}
      calculateMetadata={calculateCardMetadata}
      defaultProps={{text: 'Похвала — не приговор', dur: 3, accent: '#f2c14e', style: 'focus' as const, seed: 'card-test'}}
    />
  </>
);
