// 100 subjects x 10 forms: every tile is one prompt. Then one model answers each.
import React from 'react';
import {useCurrentFrame, random, Easing} from 'remotion';
import {Stage, Stroke, Note, ease, paper, serif, mono, INK, PEN, FADED} from './kit';
import prompts from './prompts.json';
import grid from './grid.json';

const X = 330, Y = 450, W = 15, H = 44;
const tileX = (c) => X + c * W, tileY = (r) => Y + r * H;
const CALL = [100, 150, 200]; // when each example tile opens

export const Many = () => {
  const f = useCurrentFrame();
  const gather = ease(f, 45, 72, Easing.in(Easing.cubic));
  const active = f >= 250 ? -1 : CALL.reduce((a, t, i) => (f >= t ? i : a), -1);
  return (
    <Stage keys={[[0, 960, 540, 1.05], [70, 960, 540, 1.02], [105, 610, 470, 1.9], [240, 640, 540, 1.9],
      [270, 960, 540, 1], [340, 960, 540, 0.98]]}>
      {f < 73 && prompts.subjects.map((s, i) => {
        const land = ease(f, i * 0.7, i * 0.7 + 12, Easing.out(Easing.back(1.4)));
        const x = 170 + (i % 6) * 285 + random(`x${i}`) * 60, y = 130 + Math.floor(i / 6) * 150 + random(`y${i}`) * 40;
        return (
          <div key={s} style={{...paper(x + (900 - x) * gather, y + (520 - y) * gather - (1 - land) * 700, 190, 66,
            (random(`r${i}`) - 0.5) * 12), fontFamily: serif, fontSize: 30, color: INK, textAlign: 'center',
            lineHeight: '66px', scale: `${1 - gather * 0.8}`, opacity: 1 - ease(f, 66, 73)}}>{s}</div>
        );
      })}
      {f >= 66 && <div style={{...paper(150, 255, 1710, 660, -0.2), opacity: ease(f, 66, 78)}} />}
      {/* row and column labels */}
      {prompts.forms.map((name, r) => (
        <div key={name} style={{position: 'absolute', left: 150, width: X - 162, top: tileY(r) + 10, textAlign: 'right',
          fontFamily: mono, fontSize: 17, color: active >= 0 && grid.examples[active].row === r ? PEN : INK,
          opacity: ease(f, 72 + r, 84 + r)}}>{name}</div>
      ))}
      {grid.subjects.map((s, c) => (
        <div key={s} style={{position: 'absolute', left: tileX(c) + 1, top: Y - 8, transformOrigin: '0 0',
          transform: 'rotate(-90deg) translateY(0px)', whiteSpace: 'nowrap', fontFamily: mono, fontSize: 11, lineHeight: '13px',
          color: active >= 0 && grid.examples[active].col === c ? PEN : INK, opacity: ease(f, 72, 90)}}>{s}</div>
      ))}
      {/* one tile = one prompt; after the zoom out each gets its poem */}
      {f >= 70 && Array.from({length: 1000}, (_, i) => {
        const c = i % 100, r = Math.floor(i / 100);
        const t = ease(f, 70 + c * 0.2 + r, 82 + c * 0.2 + r);
        const poem = ease(f, 282 + c * 0.35 + r, 290 + c * 0.35 + r);
        return (
          <div key={i} style={{position: 'absolute', left: tileX(c) + 1.5, top: tileY(r) + 3, width: W - 3, height: H - 6,
            background: '#e6dcc6', border: '1px solid #b4a78d', boxSizing: 'border-box', opacity: t,
            transform: `scale(${t})`}}>
            {[0, 1, 2, 3, 4, 5].map((k) => <div key={k} style={{position: 'absolute', left: 2, top: 5 + k * 5, height: 1.6,
              width: (4 + random(`l${i}-${k}`) * 4) * poem, background: INK}} />)}
          </div>
        );
      })}
      {/* three real prompts, each tied to its tile */}
      {grid.examples.map((e, i) => {
        if (i !== active) return null;
        const t = ease(f, CALL[i], CALL[i] + 12);
        const cx = tileX(e.col) + W / 2, cy = tileY(e.row) + H / 2;
        const bx = cx + 100, by = e.row < 5 ? cy + 70 : cy - 215;
        return (
          <React.Fragment key={e.text}>
            <div style={{position: 'absolute', left: tileX(e.col), top: tileY(e.row) + 1, width: W, height: H - 2,
              border: `2.5px solid ${PEN}`, boxSizing: 'border-box', background: '#c3281c55'}} />
            <svg width="1920" height="1080" style={{position: 'absolute', inset: 0, overflow: 'visible'}}>
              <Stroke d={`M${cx + 9} ${cy} L ${bx} ${by + 60}`} a={CALL[i]} b={CALL[i] + 10} color={PEN} />
            </svg>
            <div style={{...paper(bx, by, 470, 150, -0.8), opacity: t, padding: '18px 24px', boxSizing: 'border-box'}}>
              <div style={{fontFamily: mono, fontSize: 18, color: FADED}}>{e.form} × {e.subject}</div>
              <div style={{fontFamily: serif, fontStyle: 'italic', fontSize: 31, lineHeight: 1.2, color: PEN,
                marginTop: 10}}>{e.text}</div>
            </div>
          </React.Fragment>
        );
      })}
      <div style={{position: 'absolute', left: 190, top: 285, fontFamily: mono, fontSize: 28, color: INK,
        opacity: ease(f, 80, 95)}}>{f < 282 ? '100 subjects × 10 forms · each tile is one prompt' : 'each model answers all of them'}</div>
      <Note a={318} x={1390} y={150} size={72}>1,000 poems</Note>
    </Stage>
  );
};
