import React from 'react';
import {AbsoluteFill, Img, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {FONT, YELLOW, src} from '../theme';

// Screenshot -> highlight sweeps across the line -> push in until the line fills the width.
export type ProofZoomProps = {
  image: string; imageWidth: number; imageHeight: number;
  box: [number, number, number, number]; // x, y, w, h in screenshot pixels
  style?: 'marker' | 'box' | 'underline';
  source?: string; hold?: number; zoom?: number; duration?: number;
};

export const ProofZoom: React.FC<ProofZoomProps> = ({image, imageWidth, imageHeight, box, style = 'marker', source, hold = 0.6, zoom}) => {
  const frame = useCurrentFrame();
  const {fps, width, height, durationInFrames} = useVideoConfig();
  const ease = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const, easing: Easing.inOut(Easing.cubic)};
  const draw = interpolate(frame, [hold * 0.5 * fps, (hold * 0.5 + 0.5) * fps], [0, 1], ease);
  const zp = interpolate(frame, [hold * fps, durationInFrames - 0.4 * fps], [0, 1], ease);
  const fit = (width * 0.92) / imageWidth;
  const zmax = Math.max(1, Math.min(zoom ?? 2.4, (width * 0.85) / (box[2] * fit)));
  const s = fit * (1 + (zmax - 1) * zp);
  const [bx, by, bw, bh] = box;
  const cx = imageWidth / 2 + (bx + bw / 2 - imageWidth / 2) * zp;
  const cy = imageHeight / 2 + (by + bh / 2 - imageHeight / 2) * zp;
  const left = width / 2 - cx * s;
  const top = height * 0.45 - cy * s;
  const pad = 8;
  return (
    <AbsoluteFill style={{background: '#0c0c0c', overflow: 'hidden'}}>
      <Img src={src(image)} style={{position: 'absolute', width: '100%', height: '100%', objectFit: 'cover', filter: 'blur(30px) brightness(0.45)'}} />
      <div style={{position: 'absolute', left, top, width: imageWidth * s, height: imageHeight * s,
        borderRadius: 18 * s, overflow: 'hidden', boxShadow: '0 20px 60px rgba(0,0,0,0.6)'}}>
        <Img src={src(image)} style={{width: '100%', height: '100%'}} />
        <div style={{position: 'absolute', inset: 0, background: 'rgba(0,0,0,0.43)', opacity: draw,
          clipPath: `polygon(0 0,100% 0,100% 100%,0 100%,0 ${(by - pad) * s}px,${(bx - pad) * s}px ${(by - pad) * s}px,${(bx - pad) * s}px ${(by + bh + pad) * s}px,${(bx + bw + pad) * s}px ${(by + bh + pad) * s}px,${(bx + bw + pad) * s}px ${(by - pad) * s}px,0 ${(by - pad) * s}px)`}} />
        {style === 'marker' && <div style={{position: 'absolute', left: (bx - 6) * s, top: (by - 2) * s, height: (bh + 4) * s,
          width: (bw + 12) * s * draw, background: YELLOW, opacity: 0.42, mixBlendMode: 'multiply'}} />}
        {style === 'underline' && <div style={{position: 'absolute', left: (bx - 4) * s, top: (by + bh + 1) * s,
          height: Math.max(5, bh / 7) * s, width: (bw + 8) * s * draw, background: YELLOW}} />}
        {style === 'box' && <div style={{position: 'absolute', left: (bx - 10) * s, top: (by - 8) * s, width: (bw + 20) * s,
          height: (bh + 16) * s, border: `${Math.max(4, bh / 8) * s}px solid ${YELLOW}`, borderRadius: 10 * s, opacity: draw}} />}
      </div>
      {source && (
        <div style={{position: 'absolute', top: height * 0.8, width: '100%', display: 'flex', justifyContent: 'center'}}>
          <div style={{background: '#000', color: '#fff', fontFamily: FONT, fontWeight: 700, fontSize: 34, padding: '12px 24px', borderRadius: 26}}>{source}</div>
        </div>
      )}
    </AbsoluteFill>
  );
};
