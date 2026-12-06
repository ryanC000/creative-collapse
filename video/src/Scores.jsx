// Final Creative Collapse Index scores (given by the person, Dec 5 2026). Lower is better.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, PEN, FADED} from './kit';

const ROWS = [['Gemini 2.5 Flash Lite', 13.38, '94.5'], ['Qwen 2.5 3B *', 16.34, '43.0'], ['GPT-4.1 mini', 23.42, '99.1'],
  ['Llama 3.1 8B', 27.81, '80.5'], ['Llama 3.1 70B', 29.01, '85.5'], ['Qwen 2.5 72B', 32.23, '91.5']];
const Y = (i) => 320 + i * 100;

export const Scores = () => {
  const f = useCurrentFrame();
  const at = (x, y, size, family, color, a) => ({position: 'absolute', left: x, top: y, fontFamily: family,
    fontSize: size, color, whiteSpace: 'nowrap', opacity: ease(f, a, a + 14)});
  return (
    <Stage label="1,000 poems per model" keys={[[0, 960, 540, 1], [50, 900, 540, 1.08], [130, 900, 545, 1.08],
      [160, 1050, 540, 1.08], [256, 960, 540, 1.02]]}>
      <div style={paper(150, 90, 1620, 900, 0.3)} />
      <div style={at(230, 140, 54, serif, INK, 0)}>Creative Collapse Index</div>
      <div style={at(650, 232, 24, mono, INK, 10)}>0–100 · lower = less repetition</div>
      <div style={at(650, 265, 20, mono, FADED, 52)}>each part measured against shuffled poems</div>
      <div style={at(1450, 232, 24, mono, INK, 145)}>form adherence</div>
      <div style={at(1450, 265, 20, mono, FADED, 156)}>scored separately</div>
      {ROWS.map(([name, v, adh], i) => (
        <React.Fragment key={name}>
          <div style={at(230, Y(i), 38, serif, INK, 4 + i * 4)}>{name}</div>
          <div style={{position: 'absolute', left: 652, top: Y(i) + 8, height: 34, background: PEN,
            width: 20 * v * ease(f, 40 + i * 9, 68 + i * 9)}} />
          <div style={at(668 + 20 * v, Y(i) + 9, 28, mono, PEN, 58 + i * 9)}>{v.toFixed(2)}</div>
          <div style={at(1500, Y(i) + 8, 30, mono, INK, 150 + i * 5)}>{adh}%</div>
        </React.Fragment>
      ))}
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        <Stroke d={`M1485 ${Y(1) - 2} Q 1560 ${Y(1) - 12} 1630 ${Y(1) + 6} Q 1660 ${Y(1) + 48} 1560 ${Y(1) + 56} Q 1465 ${Y(1) + 54} 1478 ${Y(1) + 14}`} a={205} b={228} w={5} />
      </svg>
      <div style={at(230, 925, 22, mono, FADED, 205)}>* Qwen 3B often ignored the requested form, so read its score with care</div>
    </Stage>
  );
};
