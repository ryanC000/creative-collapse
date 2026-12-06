import React from 'react';
import {Series, Sequence, Freeze, Audio, staticFile, useCurrentFrame, interpolate} from 'remotion';
import {Desk} from './Desk';
import {Title} from './Title';
import {Safety} from './Safety';
import {Many} from './Many';
import {Measures} from './Measures';
import {Pipeline} from './Pipeline';
import {Results} from './Results';
import {Weights} from './Weights';
import {Scores} from './Scores';
import {Close} from './Close';

// One voice recording per scene. frames = recording plus a short breath.
// warp: [film frame, animation frame] pairs that line older animations up with the spoken words.
export const SCENES = [
  [Desk, 482, '1'], [Title, 442, '2'], [Safety, 436, '4'],
  [Many, 296, '5', [[0, 0], [34, 40], [60, 72], [110, 100], [200, 250], [217, 278], [276, 325], [296, 340]]],
  [Measures, 348, '6', [[0, 0], [105, 40], [170, 104], [184, 136], [225, 190], [236, 205], [258, 217], [348, 310]]],
  [Pipeline, 238, '7', [[0, 0], [44, 80], [100, 120], [140, 150], [160, 175], [200, 230], [238, 300]]],
  [Results, 289, '8'], [Weights, 200, '9'], [Scores, 256, '10'], [Close, 591, '11'],
];

const Warped = ({Scene, warp}) => {
  const f = useCurrentFrame();
  const at = warp ? interpolate(f, warp.map((k) => k[0]), warp.map((k) => k[1]), {extrapolateRight: 'extend'}) : f;
  return <Freeze frame={at}><Scene /></Freeze>;
};

export const Film = () => (
  <Series>
    {SCENES.map(([Scene, frames, vo, warp]) => (
      <Series.Sequence key={vo} durationInFrames={frames}>
        <Warped Scene={Scene} warp={warp} />
        <Sequence from={6}><Audio src={staticFile(`vo/${vo}.wav`)} /></Sequence>
      </Series.Sequence>
    ))}
  </Series>
);
