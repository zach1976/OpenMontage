import React from 'react';
import { Composition, registerRoot } from 'remotion';
import { ThaiShopShower } from './ThaiShopShower';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="ThaiShopShower"
    component={ThaiShopShower}
    durationInFrames={1235}
    fps={30}
    width={1080}
    height={1920}
  />
);

registerRoot(RemotionRoot);
