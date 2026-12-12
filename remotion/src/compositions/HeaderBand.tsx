import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {FONT, PANEL, WHITE, YELLOW} from '../theme';

// Persistent 2-line series header (STYLE.md): line 1 = topic, line 2 = current section.
export type HeaderBandProps = {
  line1: string;
  sections: {at: number; text: string}[]; // line 2 swaps at each `at` (seconds)
  y?: number; size?: number; line2Color?: string;
};

export const HeaderBand: React.FC<HeaderBandProps> = ({line1, sections, y = 200, size = 60, line2Color = YELLOW}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const idx = sections.reduce((acc, s, i) => (t >= s.at ? i : acc), -1);
  const cur = idx >= 0 ? sections[idx] : null;
  const since = cur ? frame - Math.round(cur.at * fps) : 99;
  const k = interpolate(since, [0, 8], [0, 1], {extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', top: y, left: 0, right: 0, display: 'flex', justifyContent: 'center'}}>
        <div style={{background: PANEL, borderRadius: 32, padding: '22px 44px', textAlign: 'center', maxWidth: 1000,
          fontFamily: FONT, fontWeight: 800, lineHeight: 1.15}}>
          <div style={{color: WHITE, fontSize: size}}>{line1}</div>
          {cur && (
            <div style={{color: line2Color, fontSize: size * 0.72, opacity: k, transform: `translateY(${(1 - k) * 14}px)`}}>
              {cur.text}
            </div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};
