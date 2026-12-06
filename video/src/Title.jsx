// Title, then very different prompts all drift into the same two words (sample).
import React from 'react';
import {useCurrentFrame, random, Easing} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, PEN, FADED} from './kit';
import prompts from './prompts.json';

export const Title = () => {
  const f = useCurrentFrame();
  return (
    <Stage label="sample data" keys={[[0, 960, 540, 1.12], [50, 960, 540, 1.08], [110, 960, 540, 1], [442, 960, 540, 1.04]]}>
      <div style={paper(360, 80, 1200, 340, -0.8)} />
      <div style={{position: 'absolute', width: 1920, top: 140, textAlign: 'center', fontFamily: serif, fontSize: 138,
        color: INK, opacity: ease(f, 20, 36)}}>Creative Collapse</div>
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        <Stroke d="M520 318 C 800 301, 1140 333, 1400 305" a={30} b={52} color={PEN} />
      </svg>
      <div style={{position: 'absolute', width: 1920, top: 345, textAlign: 'center', fontFamily: mono, fontSize: 28,
        color: FADED, opacity: ease(f, 296, 316)}}>a poetry benchmark · method from Matthews &amp; Hamilton, 2026</div>
      {prompts.subjects.slice(0, 24).map((s, i) => {
        const land = ease(f, 56 + i * 3, 74 + i * 3, Easing.out(Easing.back(1.3)));
        const go = ease(f, 170 + i * 3, 205 + i * 3, Easing.inOut(Easing.cubic));
        const x = 150 + (i % 6) * 285 + random(`tx${i}`) * 50, y = 500 + Math.floor(i / 6) * 120 + random(`ty${i}`) * 30;
        const tx = i % 2 ? 1110 : 560, ty = 700 + random(`tz${i}`) * 16;
        return (
          <div key={s} style={{...paper(x + (tx - x) * go, y + (ty - y) * go + (1 - land) * 700, 230, 76,
            (random(`tr${i}`) - 0.5) * (12 - 6 * go)),  ...(go > 0.5 && i > 1 ? {boxShadow: 'none'} : null), fontFamily: serif, fontSize: go > 0.9 ? 40 : 28,
            fontStyle: go > 0.9 ? 'italic' : 'normal', color: go > 0.9 ? PEN : INK, textAlign: 'center',
            lineHeight: '76px', whiteSpace: 'nowrap', overflow: 'hidden', opacity: land}}>
            {go > 0.9 ? (i % 2 ? 'hush' : 'light') : s}
          </div>
        );
      })}
    </Stage>
  );
};
