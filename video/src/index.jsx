import React from 'react';
import {registerRoot, Composition} from 'remotion';
import {Film, SCENES} from './Film';

registerRoot(() => (
  <Composition id="Film" component={Film} width={1920} height={1080} fps={30}
    durationInFrames={SCENES.reduce((n, [, frames]) => n + frames, 0)} />
));
