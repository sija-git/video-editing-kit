import React from 'react';
import {CalculateMetadataFunction, Composition} from 'remotion';
import {W, H} from './theme';
import {MotionGraphic, MotionGraphicProps} from './compositions/MotionGraphic';
import {Captions, CaptionsProps} from './compositions/Captions';
import {HeaderBand, HeaderBandProps} from './compositions/HeaderBand';
import {ProofZoom, ProofZoomProps} from './compositions/ProofZoom';
import {ListReveal, ListRevealProps} from './compositions/ListReveal';
import {Reel, ReelProps} from './compositions/Reel';
import {LowerThird, LowerThirdProps, ChapterCard, ChapterCardProps, EndScreen, EndScreenProps, Thumbnail, ThumbnailProps} from './compositions/LongForm';

const FPS = 30;
type Sized = {duration?: number; format?: 'reel' | 'short' | 'long'; size?: [number, number]; fps?: number};
const SIZES = {reel: [1080, 1920], short: [1080, 1920], long: [1920, 1080]} as const;
// Every composition takes `duration` (seconds); `format` (reel/short/long) or `size` [w,h]
// sets the frame, `fps` the frame rate. Length and size follow the props.
const byDuration = <T extends Record<string, unknown>>(fallback: number): CalculateMetadataFunction<T> =>
  ({props, defaultProps}) => {
    const p = props as Sized;
    const [width, height] = p.size ?? (p.format ? SIZES[p.format] : [(defaultProps as Sized).size?.[0] ?? W, (defaultProps as Sized).size?.[1] ?? H]);
    const fps = p.fps ?? FPS;
    return {durationInFrames: Math.max(1, Math.round((p.duration ?? fallback) * fps)), width, height, fps};
  };

const demoWords = 'All you need is three things and less than $250. One, you need a plan.'
  .split(' ').map((w, i) => ({start: i * 0.32, end: i * 0.32 + 0.28, word: w}));

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="MotionGraphic" component={MotionGraphic as React.FC<MotionGraphicProps>} width={W} height={H} fps={FPS}
      durationInFrames={90} calculateMetadata={byDuration<MotionGraphicProps>(3)}
      defaultProps={{duration: 3, background: '#000000', layers: [
        {text: 'Your headline', size: 80, bg: '#000000', bg_opacity: 0.6, pad: 28, x: 540, y: 360, anim: 'pop'},
        {text: '$250', size: 220, color: '#FFD400', x: 540, y: 900, in: 0.3, anim: 'count', from: 0, to: 250, prefix: '$'},
        {text: 'per month', size: 72, x: 540, y: 1080, in: 0.9, anim: 'slide_up'},
      ]}} />
    <Composition id="Captions" component={Captions as React.FC<CaptionsProps>} width={W} height={H} fps={FPS}
      durationInFrames={150} calculateMetadata={byDuration<CaptionsProps>(5)}
      defaultProps={{duration: 5, words: demoWords, keywords: ['$250'], style: {}}} />
    <Composition id="HeaderBand" component={HeaderBand as React.FC<HeaderBandProps & {duration?: number}>} width={W} height={H} fps={FPS}
      durationInFrames={120} calculateMetadata={byDuration<HeaderBandProps & {duration?: number}>(4)}
      defaultProps={{duration: 4, line1: 'Series title', sections: [{at: 0, text: '3 tips'}, {at: 2, text: '1. First tip'}]}} />
    <Composition id="ProofZoom" component={ProofZoom as React.FC<ProofZoomProps>} width={W} height={H} fps={FPS}
      durationInFrames={75} calculateMetadata={byDuration<ProofZoomProps>(2.5)}
      defaultProps={{duration: 2.5, image: 'demo/shot.png', imageWidth: 1440, imageHeight: 2200, box: [120, 820, 600, 40], source: 'example.com, 2026'}} />
    <Composition id="ListReveal" component={ListReveal as React.FC<ListRevealProps>} width={W} height={H} fps={FPS}
      durationInFrames={120} calculateMetadata={byDuration<ListRevealProps>(4)}
      defaultProps={{duration: 4, title: '3 tools', background: '#000000', items: [
        {at: 0.3, label: 'Tool A', detail: 'first step'}, {at: 1.2, label: 'Tool B', detail: 'second step'}, {at: 2.1, label: 'Tool C', detail: 'third step'}]}} />
    <Composition id="Reel" component={Reel as React.FC<ReelProps>} width={W} height={H} fps={FPS}
      durationInFrames={300} calculateMetadata={byDuration<ReelProps>(10)}
      defaultProps={{duration: 10, base: {src: 'demo/cut.mp4'}}} />
    <Composition id="LowerThird" component={LowerThird as React.FC<LowerThirdProps>} width={1920} height={1080} fps={FPS}
      durationInFrames={120} calculateMetadata={byDuration<LowerThirdProps & Sized>(4)}
      defaultProps={{duration: 4, size: [1920, 1080], name: 'Your Name', title: 'What you do'} as LowerThirdProps} />
    <Composition id="ChapterCard" component={ChapterCard as React.FC<ChapterCardProps>} width={1920} height={1080} fps={FPS}
      durationInFrames={54} calculateMetadata={byDuration<ChapterCardProps & Sized>(1.8)}
      defaultProps={{duration: 1.8, size: [1920, 1080], number: 2, title: 'Chapter title'} as ChapterCardProps} />
    <Composition id="EndScreen" component={EndScreen as React.FC<EndScreenProps>} width={1920} height={1080} fps={FPS}
      durationInFrames={600} calculateMetadata={byDuration<EndScreenProps & Sized>(20)}
      defaultProps={{duration: 20, size: [1920, 1080], line: 'Watch this next', showSlots: true} as EndScreenProps} />
    <Composition id="Thumbnail" component={Thumbnail as React.FC<ThumbnailProps>} width={1280} height={720} fps={FPS}
      durationInFrames={1} calculateMetadata={byDuration<ThumbnailProps & Sized>(1 / FPS)}
      defaultProps={{size: [1280, 720], image: 'demo/shot.png', words: 'I tried this|for 30 days', accent: '30'} as ThumbnailProps} />
  </>
);
