// Shared pieces of the paper-and-red-pen style.
import React from 'react';
import {AbsoluteFill, useCurrentFrame, interpolate, Easing} from 'remotion';
import {loadFont as garamond} from '@remotion/google-fonts/EBGaramond';
import {loadFont as plex} from '@remotion/google-fonts/IBMPlexMono';
import {loadFont as caveat} from '@remotion/google-fonts/Caveat';

export const serif = garamond().fontFamily, mono = plex().fontFamily, hand = caveat().fontFamily;
export const INK = '#26221d', PEN = '#c3281c', PAPER = '#fbf7ee', FADED = '#8a8175';
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};
export const ease = (f, a, b, e = Easing.inOut(Easing.cubic)) => interpolate(f, [a, b], [0, 1], {...clamp, easing: e});

// A pen stroke that draws itself from frame a to b. Use inside an <svg>.
export const Stroke = ({d, a, b, w = 6, color = PEN}) => {
  const f = useCurrentFrame();
  if (f < a) return null;
  return <path d={d} pathLength={1} fill="none" stroke={color} strokeWidth={w} strokeLinecap="round"
    strokeLinejoin="round" strokeDasharray="1 1" opacity={0.9}
    strokeDashoffset={1 - ease(f, a, b, Easing.bezier(0.5, 0, 0.3, 1))} />;
};

// Handwriting that appears left to right.
export const Note = ({a, x, y, size = 60, rot = -4, children}) => {
  const f = useCurrentFrame();
  return <div style={{position: 'absolute', left: x, top: y, whiteSpace: 'nowrap', fontFamily: hand, fontSize: size,
    color: PEN, padding: '0 12px', transform: `rotate(${rot}deg)`,
    clipPath: `inset(-30% ${110 - ease(f, a, a + 18) * 125}% -30% 0)`}}>{children}</div>;
};

// The desk itself. It lives in camera space, so it moves with every push-in and whip.
const Surface = () => (
  <svg width="2720" height="1680" style={{position: 'absolute', left: -400, top: -300}}>
    <filter id="wood" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.0025 0.09" numOctaves="4" seed="11" />
      <feColorMatrix values="0 0 0 0 0.30  0 0 0 0 0.19  0 0 0 0 0.09  1.6 0 0 0 -0.55" />
    </filter>
    <rect width="100%" height="100%" filter="url(#wood)" opacity="0.55" />
    <g transform="translate(400 300)" fill="none" strokeLinecap="round">
      {/* coffee ring */}
      <circle cx="1815" cy="75" r="112" stroke="#6b4423" strokeWidth="11" opacity="0.28" />
      <path d="M1722 128 A 108 108 0 0 1 1760 -20" stroke="#6b4423" strokeWidth="5" opacity="0.3" />
      {/* the red pen */}
      <g transform="translate(1180 1030) rotate(-4)">
        <path d="M8 14 H 470" stroke="#0003" strokeWidth="30" />
        <path d="M0 0 H 460" stroke={PEN} strokeWidth="30" />
        <path d="M335 0 H 460" stroke="#8f1d14" strokeWidth="36" />
        <path d="M360 -22 H 440" stroke="#c9c4ba" strokeWidth="7" />
        <path d="M-18 0 L -52 0" stroke="#c9c4ba" strokeWidth="14" />
        <path d="M-56 0 L -68 0" stroke={INK} strokeWidth="5" />
      </g>
      {/* paperclip */}
      <path transform="translate(60 960) rotate(28)" stroke="#7d7a74" strokeWidth="7"
        d="M20 20 V 120 a 22 22 0 0 0 44 0 V 8 a 32 32 0 0 0 -64 0 V 112" />
    </g>
  </svg>
);

// Late-afternoon light through a window, creeping across the desk.
const WindowLight = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{mixBlendMode: 'soft-light', pointerEvents: 'none'}}>
      {[0, 1, 2].map((i) => <div key={i} style={{position: 'absolute', top: -500, left: 150 + i * 430 + f * 1.1,
        width: 270, height: 2100, transform: 'rotate(28deg)', background: '#fff3cf', filter: 'blur(28px)'}} />)}
    </AbsoluteFill>
  );
};

// Desk, camera and grain. keys: [frame, focus x, focus y, zoom].
export const Stage = ({keys, label, children}) => {
  const f = useCurrentFrame();
  const cam = (n) => interpolate(f, keys.map((k) => k[0]), keys.map((k) => k[n]),
    {...clamp, easing: Easing.inOut(Easing.cubic)});
  const z = cam(3);
  return (
    <AbsoluteFill style={{background: '#b9a98f', overflow: 'hidden'}}>
      <div style={{position: 'absolute', width: 1920, height: 1080, transformOrigin: '0 0',
        transform: `translate(${960 - cam(1) * z}px, ${540 - cam(2) * z}px) scale(${z})`}}><Surface />
        <div style={{position: 'absolute', width: 1920, height: 1080}}><WindowLight /></div>
        {children}</div>
      <svg width="1920" height="1080" style={{position: 'absolute', mixBlendMode: 'multiply', opacity: 0.22}}>
        <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="3" seed="4" />
          <feColorMatrix type="saturate" values="0" /></filter>
        <rect width="100%" height="100%" filter="url(#grain)" />
      </svg>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 40% 35%, #0000 45%, #0004)'}} />
      {label && <div style={{position: 'absolute', right: 30, bottom: 22, fontFamily: mono, fontSize: 20,
        color: '#3d362c'}}>{label}</div>}
    </AbsoluteFill>
  );
};

export const paper = (x, y, w, h, rot) => ({position: 'absolute', left: x, top: y, width: w, height: h,
  transform: `rotate(${rot}deg)`, background: PAPER, boxShadow: '0 2px 3px #0003, 0 22px 40px -12px #0005'});
