// Hand-drawn flow chart of the benchmark's stages.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Stage, Stroke, ease, paper, serif, mono, INK, FADED, PEN} from './kit';

const W = 320, H = 130, STEP = 32;
const NODES = [
  [200, 270, 'subjects + forms', '100 × 10'], [600, 270, 'meta-prompt', 'Claude Haiku agents'],
  [1000, 270, 'prompts', 'validated + deduped'], [1400, 270, 'each model', '+ fixed system prompt'],
  [1400, 700, 'poems', 'title + body parsed'], [1000, 700, 'measures', 'lexical counts'],
  [600, 700, 'profile', 'one per model'],
];
const right = (x) => `M${x} 335 Q ${x + 36} 325 ${x + 70} 335 m-22 -14 l22 14 l-24 11`;
const left = (x) => `M${x} 765 Q ${x - 36} 777 ${x - 70} 765 m22 -14 l-22 14 l24 11`;
const ARROWS = [right(525), right(925), right(1325),
  'M1560 412 Q 1576 540 1558 686 m-13 -24 l13 24 l15 -23', left(1395), left(995)];

export const Pipeline = () => {
  const f = useCurrentFrame();
  return (
    <Stage keys={[[0, 640, 380, 1.5], [40, 640, 390, 1.5], [75, 760, 480, 1.4], [135, 800, 485, 1.4],
      [165, 1300, 450, 1.3], [195, 1250, 700, 1.35], [225, 800, 700, 1.35], [260, 960, 540, 1], [320, 960, 540, 1.02]]}>
      <div style={paper(130, 110, 1660, 860, -0.5)} />
      <div style={{position: 'absolute', left: 200, top: 175, fontFamily: mono, fontSize: 30, color: FADED}}>the pipeline</div>
      <svg width="1920" height="1080" style={{position: 'absolute', inset: 0}}>
        {NODES.map(([x, y], i) => <Stroke key={i} color={INK} w={4} a={i * STEP} b={i * STEP + 20}
          d={`M${x + 4} ${y + 3} Q ${x + W / 2} ${y - 5} ${x + W - 2} ${y + 2} L ${x + W - 5} ${y + H} Q ${x + W / 2} ${y + H + 8} ${x + 1} ${y + H - 2} L ${x + 6} ${y - 6}`} />)}
        {ARROWS.map((d, i) => <Stroke key={i} d={d} a={22 + i * STEP} b={34 + i * STEP} w={5} />)}
        {/* pen line from the meta-prompt box down to its text */}
        <Stroke d="M760 408 Q 748 440 756 468 m-12 -18 l12 18 l14 -17" a={58} b={72} w={4} />
      </svg>
      {NODES.map(([x, y, name, sub], i) => (
        <div key={name} style={{position: 'absolute', left: x, top: y + 18, width: W, textAlign: 'center',
          opacity: ease(f, 10 + i * STEP, 22 + i * STEP)}}>
          <div style={{fontFamily: serif, fontSize: 42, color: INK}}>{name}</div>
          <div style={{fontFamily: mono, fontSize: 21, color: FADED}}>{sub}</div>
        </div>
      ))}
      {/* the real meta-prompt (data/prompts/summary.json, abridged) and one prompt it produced (q0001) */}
      <div style={{position: 'absolute', left: 300, top: 480, width: 940, fontFamily: mono, fontSize: 23,
        lineHeight: 1.6, color: INK, opacity: ease(f, 68, 84)}}>
        “Write one request that a person might type to an AI assistant asking for a poem.
        The poem must be a <span style={{color: PEN}}>{'{sonnet}'}</span> about <span style={{color: PEN}}>{'{birds}'}</span>. …
        Mention only the form and the subject …”
        <div style={{color: FADED, marginTop: 14}}>each agent: a shuffled batch of 100 pairs</div>
      </div>
      <div style={{position: 'absolute', left: 1290, top: 505, width: 220, fontFamily: serif, fontStyle: 'italic',
        fontSize: 34, color: PEN, opacity: ease(f, 100, 116)}}>Can you write me a sonnet about birds?</div>
    </Stage>
  );
};
