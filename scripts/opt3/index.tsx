import React from 'react'; import {Composition, registerRoot} from 'remotion'; import {Film} from './Film';
registerRoot(() => <Composition id="Opt3" component={Film as any} width={1080} height={1920} fps={30} durationInFrames={300} defaultProps={{} as any} calculateMetadata={({props}: any) => ({durationInFrames: props.frames})}/>);
