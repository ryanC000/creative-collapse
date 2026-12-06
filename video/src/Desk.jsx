import React from 'react';
import {useCurrentFrame, Easing} from 'remotion';
import {Stage, Stroke, Note, ease, serif, mono, INK} from './kit';

// Sample poems from data/fixtures/generations_sample.jsonl (q0001, q0003). First three lines.
const SHEETS = [
  {x: 110, y: 130, rot: -2.2, at: 0, tag: 'villanelle / a broken umbrella', lines: [
    'rain I hold the bones of light,', 'the spokes undone, the fabric torn and grey,',
    'I carry what is left into the night.']},
  {x: 975, y: 160, rot: 1.6, at: 9, tag: "sonnet / a grandmother's kitchen", lines: [
    'flour the morning learns its light;', 'the kettle hums the hymn it always knew;',
    'her hands made bread from nothing but the night,']},
];

const Sheet = ({s, i}) => {
  const f = useCurrentFrame();
  const drop = ease(f, s.at, s.at + 22, Easing.out(Easing.back(1.1)));
  return (
    <div style={{position: 'absolute', left: s.x, top: s.y, width: 835, height: 770,
      transform: `translateY(${(1 - drop) * 1000}px) rotate(${s.rot + (1 - drop) * (i ? 9 : -9)}deg)`,
      background: '#fbf7ee', boxShadow: '0 2px 3px #0003, 0 22px 40px -12px #0005'}}>
      <div style={{position: 'absolute', left: 70, top: 62, fontFamily: mono, fontSize: 24, color: '#8a8175'}}>{s.tag}</div>
      <div style={{position: 'absolute', left: 70, top: 150, fontFamily: serif, fontSize: 68, color: INK}}>
        The Weight of Light</div>
      {s.lines.map((line, j) => (
        <div key={j} style={{position: 'absolute', left: 70, top: 335 + j * 76, whiteSpace: 'nowrap',
          fontFamily: serif, fontSize: 35, color: INK}}>
          {j === 0 && <span style={{position: 'relative'}}>In the hush of
            <svg width="100%" height="20" viewBox="0 0 220 20" preserveAspectRatio="none"
              style={{position: 'absolute', left: 0, bottom: -9, overflow: 'visible'}}>
              <Stroke d="M2 9 C 60 4, 140 13, 218 6" a={272 + i * 8} b={286 + i * 8} w={4} />
            </svg></span>}{j === 0 && ' '}{line}
        </div>
      ))}
      <svg width="835" height="770" style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
        {i === 0
          ? <Stroke d="M120 152 C 270 118, 650 135, 652 192 C 655 252, 180 270, 70 220 C 5 188, 90 142, 285 138" a={249} b={263} />
          : <>
              <Stroke d="M110 158 C 290 112, 665 138, 655 196 C 645 258, 150 262, 62 214 C 20 170, 130 136, 330 140" a={255} b={269} w={7} />
              <Stroke d="M150 140 C 400 122, 672 152, 664 205 C 648 266, 120 272, 52 205 C 40 175, 85 155, 160 148" a={266} b={280} w={7} />
            </>}
      </svg>
      {i === 1 && <Note a={270} x={540} y={245} size={74} rot={-7}>again?</Note>}
    </div>
  );
};

export const Desk = () => (
  <Stage label="sample data" keys={[[0, 960, 540, 1], [58, 960, 540, 1.02], [84, 535, 400, 1.75], [132, 548, 398, 1.82],
    [156, 1370, 430, 1.75], [200, 1384, 434, 1.85], [228, 960, 545, 1], [370, 960, 545, 1.02], [482, 972, 537, 1.07]]}>
    {SHEETS.map((s, i) => <Sheet key={i} s={s} i={i} />)}
  </Stage>
);
