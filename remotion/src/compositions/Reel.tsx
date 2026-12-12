import React from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, Sequence, useCurrentFrame, useVideoConfig, interpolate, spring} from 'remotion';
import {src} from '../theme';
import {Captions, CaptionsProps} from './Captions';
import {HeaderBand, HeaderBandProps} from './HeaderBand';
import {MotionGraphic, MotionGraphicProps} from './MotionGraphic';
import {ProofZoom, ProofZoomProps} from './ProofZoom';
import {ListReveal, ListRevealProps} from './ListReveal';
import {LowerThird, LowerThirdProps, ChapterCard, ChapterCardProps, EndScreen, EndScreenProps} from './LongForm';

// Code-first assembly of a whole reel (alternative to assembling in Descript):
// base cut (from tools/render.py) + header + captions + B-roll/graphics + SFX/music.
export type Overlay = {
  start: number; end: number;
  kind: 'image' | 'video' | 'mg' | 'proof' | 'list' | 'lower' | 'chapter';
  src?: string;                         // image/video
  layout?: 'full' | 'top' | 'side' | 'card' | 'pip';  // top = 9:16 split, side = 16:9 split
  enter?: 'cut' | 'pop' | 'slide';
  trimBefore?: number;                  // seconds into a video overlay
  mg?: MotionGraphicProps; proof?: ProofZoomProps; list?: ListRevealProps;
  lower?: LowerThirdProps; chapter?: ChapterCardProps;
};
export type AudioClip = {src: string; start: number; volume?: number; fadeIn?: number; fadeOut?: number; trimBefore?: number; end?: number};
export type ReelProps = {
  duration: number;
  base: {src: string; volume?: number; trimBefore?: number};
  header?: HeaderBandProps;
  captions?: CaptionsProps;
  overlays?: Overlay[];
  audio?: AudioClip[];                  // SFX + music
  endDip?: number;                      // seconds of dip to black at the very end
  endScreen?: EndScreenProps & {start: number}; // long-form: last ~20 s
  format?: 'reel' | 'short' | 'long'; size?: [number, number]; fps?: number;
};

const OverlayBody: React.FC<{o: Overlay}> = ({o}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const enter = o.enter ?? 'pop';
  const s = enter === 'cut' ? 1 : spring({frame, fps, config: {damping: 14, stiffness: 200, mass: 0.6}});
  const outK = interpolate(frame, [durationInFrames - 4, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const transform = enter === 'slide' ? `translateY(${(1 - s) * 120}px)` : enter === 'pop' ? `scale(${0.9 + 0.1 * s})` : undefined;
  let inner: React.ReactNode = null;
  if (o.kind === 'image' && o.src) inner = <Img src={src(o.src)} style={{width: '100%', height: '100%', objectFit: o.layout === 'card' ? 'contain' : 'cover'}} />;
  if (o.kind === 'video' && o.src) inner = <OffthreadVideo src={src(o.src)} muted trimBefore={Math.round((o.trimBefore ?? 0) * fps)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />;
  if (o.kind === 'mg' && o.mg) inner = <MotionGraphic {...o.mg} />;
  if (o.kind === 'proof' && o.proof) inner = <ProofZoom {...o.proof} />;
  if (o.kind === 'list' && o.list) inner = <ListReveal {...o.list} />;
  if (o.kind === 'lower' && o.lower) inner = <LowerThird {...o.lower} />;
  if (o.kind === 'chapter' && o.chapter) inner = <ChapterCard {...o.chapter} />;
  const box: React.CSSProperties =
    o.layout === 'top' ? {top: 0, left: 0, width: '100%', height: '50%'} :
    o.layout === 'side' ? {top: 0, left: 0, width: '66%', height: '100%'} :
    o.layout === 'card' ? {top: '22%', left: '7%', width: '86%', height: '46%', borderRadius: 36, overflow: 'hidden', boxShadow: '0 24px 70px rgba(0,0,0,.55)'} :
    o.layout === 'pip' ? {top: 0, left: 0, width: '100%', height: '100%'} :
    {top: 0, left: 0, width: '100%', height: '100%'};
  return <div style={{position: 'absolute', overflow: 'hidden', ...box, transform, opacity: Math.min(1, outK * (enter === 'cut' ? 1 : s * 1.5))}}>{inner}</div>;
};

export const Reel: React.FC<ReelProps> = ({base, header, captions, overlays = [], audio = [], endDip = 0.4, endScreen}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, height, width} = useVideoConfig();
  const t = frame / fps;
  const wide = width > height;
  const active = overlays.filter((o) => t >= o.start && t < o.end);
  const split = active.some((o) => o.layout === 'top');
  const side = active.some((o) => o.layout === 'side');
  const pip = active.some((o) => o.layout === 'pip');
  const faceStyle: React.CSSProperties = split
    ? {top: '50%', height: '50%', left: 0, width: '100%', objectFit: 'cover', objectPosition: 'center 35%'}
    : side
      ? {top: 0, left: '66%', width: '34%', height: '100%', objectFit: 'cover', objectPosition: '50% 30%'}
      : pip
        ? (wide
          ? {top: '62%', left: '76%', width: '20%', height: '30%', objectFit: 'cover', borderRadius: 28, zIndex: 2, boxShadow: '0 12px 40px rgba(0,0,0,.6)'}
          : {top: '56%', left: '6%', width: '34%', height: '22%', objectFit: 'cover', borderRadius: 32, zIndex: 2, boxShadow: '0 12px 40px rgba(0,0,0,.6)'})
        : {top: 0, left: 0, width: '100%', height: '100%', objectFit: 'cover'};
  const dip = interpolate(frame, [durationInFrames - endDip * fps, durationInFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <OffthreadVideo src={src(base.src)} volume={base.volume ?? 1} trimBefore={Math.round((base.trimBefore ?? 0) * fps)}
        style={{position: 'absolute', ...faceStyle}} />
      {overlays.map((o, i) => (
        <Sequence key={i} from={Math.round(o.start * fps)} durationInFrames={Math.max(1, Math.round((o.end - o.start) * fps))}>
          <OverlayBody o={o} />
        </Sequence>
      ))}
      {header && <HeaderBand {...header} />}
      {endScreen && (
        <Sequence from={Math.round(endScreen.start * fps)}>
          <EndScreen {...endScreen} />
        </Sequence>
      )}
      {captions && <Captions {...captions} style={{...captions.style, y: split ? height * 0.5 : captions.style?.y ?? (wide ? height * 0.84 : undefined)}} />}
      {audio.map((a, i) => {
        const from = Math.round(a.start * fps);
        const len = Math.round(((a.end ?? durationInFrames / fps) - a.start) * fps);
        return (
          <Sequence key={`a${i}`} from={from} durationInFrames={Math.max(1, len)}>
            <Audio src={src(a.src)} trimBefore={Math.round((a.trimBefore ?? 0) * fps)}
              volume={(f) => {
                const v = a.volume ?? 1;
                const fi = a.fadeIn ? interpolate(f, [0, a.fadeIn * fps], [0, 1], {extrapolateRight: 'clamp'}) : 1;
                const fo = a.fadeOut ? interpolate(f, [len - a.fadeOut * fps, len], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
                return v * fi * fo;
              }} />
          </Sequence>
        );
      })}
      <AbsoluteFill style={{background: '#000', opacity: dip}} />
    </AbsoluteFill>
  );
};
