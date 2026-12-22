import React from 'react';
import {useStyle} from './theme';

export const Lock: React.FC<{open?: number; size?: number; color: string; hole: string}> = ({open = 0, size = 300, color, hole}) => (
  <svg width={size} height={size} viewBox="0 0 100 100"><g transform={`translate(0 ${-open * 14}) rotate(${open * -22} 72 46)`}><path d="M28 50V32a22 22 0 0 1 44 0v18" fill="none" stroke={color} strokeWidth="10" /></g>
    <rect x="16" y="46" width="68" height="48" rx="11" fill={color} /><circle cx="50" cy="66" r="7" fill={hole} /><rect x="47" y="68" width="6" height="14" rx="3" fill={hole} /></svg>
);
const P: Record<string, string> = {
  shield: 'M12 2l8 3v6c0 5-3.4 9-8 11-4.6-2-8-6-8-11V5zM8 12l3 3 5-6', chip: 'M7 7h10v10H7zM10 10h4v4h-4zM9 3v4M15 3v4M9 17v4M15 17v4M3 9h4M3 15h4M17 9h4M17 15h4',
  up: 'M3 17l6-6 4 4 8-9M15 6h6v6', down: 'M3 7l6 6 4-4 8 9M15 18h6v-6', coin: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M15 8.5a3 3 0 0 0-5.5 1.5V16M8 12.5h5M8 16.5h7.5',
  phone: 'M7 2h10a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1M11 18.5h2', warning: 'M12 3l10 18H2zM12 10v5M12 18v.1', clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 7v5l4 2',
  search: 'M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M15.5 15.5L21 21', bolt: 'M13 2L5 13h6l-1 9 9-12h-6z', chat: 'M4 4h16v12H10l-5 5v-5H4z', people: 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M2 21c0-4 3-7 7-7s7 3 7 7M16 3.5a4 4 0 0 1 0 7M18 14.5c2.5 1 4 3.3 4 6.5',
};
export const ICONS = ['lock', 'unlock', ...Object.keys(P)];
export const Icon: React.FC<{name: string; size: number; color: string; hole: string; draw?: number}> = ({name, size, color, hole, draw = 1}) => {
  if (name === 'lock' || name === 'unlock') return <Lock size={size} color={color} hole={hole} open={name === 'unlock' ? draw : 0} />;
  if (!P[name]) return null;
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round"><path d={P[name]} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - Math.min(1, draw)} /></svg>;
};
export const Tick: React.FC<{ok: boolean; size?: number}> = ({ok, size = 64}) => { const st = useStyle(); return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={ok ? st.acc : st.bad} strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" style={{flexShrink: 0}}><path d={ok ? 'M4 13l5 5L20 6' : 'M5 5l14 14M19 5L5 19'} /></svg>; };
