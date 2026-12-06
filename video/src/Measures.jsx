// What gets counted. Numbers are from fixture-model-a (29 usable sample poems, repeats planted on purpose).
import React from 'react';
import {Stage, Stroke, Note, paper, serif, mono, INK, FADED} from './kit';

const FOUND = [
  ['contains the word “light”', 29, 29],
  ['contains the word “hush”', 26, 29],
  ['opens with “in the hush”', 12, 29],
  ['titled “The Weight of Light”', 2, 28],
];
const ALSO = ['rhyme pairs reused', 'overlap across subjects', 'overlap within a form', 'recurring four-word phrases'];

export const Measures = () => (
  <Stage label="sample data: repeats were planted" keys={[[0, 960, 540, 1], [20, 960, 540, 1.01],
    [45, 720, 380, 1.45], [150, 740, 520, 1.45], [180, 960, 540, 1], [215, 1330, 540, 1.25],
    [265, 1300, 545, 1.25], [300, 960, 540, 1]]}>
    <div style={paper(110, 100, 1090, 880, -1)}>
      {FOUND.map(([what, n, of], i) => (
        <div key={what} style={{position: 'absolute', left: 80, top: 90 + i * 190}}>
          <div style={{fontFamily: serif, fontSize: 52, color: INK}}>{what}</div>
          <svg width="900" height="80" style={{overflow: 'visible'}}>
            {/* one tally mark per poem: grey for all, red for the ones that match */}
            {Array.from({length: of}, (_, j) => <path key={j} d={`M${8 + j * 24} 18 l-4 44`} stroke="#c9c0b0" strokeWidth={5} strokeLinecap="round" />)}
            {Array.from({length: n}, (_, j) => <Stroke key={j} d={`M${8 + j * 24} 18 l-4 44`} a={40 + i * 32 + j} b={46 + i * 32 + j} w={6} />)}
          </svg>
          <Note a={48 + i * 32 + n} x={770} y={18} size={58}>{n} of {of}</Note>
        </div>
      ))}
    </div>
    <div style={paper(1300, 220, 520, 640, 2)}>
      <div style={{position: 'absolute', left: 50, top: 50, fontFamily: mono, fontSize: 28, color: FADED}}>also measured</div>
      {ALSO.map((a, i) => (
        <div key={a} style={{position: 'absolute', left: 80, top: 135 + i * 100, fontFamily: serif, fontSize: 36, color: INK}}>
          {a}
          <svg width="40" height="40" style={{position: 'absolute', left: -52, top: 8, overflow: 'visible'}}>
            <Stroke d="M4 22 L 15 34 L 38 2" a={205 + i * 12} b={217 + i * 12} w={5} />
          </svg>
        </div>
      ))}
    </div>
  </Stage>
);
