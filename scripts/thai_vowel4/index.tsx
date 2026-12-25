import React from "react";
import { Composition, registerRoot } from "remotion";
import { Vowel4 } from "./Vowel4";
registerRoot(() => <Composition id="V4" component={Vowel4 as any} fps={30} width={1080} height={1920} durationInFrames={30} defaultProps={{} as any} calculateMetadata={({ props }: any) => ({ durationInFrames: props.frames || 30 })} />);
