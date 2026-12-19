import React from 'react';
import {Composition} from 'remotion';
import {Lesson, LessonProps} from './Composition';

export const Root: React.FC = () => (
  <Composition
    id="RsuSpeechLesson"
    component={Lesson}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={1800}
    defaultProps={{} as LessonProps}
    calculateMetadata={({props}) => ({durationInFrames: props.totalFrames, fps: props.fps})}
  />
);
