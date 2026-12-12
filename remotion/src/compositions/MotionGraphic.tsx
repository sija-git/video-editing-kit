import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {Anim, enter} from '../anim';
import {FONT, WHITE, src} from '../theme';

// Same spec format as tools/animate.py, so a spec renders with either engine.
export type Layer = {
  text?: string; png?: string; image?: string; video?: string;
  x?: number; y?: number; anchor?: 'center' | 'topleft';
  in?: number; out?: number; anim?: Anim;
  size?: number; color?: string; weight?: number; bg?: string; bg_opacity?: number; pad?: number; radius?: number;
  stroke?: number; stroke_color?: string; width?: number; scale?: number; align?: 'left' | 'center' | 'right';
  from?: number; to?: number; prefix?: string; suffix?: string; decimals?: number; count_dur?: number;
  highlight?: string; // words of `text` drawn yellow
};
export type MotionGraphicProps = {
  size?: [number, number]; fps?: number; duration: number; background?: string; layers: Layer[];
};

const hexA = (hex: string, a: number) => {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
};

export const LayerView: React.FC<{L: Layer; duration: number}> = ({L, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const inF = Math.round((L.in ?? 0) * fps);
  const outF = Math.round((L.out ?? duration + 1) * fps);
  if (frame < inF || frame >= outF) return null;
  const anim = L.anim ?? 'fade';
  const e = enter(anim, frame, fps, inF, outF);
  let body: React.ReactNode = null;
  if (L.text !== undefined || anim === 'count') {
    let text = L.text ?? '';
    if (anim === 'count') {
      const k = interpolate(frame - inF, [0, (L.count_dur ?? 0.8) * fps], [0, 1], {
        extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
      });
      const v = (L.from ?? 0) + ((L.to ?? 100) - (L.from ?? 0)) * k;
      text = `${L.prefix ?? ''}${v.toLocaleString('en-US', {minimumFractionDigits: L.decimals ?? 0, maximumFractionDigits: L.decimals ?? 0})}${L.suffix ?? ''}`;
    }
    if (anim === 'typewriter') {
      const n = Math.floor(interpolate(frame - inF, [0, Math.max(1, text.length * 1.2)], [0, text.length], {extrapolateRight: 'clamp'}));
      text = text.slice(0, n);
    }
    const hl = new Set((L.highlight ?? '').toLowerCase().split(',').map((s) => s.trim()).filter(Boolean));
    body = (
      <div style={{
        fontFamily: FONT, fontWeight: L.weight ?? 800, fontSize: L.size ?? 96, color: L.color ?? WHITE,
        lineHeight: 1.12, textAlign: L.align ?? 'center', whiteSpace: 'pre-wrap', width: L.width ?? 'max-content', maxWidth: 960,
        padding: L.pad ?? 0, borderRadius: L.radius ?? 24,
        background: L.bg ? hexA(L.bg, L.bg_opacity ?? 1) : undefined,
        WebkitTextStroke: L.stroke ? `${L.stroke}px ${L.stroke_color ?? '#000'}` : undefined,
        paintOrder: 'stroke fill', fontVariantNumeric: 'tabular-nums',
      }}>
        {hl.size
          ? text.split(/(\s+)/).map((w, i) => (
              <span key={i} style={{color: hl.has(w.toLowerCase().replace(/[.,!?]/g, '')) ? '#FFD400' : undefined}}>{w}</span>
            ))
          : text}
      </div>
    );
  } else if (L.video) {
    body = <OffthreadVideo src={src(L.video)} muted style={{width: L.width}} />;
  } else if (L.png || L.image) {
    body = <Img src={src((L.png ?? L.image)!)} style={{width: L.width, transform: L.scale ? `scale(${L.scale})` : undefined}} />;
  }
  const center = (L.anchor ?? 'center') === 'center';
  return (
    <div style={{
      position: 'absolute', left: L.x ?? 540, top: L.y ?? 960,
      transform: `${center ? 'translate(-50%,-50%) ' : ''}${e.transform}`,
      opacity: e.opacity, clipPath: e.clipPath, transformOrigin: 'center',
    }}>
      {body}
    </div>
  );
};

export const MotionGraphic: React.FC<MotionGraphicProps> = ({background, layers, duration}) => (
  <AbsoluteFill style={{background: background ?? 'transparent'}}>
    {layers.map((L, i) => <LayerView key={i} L={L} duration={duration} />)}
  </AbsoluteFill>
);
