// Past poetry: poem, email, article, picture end up with the same line. Then the title.
import React from 'react';
import {useCurrentFrame, Easing} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, PEN, FADED} from './kit';

const SHEETS = [['a poem', 4, -2], ['an email', 214, 1.4], ['an article', 254, -1], ['a picture', 290, 2]];

export const Close = () => {
  const f = useCurrentFrame();
  const spread = ease(f, 100, 200);
  const same = ease(f, 336, 366);
  const gone = ease(f, 382, 432);
  const away = ease(f, 440, 462, Easing.in(Easing.cubic));
  return (
    <Stage keys={[[0, 330, 520, 1.5], [75, 345, 520, 1.5], [200, 960, 540, 1], [380, 960, 540, 1.04],
      [440, 960, 540, 1.02], [470, 960, 540, 1.1], [591, 960, 540, 1.02]]}>
      <div style={{position: 'absolute', width: 1920, height: 1080, top: -away * 1100}}>
        {SHEETS.map(([name, a, rot], i) => {
          const t = i ? ease(f, a, a + 16, Easing.out(Easing.back(1.2))) : 1;
          return (
            <div key={name} style={{...paper(110 + i * 440, 250 + (1 - t) * 900, 390, 560, rot * (1 - same)), opacity: 1 - gone * 0.45}}>
              <div style={{position: 'absolute', left: 36, top: 30, fontFamily: mono, fontSize: 24, color: FADED}}>{name}</div>
              {i === 3 && <svg width="318" height="170" style={{position: 'absolute', left: 36, top: 80}}>
                <rect x="2" y="2" width="314" height="166" fill="none" stroke={INK} strokeWidth="3" />
                <path d="M2 140 Q 90 60 170 130 T 316 100" fill="none" stroke={INK} strokeWidth="3" />
                <circle cx="250" cy="52" r="24" fill="none" stroke={INK} strokeWidth="3" />
              </svg>}
              {Array.from({length: i === 3 ? 4 : 8}, (_, k) => (
                <div key={k} style={{position: 'absolute', left: 36, top: (i === 3 ? 340 : 160) + k * 45, height: 5,
                  width: (170 + ((i * 53 + k * 71) % 140)) * (1 - same) + 300 * same, background: '#26221d66',
                  opacity: 1 - gone * (k % 3 ? 0.8 : 0.3)}} />
              ))}
              <div style={{position: 'absolute', left: 36, top: i === 3 ? 272 : 86, fontFamily: serif, fontStyle: 'italic',
                fontSize: 40, color: PEN, opacity: same}}>In the hush of</div>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', width: 1920, height: 1080, top: (1 - ease(f, 448, 470, Easing.out(Easing.cubic))) * 1100}}>
        <div style={paper(360, 290, 1200, 480, -0.8)} />
        <div style={{position: 'absolute', width: 1920, top: 410, textAlign: 'center', fontFamily: serif, fontSize: 138,
          color: INK}}>Creative Collapse</div>
        <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
          <Stroke d="M520 605 C 800 588, 1140 620, 1400 592" a={472} b={500} />
        </svg>
        <div style={{position: 'absolute', width: 1920, top: 645, textAlign: 'center', fontFamily: mono, fontSize: 28,
          color: FADED, opacity: ease(f, 495, 515)}}>github.com/ryanC000/creative-collapse</div>
      </div>
    </Stage>
  );
};
