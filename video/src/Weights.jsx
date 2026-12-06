// The three parts of the Creative Collapse Index and their weights.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, PEN, FADED} from './kit';

const PARTS = [['openings', 60, 86], ['rhymes', 25, 123], ['phrases', 15, 161]];

export const Weights = () => {
  const f = useCurrentFrame();
  return (
    <Stage keys={[[0, 960, 540, 1.06], [80, 960, 540, 1], [200, 960, 540, 1.04]]}>
      <div style={paper(240, 150, 1440, 780, -0.5)} />
      <div style={{position: 'absolute', left: 330, top: 210, fontFamily: serif, fontSize: 60, color: INK,
        opacity: ease(f, 4, 18)}}>Creative Collapse Index</div>
      <div style={{position: 'absolute', left: 332, top: 292, fontFamily: mono, fontSize: 26, color: FADED,
        opacity: ease(f, 30, 48)}}>weighted by how strongly each part tells models apart</div>
      {PARTS.map(([name, w, a], i) => (
        <React.Fragment key={name}>
          <div style={{position: 'absolute', left: 332, top: 420 + i * 150, fontFamily: serif, fontSize: 52, color: INK,
            opacity: ease(f, 20 + i * 8, 34 + i * 8)}}>{name}</div>
          <div style={{position: 'absolute', left: 620, top: 428 + i * 150, height: 54, background: PEN,
            width: 13 * w * ease(f, a, a + 20)}} />
          <div style={{position: 'absolute', left: 640 + 13 * w, top: 428 + i * 150, fontFamily: mono, fontSize: 40,
            color: PEN, opacity: ease(f, a + 10, a + 22)}}>{w}%</div>
        </React.Fragment>
      ))}
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        <Stroke d="M335 278 C 560 268, 800 288, 1000 272" a={14} b={34} />
      </svg>
    </Stage>
  );
};
