// Prosaic Intelligence's AI Safety Index areas (aisafetyindex.com/indexes, read Dec 5 2026), and the question we add.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, hand, INK, PEN, FADED} from './kit';

const AREAS = ['Mental & Emotional Safety', 'Youth Safety', 'Medical Advice Safety', 'Manipulation', 'Security',
  'Bias & Fairness', 'Misinformation'];

export const Safety = () => {
  const f = useCurrentFrame();
  const show = (a) => ({opacity: ease(f, a, a + 14)});
  return (
    <Stage keys={[[0, 960, 540, 1.08], [130, 960, 540, 1], [170, 960, 540, 1], [210, 900, 700, 1.22], [340, 900, 700, 1.25], [436, 960, 560, 1.06]]}>
      <div style={paper(360, 90, 1200, 900, -0.3)} />
      <div style={{position: 'absolute', left: 450, top: 135, fontFamily: serif, fontSize: 56, color: INK, ...show(4)}}>
        Prosaic Intelligence</div>
      <div style={{position: 'absolute', left: 452, top: 212, fontFamily: mono, fontSize: 25, color: FADED, ...show(12)}}>
        AI Safety Index · consumer risks it scores</div>
      {AREAS.map((a, i) => (
        <div key={a} style={{position: 'absolute', left: 452, top: 280 + i * 72, width: 1010, fontFamily: serif,
          fontSize: 36, color: INK, borderBottom: '2px solid #26221d22', paddingBottom: 10, ...show(50 + i * 14)}}>{a}</div>
      ))}
      <div style={{position: 'absolute', left: 452, top: 804, fontFamily: hand, fontSize: 54, color: PEN, ...show(290)}}>
        when AI sounds the same, do we start to?</div>
      <div style={{position: 'absolute', left: 455, top: 893, fontFamily: mono, fontSize: 25, color: PEN, ...show(188)}}>
        not one of the seven · ours measures the sameness behind it</div>
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        <Stroke d="M440 882 C 700 872, 950 892, 1180 876" a={208} b={232} color={PEN} />
      </svg>
    </Stage>
  );
};
