import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

interface VisualProps {
  visual: string;
  accent: string;
  secondary: string;
  durationFrames: number;
}

export const SceneVisual: React.FC<VisualProps> = ({ visual, accent, secondary, durationFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 110 } });

  const renderInner = () => {
    switch (visual) {
      case "ai_brain": {
        const layers = [
          [120, 210, 300],
          [85, 165, 255, 335],
          [120, 210, 300],
        ];
        const xs = [110, 260, 410];
        return (
          <g>
            {layers.slice(0, -1).map((layer, li) =>
              layer.map((y1, i) =>
                layers[li + 1].map((y2, j) => {
                  const p = (t * 0.9 + i * 0.23 + j * 0.17 + li * 0.4) % 1;
                  const px = xs[li] + (xs[li + 1] - xs[li]) * p;
                  const py = y1 + (y2 - y1) * p;
                  return (
                    <g key={`e-${li}-${i}-${j}`}>
                      <line x1={xs[li]} y1={y1} x2={xs[li + 1]} y2={y2} stroke={accent} strokeOpacity={0.28} strokeWidth={2.5} />
                      <circle cx={px} cy={py} r={4.5} fill={secondary} opacity={0.9} />
                    </g>
                  );
                })
              )
            )}
            {layers.map((layer, li) =>
              layer.map((ny, i) => (
                <g key={`n-${li}-${i}`}>
                  <circle cx={xs[li]} cy={ny} r={22} fill={accent} fillOpacity={0.14} />
                  <circle cx={xs[li]} cy={ny} r={14} fill="#0B1220" stroke={accent} strokeWidth={3.5} />
                  <circle cx={xs[li]} cy={ny} r={5} fill={secondary} />
                </g>
              ))
            )}
          </g>
        );
      }

      case "compute_chips":
      case "blocks": {
        const pulse = 1 + Math.sin(t * 4) * 0.06;
        const dirs = [0, 90, 180, 270];
        return (
          <g transform={`translate(260, 210)`}>
            {dirs.map((deg, di) =>
              [-36, 0, 36].map((off, oi) => {
                const rad = (deg * Math.PI) / 180;
                const x1 = Math.cos(rad) * 86 - Math.sin(rad) * off;
                const y1 = Math.sin(rad) * 86 + Math.cos(rad) * off;
                const x2 = Math.cos(rad) * 165 - Math.sin(rad) * off;
                const y2 = Math.sin(rad) * 165 + Math.cos(rad) * off;
                const p = (t * 1.4 + di * 0.25 + oi * 0.15) % 1;
                return (
                  <g key={`t-${di}-${oi}`}>
                    <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={accent} strokeOpacity={0.45} strokeWidth={3.5} strokeLinecap="round" />
                    <circle cx={x1 + (x2 - x1) * p} cy={y1 + (y2 - y1) * p} r={4.5} fill={secondary} />
                  </g>
                );
              })
            )}
            <rect x={-86} y={-86} width={172} height={172} rx={22} fill="#0A121E" stroke={accent} strokeWidth={4} />
            <rect
              x={-48 * pulse}
              y={-48 * pulse}
              width={96 * pulse}
              height={96 * pulse}
              rx={12}
              fill={accent}
              fillOpacity={0.18}
              stroke={secondary}
              strokeWidth={3}
            />
            <text x={0} y={8} textAnchor="middle" fill="#F8FAFC" fontSize={24} fontWeight={800} letterSpacing={2}>
              AI CORE
            </text>
          </g>
        );
      }

      case "data_network":
      case "transport": {
        const nodes = Array.from({ length: 6 }, (_, i) => {
          const a = (i * Math.PI) / 3 + t * 0.2;
          return { x: 260 + Math.cos(a) * 155, y: 210 + Math.sin(a) * 125 };
        });
        return (
          <g>
            {nodes.map((n, i) => {
              const p = (t * 1.1 + i * 0.18) % 1;
              return (
                <g key={`net-${i}`}>
                  <line x1={260} y1={210} x2={n.x} y2={n.y} stroke={accent} strokeOpacity={0.4} strokeWidth={3} />
                  <circle cx={260 + (n.x - 260) * p} cy={210 + (n.y - 210) * p} r={5.5} fill={secondary} />
                  <circle cx={n.x} cy={n.y} r={18} fill="#0B1320" stroke={accent} strokeWidth={3.5} />
                </g>
              );
            })}
            <circle cx={260} cy={210} r={42} fill={accent} fillOpacity={0.18} />
            <circle cx={260} cy={210} r={28} fill={accent} stroke="#F8FAFC" strokeWidth={3} />
          </g>
        );
      }

      case "growth_chart":
      case "facts": {
        const bars = [0.3, 0.45, 0.62, 0.78, 0.96];
        const grow = interpolate(frame, [0, 32], [0, 1], { extrapolateRight: "clamp" });
        const pts = bars.map((b, i) => {
          const x = 110 + i * 75;
          const h = b * 220 * grow;
          return { x, y: 330 - h, h };
        });
        return (
          <g>
            <line x1={70} y1={332} x2={450} y2={332} stroke="rgba(255,255,255,0.22)" strokeWidth={3} />
            {pts.map((pt, i) => (
              <rect
                key={`b-${i}`}
                x={pt.x - 20}
                y={pt.y}
                width={40}
                height={pt.h}
                rx={8}
                fill={i === pts.length - 1 ? secondary : accent}
                fillOpacity={0.88}
              />
            ))}
            <polyline
              points={pts.map((p) => `${p.x},${p.y - 16}`).join(" ")}
              fill="none"
              stroke="#F8FAFC"
              strokeWidth={4}
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {pts.map((p, i) => (
              <circle key={`dot-${i}`} cx={p.x} cy={p.y - 16} r={6.5} fill={secondary} stroke="#0B1220" strokeWidth={2} />
            ))}
          </g>
        );
      }

      case "world_map":
      case "india_map": {
        const hubs = [
          { x: 110, y: 155, label: "US" },
          { x: 235, y: 125, label: "EU" },
          { x: 345, y: 205, label: "INDIA", main: true },
          { x: 435, y: 175, label: "JP" },
          { x: 395, y: 280, label: "SG" },
        ];
        const india = hubs[2];
        return (
          <g>
            {[110, 180, 250, 320].map((gy) => (
              <line key={`lat-${gy}`} x1={40} y1={gy} x2={480} y2={gy} stroke={accent} strokeOpacity={0.12} strokeWidth={1.5} />
            ))}
            {[100, 190, 280, 370, 460].map((gx) => (
              <line key={`lon-${gx}`} x1={gx} y1={75} x2={gx} y2={350} stroke={accent} strokeOpacity={0.12} strokeWidth={1.5} />
            ))}
            <path d="M65,120 Q115,95 145,145 Q125,195 85,180 Z" fill={accent} fillOpacity={0.14} stroke={accent} strokeOpacity={0.35} strokeWidth={2} />
            <path d="M200,95 Q260,85 280,145 Q245,175 205,150 Z" fill={accent} fillOpacity={0.14} stroke={accent} strokeOpacity={0.35} strokeWidth={2} />
            <path d="M315,155 Q365,140 385,195 Q365,265 340,255 Q315,215 315,155 Z" fill={accent} fillOpacity={0.28} stroke={accent} strokeWidth={2.5} />
            <path d="M395,140 Q455,145 460,210 Q420,235 395,195 Z" fill={accent} fillOpacity={0.14} stroke={accent} strokeOpacity={0.35} strokeWidth={2} />

            {hubs
              .filter((h) => !h.main)
              .map((h, i) => {
                const mx = (india.x + h.x) / 2;
                const my = Math.min(india.y, h.y) - 55;
                const p = (t * 0.85 + i * 0.25) % 1;
                const qx = (1 - p) * (1 - p) * india.x + 2 * (1 - p) * p * mx + p * p * h.x;
                const qy = (1 - p) * (1 - p) * india.y + 2 * (1 - p) * p * my + p * p * h.y;
                return (
                  <g key={`arc-${i}`}>
                    <path d={`M ${india.x} ${india.y} Q ${mx} ${my} ${h.x} ${h.y}`} fill="none" stroke={accent} strokeWidth={2.8} strokeOpacity={0.55} strokeDasharray="7 6" />
                    <circle cx={qx} cy={qy} r={5.5} fill={secondary} />
                    <circle cx={h.x} cy={h.y} r={9} fill="#0A121E" stroke={accent} strokeWidth={2.5} />
                    <text x={h.x} y={h.y - 16} textAnchor="middle" fill="#CBD5E1" fontSize={15} fontWeight={700}>
                      {h.label}
                    </text>
                  </g>
                );
              })}

            <circle cx={india.x} cy={india.y} r={16 + ((t * 18) % 18)} fill="none" stroke={secondary} strokeOpacity={1 - ((t * 1.0) % 1)} strokeWidth={2.5} />
            <circle cx={india.x} cy={india.y} r={13} fill={secondary} stroke="#F8FAFC" strokeWidth={3} />
            <text x={india.x} y={india.y + 34} textAnchor="middle" fill={secondary} fontSize={18} fontWeight={800} letterSpacing={1.5}>
              INDIA HUB
            </text>
          </g>
        );
      }

      case "earth_spin":
      case "vacuum_space":
      case "day_night": {
        const rot = (t * 40) % 360;
        return (
          <g transform="translate(260, 210)">
            <circle cx={0} cy={0} r={135} fill={accent} fillOpacity={0.12} />
            <circle cx={0} cy={0} r={112} fill="#0F4C81" stroke={accent} strokeWidth={4} />
            <ellipse cx={Math.sin(t * 1.4) * 45} cy={-15} rx={36} ry={48} fill="#22C55E" fillOpacity={0.85} />
            <ellipse cx={Math.cos(t * 1.4) * 52} cy={35} rx={28} ry={22} fill="#22C55E" fillOpacity={0.8} />
            <ellipse cx={0} cy={0} rx={155} ry={42} fill="none" stroke={secondary} strokeWidth={2.5} strokeDasharray="10 8" transform={`rotate(${rot * 0.2})`} />
            <line x1={-45} y1={-135} x2={45} y2={135} stroke={accent} strokeWidth={3.5} strokeOpacity={0.75} />
          </g>
        );
      }

      case "question": {
        const rot = t * 55;
        return (
          <g transform="translate(260, 210)">
            <circle cx={0} cy={0} r={118} fill="none" stroke={accent} strokeWidth={4} strokeDasharray="180 90" transform={`rotate(${rot})`} />
            <circle cx={0} cy={0} r={92} fill="none" stroke={secondary} strokeWidth={3} strokeDasharray="120 80" transform={`rotate(${-rot * 1.3})`} />
            <text x={0} y={42} textAnchor="middle" fill={secondary} fontSize={128} fontWeight={900}>
              ?
            </text>
          </g>
        );
      }

      default: {
        const rPulse = (t * 0.6) % 1;
        return (
          <g transform="translate(260, 210)">
            <circle cx={0} cy={0} r={85 + rPulse * 75} fill="none" stroke={accent} strokeOpacity={1 - rPulse} strokeWidth={3} />
            <circle cx={0} cy={0} r={85} fill="#0A121E" stroke={accent} strokeWidth={4.5} />
            <polyline points="-32,4 -6,30 42,-28" fill="none" stroke={secondary} strokeWidth={10} strokeLinecap="round" strokeLinejoin="round" />
          </g>
        );
      }
    }
  };

  const exitOpacity = interpolate(frame, [Math.max(0, durationFrames - 8), durationFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        transform: `perspective(1200px) rotateY(${Math.sin(t * 1.1) * 7}deg) rotateX(${Math.cos(t * 0.8) * 4}deg)`,
        transformStyle: "preserve-3d",
      }}
    >
      <svg
        viewBox="0 0 520 420"
        style={{
          width: "100%",
          height: "100%",
          transform: `scale(${0.86 + enter * 0.14})`,
          opacity: enter * exitOpacity,
          overflow: "visible",
        }}
      >
        {renderInner()}
      </svg>
    </div>
  );
};
