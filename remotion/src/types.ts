export type ThemeName = "breaking_news" | "deep_tech" | "india_growth" | "thought_piece";

export type LayoutName = "hero_center" | "split_left" | "big_stat" | "quote_focus";

export interface ReelProject {
  title: string;
  topic?: string;
  category?: string;
  theme?: ThemeName;
  language_mode?: "en" | "hi" | "bilingual";
  width?: number;
  height?: number;
  fps?: number;
  accent?: string;
  secondary?: string;
  background?: string;
  ink?: string;
  duration_seconds?: number;
}

export interface ReelScene {
  id: string;
  layout?: LayoutName;
  duration: number;
  category?: string;
  heading_en?: string;
  heading_hi?: string;
  body_en?: string;
  body_hi?: string;
  visual?: string;
  stat_label?: string;
  stat_value?: string;
  stat_target?: number;
  stat_suffix?: string;
  broll_video?: string;
  audio_file?: string;
}

export interface ReelData {
  project: ReelProject;
  scenes: ReelScene[];
}

export const THEME_PALETTES: Record<
  ThemeName,
  { bg1: string; bg2: string; grid: string; accent: string; secondary: string; cardBg: string }
> = {
  breaking_news: {
    bg1: "#140A0E",
    bg2: "#090B10",
    grid: "rgba(244, 63, 94, 0.08)",
    accent: "#00D2D3", // Feroza
    secondary: "#F43F5E", // Coral Red
    cardBg: "rgba(18, 12, 18, 0.78)",
  },
  deep_tech: {
    bg1: "#071318",
    bg2: "#03070B",
    grid: "rgba(0, 210, 211, 0.09)",
    accent: "#00D2D3", // Feroza
    secondary: "#FACC15", // Electric Gold
    cardBg: "rgba(7, 16, 24, 0.80)",
  },
  india_growth: {
    bg1: "#171107",
    bg2: "#090D16",
    grid: "rgba(245, 158, 11, 0.08)",
    accent: "#00D2D3", // Feroza
    secondary: "#F59E0B", // Saffron Gold
    cardBg: "rgba(14, 17, 26, 0.80)",
  },
  thought_piece: {
    bg1: "#141619",
    bg2: "#0B0C0E",
    grid: "rgba(94, 234, 212, 0.06)",
    accent: "#00D2D3", // Feroza
    secondary: "#5EEAD4", // Soft Mint
    cardBg: "rgba(20, 22, 26, 0.84)",
  },
};
