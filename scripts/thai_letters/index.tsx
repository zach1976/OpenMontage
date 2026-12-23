import React from "react";
import { Composition, registerRoot } from "remotion";
import { Film } from "./Film";
registerRoot(() => (
  <Composition id="ThaiLetter" component={Film as any} fps={30} width={1080} height={1920} durationInFrames={30}
    defaultProps={{} as any} calculateMetadata={({ props }: any) => ({ durationInFrames: props.frames || 30 })} />
));
