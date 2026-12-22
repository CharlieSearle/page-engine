import {Composition} from 'remotion';
import {Video, plan} from './Video';
import type {Props} from './types';

const empty: Props = {theme: {bg: '#0D0E12', fg: '#F4F4F0', accent: '#D4FF3A', muted: '#969CA8'}, seed: 1, scenes: []};
export const Root = () => (
  <Composition id="Explainer" component={Video} width={1080} height={1920} fps={30} durationInFrames={30}
    defaultProps={empty} calculateMetadata={({props}) => ({durationInFrames: Math.max(30, plan(props).total)})} />
);
