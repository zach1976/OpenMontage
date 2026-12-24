import React from "react";
import { Composition, registerRoot } from "remotion";
import { Pair } from "./Pair";
registerRoot(() => <Composition id="ThaiPair" component={Pair as any} fps={30} width={1080} height={1920} durationInFrames={30} defaultProps={{} as any} calculateMetadata={({ props }: any) => ({ durationInFrames: props.frames || 30 })} />);
