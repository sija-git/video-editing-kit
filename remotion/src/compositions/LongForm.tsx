import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import {FONT, PANEL, WHITE, YELLOW, src} from '../theme';

// Long-form YouTube pieces (16:9). All take `duration` and render on transparent unless a
// background is given, so they can be overlaid in Descript or used in the Reel assembly.

/** Name/title lower third, slides in from the left, out at the end. */
export type LowerThirdProps = {name: string; title?: string; duration?: number; x?: number; y?: number};
export const LowerThird: React.FC<LowerThirdProps> = ({name, title, x = 96, y}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames, height} = useVideoConfig();
  const inK = spring({frame, fps, config: {damping: 16, stiffness: 160}});
  const outK = interpolate(frame, [durationInFrames - 10, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const k = Math.min(inK, outK);
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: x, top: y ?? height * 0.72, fontFamily: FONT, transform: `translateX(${(k - 1) * 120}px)`, opacity: k}}>
        <div style={{display: 'flex', alignItems: 'stretch', gap: 0}}>
          <div style={{width: 10, background: YELLOW, borderRadius: 4}} />
          <div style={{background: PANEL, padding: '18px 30px', borderRadius: '0 18px 18px 0'}}>
            <div style={{color: WHITE, fontWeight: 800, fontSize: 52, lineHeight: 1.1}}>{name}</div>
            {title && <div style={{color: YELLOW, fontWeight: 700, fontSize: 32, marginTop: 4}}>{title}</div>}
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** Chapter card: big number + title, wipes in, 1.5-2 s. */
export type ChapterCardProps = {number: number; title: string; duration?: number; background?: string};
export const ChapterCard: React.FC<ChapterCardProps> = ({number, title, background}) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const k = interpolate(frame, [0, 0.4 * fps], [0, 1], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const out = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{background: background ?? 'rgba(0,0,0,0.78)', opacity: out, justifyContent: 'center', alignItems: 'center', fontFamily: FONT}}>
      <div style={{clipPath: `inset(0 ${(1 - k) * 100}% 0 0)`, textAlign: 'center'}}>
        <div style={{color: YELLOW, fontWeight: 800, fontSize: 64, letterSpacing: 4}}>{String(number).padStart(2, '0')}</div>
        <div style={{color: WHITE, fontWeight: 800, fontSize: 110, lineHeight: 1.05, maxWidth: 1500}}>{title}</div>
      </div>
    </AbsoluteFill>
  );
};

/** End screen (last 20 s): background video/image dimmed, "watch next" text, and empty
 * slots where YouTube's end-screen elements go (2 videos right, subscribe left). */
export type EndScreenProps = {line?: string; background?: string; duration?: number; showSlots?: boolean};
export const EndScreen: React.FC<EndScreenProps> = ({line = 'Watch this next', background, showSlots = false}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const k = spring({frame, fps, config: {damping: 18}});
  const slot: React.CSSProperties = {position: 'absolute', border: showSlots ? `4px dashed ${YELLOW}` : undefined, borderRadius: 16};
  return (
    <AbsoluteFill style={{fontFamily: FONT}}>
      {background && <Img src={src(background)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'blur(18px) brightness(0.4)'}} />}
      {!background && <AbsoluteFill style={{background: 'rgba(0,0,0,0.7)'}} />}
      <div style={{position: 'absolute', left: 120, top: 150, color: WHITE, fontWeight: 800, fontSize: 84, opacity: k, transform: `translateY(${(1 - k) * 40}px)`}}>{line}</div>
      {/* YouTube end-screen element areas (approx.): two videos on the right, subscribe bottom-left */}
      <div style={{...slot, left: 1010, top: 300, width: 790, height: 444}} />
      <div style={{...slot, left: 1010, top: 780, width: 520, height: 230, display: 'none'}} />
      <div style={{...slot, left: 220, top: 560, width: 260, height: 260, borderRadius: 130}} />
    </AbsoluteFill>
  );
};

/** YouTube thumbnail 1280x720, render as a still. Face image on one side, 2-3 huge words. */
export type ThumbnailProps = {image: string; words: string; accent?: string; side?: 'left' | 'right'; duration?: number};
export const Thumbnail: React.FC<ThumbnailProps> = ({image, words, accent = '', side = 'left'}) => {
  const acc = new Set(accent.toLowerCase().split(',').map((s) => s.trim()).filter(Boolean));
  const lines = words.split('|');
  // fit the longest line into ~58% of the width (Manrope ExtraBold ~0.58 em per character)
  const longest = Math.max(...lines.map((l) => l.length));
  const fontSize = Math.min(150, Math.round((1280 * 0.58) / (longest * 0.58)));
  const grad = side === 'left' ? 'linear-gradient(90deg, rgba(0,0,0,.92) 0%, rgba(0,0,0,.7) 40%, rgba(0,0,0,0) 70%)'
    : 'linear-gradient(270deg, rgba(0,0,0,.92) 0%, rgba(0,0,0,.7) 40%, rgba(0,0,0,0) 70%)';
  return (
    <AbsoluteFill style={{background: '#000', fontFamily: FONT}}>
      <Img src={src(image)} style={{width: '100%', height: '100%', objectFit: 'cover', filter: 'contrast(1.12) saturate(1.15)'}} />
      <AbsoluteFill style={{background: grad}} />
      <div style={{position: 'absolute', top: 0, bottom: 0, [side]: 60, width: '55%', display: 'flex', flexDirection: 'column',
        justifyContent: 'center', textAlign: side, alignItems: side === 'left' ? 'flex-start' : 'flex-end'}}>
        {lines.map((line, i) => (
          <div key={i} style={{fontWeight: 800, fontSize, lineHeight: 1.0, whiteSpace: 'nowrap', color: WHITE, WebkitTextStroke: '6px #000', paintOrder: 'stroke fill'}}>
            {line.split(' ').map((w, j) => <span key={j} style={{color: acc.has(w.toLowerCase().replace(/[.,!?]/g, '')) ? YELLOW : undefined}}>{w} </span>)}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
