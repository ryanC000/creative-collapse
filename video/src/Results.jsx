// Six models, 1,000 poems each, from the person's score files (Dec 5 2026). "shuf." = shuffled-poem baseline.
// Intervals are left off on purpose: several don't contain their own result.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, PEN, FADED} from './kit';

// [model, shared opening %, favorite phrase, phrase %, titles %, titles shuf, rhyme %, rhyme shuf]
const ROWS = [
  ['Qwen 2.5 72B', 51.6, 'in the heart of', '9.4', 80, 97, 33, 40],
  ['Llama 3.1 8B', 42.3, 'in twilight’s hush where', '5.0', 88, 99, 48, 43],
  ['Llama 3.1 70B', 40.9, 'in twilight’s hush where', '4.9', 84, 98, 44, 34],
  ['GPT-4.1 mini', 36.2, 'beneath the sky so', '1.9', 91, 99, 41, 37],
  ['Qwen 2.5 3B *', 26.2, 'in the heart of', '4.4', 89, 87, 25, 41],
  ['Gemini 2.5 Flash Lite', 18.7, 'for all to see', '1.5', 86, 98, 43, 38],
];
const Y = (i) => 300 + i * 112;

export const Results = () => {
  const f = useCurrentFrame();
  const at = (x, y, size, family, color, a) => ({position: 'absolute', left: x, top: y, fontFamily: family,
    fontSize: size, color, whiteSpace: 'nowrap', opacity: ease(f, a, a + 14)});
  const head = (x, a, top, sub) => (
    <>
      <div style={at(x, 170, 23, mono, INK, a)}>{top}</div>
      <div style={at(x, 205, 20, mono, FADED, a)}>{sub}</div>
    </>
  );
  return (
    <Stage label="1,000 poems per model" keys={[[0, 960, 540, 1.04], [96, 960, 540, 1], [112, 880, 540, 1.1],
      [140, 1050, 540, 1.1], [175, 960, 540, 1], [289, 960, 540, 1.03]]}>
      <div style={paper(70, 90, 1780, 920, -0.4)} />
      {head(460, 100, 'opens like another poem', 'shuffled: 0.4% or less')}
      {head(1000, 114, 'rhymes: top pairs', 'shuffled in grey')}
      {head(1360, 134, 'favorite four-word phrase', 'share of poems')}
      {ROWS.map(([name, open, phrase, ps, t, ts, r, rs], i) => (
        <React.Fragment key={name}>
          <div style={at(120, Y(i), 36, serif, INK, 8 + i * 6)}>{name}</div>
          <div style={{position: 'absolute', left: 462, top: Y(i) + 8, height: 30, background: PEN,
            width: 7 * open * ease(f, 104 + i * 3, 128 + i * 3)}} />
          <div style={at(476 + 7 * open, Y(i) + 8, 25, mono, PEN, 116 + i * 3)}>{open}%</div>
          <div style={at(1030, Y(i) + 4, 30, mono, INK, 118 + i * 3)}>{r}%</div>
          <div style={at(1120, Y(i) + 11, 22, mono, FADED, 118 + i * 3)}>{rs}%</div>
          <div style={at(1360, Y(i), 33, serif, INK, 138 + i * 3)}>“{phrase}”</div>
          <div style={at(1360, Y(i) + 44, 21, mono, PEN, 142 + i * 3)}>{ps}%</div>
        </React.Fragment>
      ))}
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        {/* the two Llama sizes share one favorite phrase */}
        <Stroke d={`M1350 ${Y(1) - 6} Q 1550 ${Y(1) - 22} 1745 ${Y(1) + 2} Q 1785 ${Y(2) - 20} 1740 ${Y(2) + 44} Q 1540 ${Y(2) + 66} 1352 ${Y(2) + 40} Q 1322 ${Y(1) + 50} 1370 ${Y(1) - 12}`} a={200} b={228} w={5} />
      </svg>
      <div style={at(120, 965, 20, mono, FADED, 30)}>* Qwen 3B: only 43% of poems fit their form</div>
    </Stage>
  );
};
