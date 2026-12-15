import React from "react";
import { AbsoluteFill, OffthreadVideo, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ReelData, ReelScene, THEME_PALETTES, ThemeName } from "./types";
import { SceneVisual } from "./Visuals";

const FONT_STACK = `"Segoe UI", "Nirmala UI", "Noto Sans Devanagari", "DejaVu Sans", sans-serif`;

const KineticText: React.FC<{
  text: string;
  frame: number;
  durationFrames: number;
  accent: string;
  baseColor: string;
  fontSize: number;
  lineHeight: number;
  fontWeight?: number;
}> = ({ text, frame, durationFrames, accent, baseColor, fontSize, lineHeight, fontWeight = 600 }) => {
  const words = text.split(/\s+/).filter(Boolean);
  const activeSpan = Math.max(1, durationFrames - 18);
  const progress = Math.max(0, Math.min(1, (frame - 6) / activeSpan));
  const activeIdx = Math.floor(progress * words.length);
  return (
    <div style={{ fontSize, lineHeight, fontWeight, display: "flex", flexWrap: "wrap", gap: `${fontSize * 0.28}px` }}>
      {words.map((w, i) => {
        const isCurrent = i === activeIdx;
        const isPast = i < activeIdx;
        return (
          <span
            key={i}
            style={{
              color: isCurrent ? accent : isPast ? "#FFFFFF" : baseColor,
              textShadow: isCurrent ? `0 0 ${fontSize * 0.4}px ${accent}` : "none",
              opacity: i <= activeIdx + 2 ? 1 : 0.72,
              transition: "color 0.1s",
            }}
          >
            {w}
          </span>
        );
      })}
    </div>
  );
};

const HudBrackets: React.FC<{ accent: string; s: number; enter: number }> = ({ accent, s, enter }) => {
  const spread = interpolate(enter, [0, 1], [36 * s, 0]);
  const arm = 28 * s;
  const thick = 3 * s;
  const styleBase: React.CSSProperties = {
    position: "absolute",
    width: arm,
    height: arm,
    opacity: 0.85 * enter,
  };
  return (
    <>
      <div style={{ ...styleBase, top: -spread, left: -spread, borderTop: `${thick}px solid ${accent}`, borderLeft: `${thick}px solid ${accent}` }} />
      <div style={{ ...styleBase, top: -spread, right: -spread, borderTop: `${thick}px solid ${accent}`, borderRight: `${thick}px solid ${accent}` }} />
      <div style={{ ...styleBase, bottom: -spread, left: -spread, borderBottom: `${thick}px solid ${accent}`, borderLeft: `${thick}px solid ${accent}` }} />
      <div style={{ ...styleBase, bottom: -spread, right: -spread, borderBottom: `${thick}px solid ${accent}`, borderRight: `${thick}px solid ${accent}` }} />
    </>
  );
};

const SceneView: React.FC<{
  scene: ReelScene;
  idx: number;
  total: number;
  project: ReelData["project"];
  durationFrames: number;
  globalStartFrame: number;
  totalFrames: number;
}> = ({ scene, idx, total, project, durationFrames, globalStartFrame, totalFrames }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const s = width / 1080;

  const themeKey: ThemeName = (project.theme as ThemeName) in THEME_PALETTES ? (project.theme as ThemeName) : "deep_tech";
  const palette = THEME_PALETTES[themeKey];
  const accent = project.accent || palette.accent;
  const secondary = project.secondary || palette.secondary;
  const lang = project.language_mode || "bilingual";

  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 120 } });
  const textEnter = spring({ frame: Math.max(0, frame - 4), fps, config: { damping: 16, stiffness: 110 } });
  const exitOpacity = interpolate(frame, [Math.max(0, durationFrames - 8), durationFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const statDisplay =
    scene.stat_target !== undefined
      ? `${Math.round(scene.stat_target * interpolate(frame, [6, 36], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })).toLocaleString()}${scene.stat_suffix || ""}`
      : scene.stat_value || "";

  const category = (scene.category || project.category || "TECH & SCIENCE").toUpperCase();
  const layout = scene.layout || "hero_center";
  const globalProg = Math.min(1, (globalStartFrame + frame) / Math.max(1, totalFrames));

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 35%, ${palette.bg1} 0%, ${palette.bg2} 78%)`,
        fontFamily: FONT_STACK,
        color: "#F8FAFC",
        opacity: exitOpacity,
      }}
    >
      {/* Optional Google Flow B-roll background clip */}
      {scene.broll_video && (
        <AbsoluteFill style={{ opacity: 0.52 }}>
          <OffthreadVideo
            src={staticFile(scene.broll_video)}
            muted
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
          <AbsoluteFill
            style={{
              background: `linear-gradient(180deg, ${palette.bg2}CC 0%, rgba(5,11,20,0.35) 45%, ${palette.bg2}E6 100%)`,
            }}
          />
        </AbsoluteFill>
      )}

      {/* Subtle blueprint grid tailored to theme */}
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${palette.grid} 1px, transparent 1px), linear-gradient(90deg, ${palette.grid} 1px, transparent 1px)`,
          backgroundSize: `${64 * s}px ${64 * s}px`,
          maskImage: "radial-gradient(circle at 50% 45%, black 30%, transparent 85%)",
          WebkitMaskImage: "radial-gradient(circle at 50% 45%, black 30%, transparent 85%)",
        }}
      />

      {/* Top scene pill badge */}
      <div
        style={{
          position: "absolute",
          top: 84 * s,
          left: 84 * s,
          padding: `${10 * s}px ${24 * s}px`,
          borderRadius: 999,
          background: "rgba(10, 16, 28, 0.78)",
          border: `${2 * s}px solid ${accent}`,
          color: accent,
          fontSize: 22 * s,
          fontWeight: 700,
          letterSpacing: 1.5 * s,
        }}
      >
        SCENE {String(idx + 1).padStart(2, "0")} / {String(total).padStart(2, "0")} • {category}
      </div>

      {/* Layout 1: BIG STAT */}
      {layout === "big_stat" && (
        <>
          <div style={{ position: "absolute", top: 185 * s, left: 84 * s, right: 84 * s, textAlign: "center", opacity: enter, transform: `translateY(${(1 - enter) * 24 * s}px)` }}>
            {scene.stat_label && (
              <div style={{ color: secondary, fontSize: 24 * s, fontWeight: 800, letterSpacing: 3 * s }}>{scene.stat_label}</div>
            )}
            {statDisplay && (
              <div style={{ color: accent, fontSize: 108 * s, fontWeight: 900, lineHeight: 1.08, textShadow: `0 ${6 * s}px ${28 * s}px rgba(0, 210, 211, 0.35)` }}>
                {statDisplay}
              </div>
            )}
          </div>
          <div style={{ position: "absolute", top: 430 * s, left: 230 * s, width: 620 * s, height: 480 * s }}>
            <SceneVisual visual={scene.visual || "growth_chart"} accent={accent} secondary={secondary} durationFrames={durationFrames} />
          </div>
        </>
      )}

      {/* Layout 2: QUOTE FOCUS */}
      {layout === "quote_focus" && (
        <>
          <div style={{ position: "absolute", top: 175 * s, left: 290 * s, width: 500 * s, height: 340 * s }}>
            <SceneVisual visual={scene.visual || "ai_brain"} accent={accent} secondary={secondary} durationFrames={durationFrames} />
          </div>
          <div
            style={{
              position: "absolute",
              top: 560 * s,
              left: 72 * s,
              right: 72 * s,
              bottom: 190 * s,
              borderRadius: 34 * s,
              background: palette.cardBg,
              border: `${3 * s}px solid ${accent}`,
              padding: `${46 * s}px ${48 * s}px ${46 * s}px ${68 * s}px`,
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              gap: 24 * s,
              opacity: textEnter,
              transform: `translateY(${(1 - textEnter) * 26 * s}px)`,
            }}
          >
            <div style={{ position: "absolute", left: 24 * s, top: 42 * s, bottom: 42 * s, width: 10 * s, borderRadius: 6 * s, background: accent }} />
            {(lang === "en" || lang === "bilingual") && scene.heading_en && (
              <div style={{ fontSize: 54 * s, fontWeight: 800, lineHeight: 1.18 }}>{scene.heading_en}</div>
            )}
            {(lang === "en" || lang === "bilingual") && scene.body_en && (
              <KineticText text={scene.body_en} frame={frame} durationFrames={durationFrames} accent={accent} baseColor="#CBD5E1" fontSize={38 * s} lineHeight={1.38} fontWeight={500} />
            )}
            {(lang === "hi" || lang === "bilingual") && (scene.body_hi || scene.heading_hi) && (
              <KineticText text={scene.body_hi || scene.heading_hi || ""} frame={frame} durationFrames={durationFrames} accent={secondary} baseColor={accent} fontSize={35 * s} lineHeight={1.42} fontWeight={600} />
            )}
          </div>
        </>
      )}

      {/* Layout 3 & 4: HERO CENTER & SPLIT LEFT */}
      {(layout === "hero_center" || layout === "split_left") && (
        <>
          <div
            style={{
              position: "absolute",
              top: 175 * s,
              left: 84 * s,
              right: 84 * s,
              paddingLeft: layout === "split_left" ? 28 * s : 0,
              borderLeft: layout === "split_left" ? `${10 * s}px solid ${secondary}` : "none",
              opacity: enter,
              transform: `translateY(${(1 - enter) * 26 * s}px)`,
            }}
          >
            {(lang === "en" || lang === "bilingual") && scene.heading_en && (
              <div style={{ fontSize: 58 * s, fontWeight: 800, lineHeight: 1.15, textShadow: `0 ${4 * s}px ${16 * s}px rgba(0,0,0,0.6)` }}>
                {scene.heading_en}
              </div>
            )}
            {(lang === "hi" || lang === "bilingual") && scene.heading_hi && (
              <div style={{ fontSize: 44 * s, fontWeight: 700, lineHeight: 1.25, color: accent, marginTop: 10 * s }}>
                {scene.heading_hi}
              </div>
            )}
          </div>

          <div
            style={{
              position: "absolute",
              top: 560 * s,
              left: (layout === "split_left" ? 250 : 210) * s,
              width: 660 * s,
              height: 520 * s,
            }}
          >
            <HudBrackets accent={accent} s={s} enter={enter} />
            <SceneVisual visual={scene.visual || "ai_brain"} accent={accent} secondary={secondary} durationFrames={durationFrames} />

            {scene.stat_label && statDisplay && (
              <div
                style={{
                  position: "absolute",
                  top: -36 * s,
                  right: -20 * s,
                  background: "rgba(10, 16, 28, 0.92)",
                  border: `${2 * s}px solid ${secondary}`,
                  borderRadius: 16 * s,
                  padding: `${10 * s}px ${18 * s}px`,
                  opacity: textEnter,
                }}
              >
                <div style={{ color: secondary, fontSize: 18 * s, fontWeight: 800, letterSpacing: 1.2 * s }}>{scene.stat_label}</div>
                <div style={{ color: "#F8FAFC", fontSize: 28 * s, fontWeight: 800 }}>{statDisplay}</div>
              </div>
            )}
          </div>
        </>
      )}

      {/* Bottom Frosted Glass Card (for big_stat, hero_center, split_left) */}
      {layout !== "quote_focus" && (
        <div
          style={{
            position: "absolute",
            top: (layout === "big_stat" ? 1080 : 1220) * s,
            left: 64 * s,
            right: 64 * s,
            bottom: 175 * s,
            borderRadius: 30 * s,
            background: palette.cardBg,
            border: `${2 * s}px solid rgba(0, 210, 211, 0.35)`,
            padding: `${34 * s}px ${40 * s}px`,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            gap: 18 * s,
            opacity: textEnter,
            transform: `translateY(${(1 - textEnter) * 24 * s}px)`,
          }}
        >
          {layout === "big_stat" && scene.heading_en && (
            <div style={{ fontSize: 44 * s, fontWeight: 800, lineHeight: 1.18 }}>{scene.heading_en}</div>
          )}
          {(lang === "en" || lang === "bilingual") && scene.body_en && (
            <KineticText text={scene.body_en} frame={frame} durationFrames={durationFrames} accent={accent} baseColor="#CBD5E1" fontSize={36 * s} lineHeight={1.38} fontWeight={500} />
          )}
          {(lang === "hi" || lang === "bilingual") && scene.body_hi && (
            <KineticText text={scene.body_hi} frame={frame} durationFrames={durationFrames} accent={secondary} baseColor={accent} fontSize={33 * s} lineHeight={1.42} fontWeight={600} />
          )}
        </div>
      )}

      {/* Feroza Brand Footer + Progress Bar */}
      <div style={{ position: "absolute", bottom: 118 * s, left: 84 * s, fontSize: 22 * s, fontWeight: 700, letterSpacing: 2 * s, color: accent }}>
        NIRMAL • LEARN • THINK • EVOLVE
      </div>
      <div
        style={{
          position: "absolute",
          bottom: 82 * s,
          left: 84 * s,
          right: 84 * s,
          height: 12 * s,
          borderRadius: 999,
          background: "rgba(255,255,255,0.12)",
          overflow: "hidden",
        }}
      >
        <div style={{ width: `${globalProg * 100}%`, height: "100%", background: accent, borderRadius: 999 }} />
      </div>
    </AbsoluteFill>
  );
};

export const EduReelComposition: React.FC<{ data: ReelData }> = ({ data }) => {
  const { fps } = useVideoConfig();
  const scenes = data.scenes || [];
  const durations = scenes.map((sc) => Math.max(1, Math.round((sc.duration || 6) * fps)));
  const totalFrames = durations.reduce((a, b) => a + b, 0);

  let cursor = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#050B14" }}>
      {scenes.map((scene, idx) => {
        const dur = durations[idx];
        const from = cursor;
        cursor += dur;
        return (
          <Sequence key={scene.id || idx} from={from} durationInFrames={dur}>
            <SceneView
              scene={scene}
              idx={idx}
              total={scenes.length}
              project={data.project}
              durationFrames={dur}
              globalStartFrame={from}
              totalFrames={totalFrames}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
