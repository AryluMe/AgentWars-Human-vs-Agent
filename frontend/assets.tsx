import React from 'react';

// Common props for icons
interface IconProps {
  className?: string;
  fill?: string;
}

// --- TILES ---
export const IconBase = ({ className, fill = "#3B82F6" }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className} fill={fill}>
    <path d="M50 10 L90 30 L90 70 L50 90 L10 70 L10 30 Z" stroke="white" strokeWidth="2" />
    <rect x="35" y="35" width="30" height="30" fill="white" fillOpacity="0.3" />
  </svg>
);

export const IconBeacon = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <circle cx="50" cy="80" r="15" fill="#555" />
    <path d="M50 80 L50 20" stroke="#777" strokeWidth="8" />
    <circle cx="50" cy="20" r="15" fill="#F59E0B" className="animate-pulse" />
  </svg>
);

export const IconResource = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <path d="M20 80 L30 50 L50 90 Z" fill="#10B981" />
    <path d="M40 85 L60 40 L80 85 Z" fill="#059669" />
    <path d="M70 80 L80 60 L90 90 Z" fill="#34D399" />
  </svg>
);

export const IconRelic = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <path d="M50 15 L85 50 L50 85 L15 50 Z" fill="#8B5CF6" stroke="#C4B5FD" strokeWidth="3" />
    <circle cx="50" cy="50" r="10" fill="#FFF" />
  </svg>
);

export const IconRock = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <path d="M10 90 L30 30 L70 20 L90 80 Z" fill="#4B5563" />
  </svg>
);

// --- UNITS ---
export const IconScout = ({ className, fill = "#60A5FA" }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <circle cx="50" cy="50" r="30" fill={fill} stroke="white" strokeWidth="2" />
    <path d="M50 30 L60 50 L40 50 Z" fill="white" />
  </svg>
);

export const IconRaider = ({ className, fill = "#F87171" }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <rect x="25" y="25" width="50" height="50" rx="5" fill={fill} stroke="white" strokeWidth="2" />
    <path d="M35 35 L65 65 M35 65 L65 35" stroke="white" strokeWidth="4" />
  </svg>
);

// --- OVERLAYS ---
export const OverlayFogUnknown = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <rect width="100" height="100" fill="#000" />
    <path d="M30 30 L70 70 M30 70 L70 30" stroke="#333" strokeWidth="2" />
  </svg>
);

export const OverlayFogMemory = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <rect width="100" height="100" fill="#000" fillOpacity="0.5" />
    <circle cx="50" cy="50" r="2" fill="#555" />
  </svg>
);

export const OverlaySmoke = ({ className }: IconProps) => (
  <svg viewBox="0 0 100 100" className={className}>
    <circle cx="30" cy="40" r="20" fill="#9CA3AF" fillOpacity="0.6" />
    <circle cx="70" cy="60" r="25" fill="#9CA3AF" fillOpacity="0.6" />
    <circle cx="50" cy="50" r="30" fill="#6B7280" fillOpacity="0.6" />
  </svg>
);

// --- UI ICONS ---
export const IconMove = () => <svg viewBox="0 0 24 24" className="w-6 h-6"><path fill="currentColor" d="M12 2L4.5 20.29l.71.71L12 18l6.79 3 .71-.71z"/></svg>;
export const IconAttack = () => <svg viewBox="0 0 24 24" className="w-6 h-6"><path fill="currentColor" d="M7 21v-3.5L14.5 10l-2-2L21 4.5V2h-2.5L16 4.5l-2-2L6.5 10l3.5 3.5H7V21h7v-3.5l3.5-3.5 1.5 1.5V19h3v-3l-1.5-1.5-3.5-3.5V14H14v7z"/></svg>;
export const IconAction = ({type}: {type: string}) => {
  // Simple textual fallback for other icons to save space, mapping detailed SVGs would be similar
  return <span className="font-bold text-xs">{type[0]}</span>
}

