import React from "react";
import { Composition } from "remotion";
import { EduReelComposition } from "./EduReelComposition";
import { ReelData } from "./types";

const defaultData: ReelData = {
  project: {
    title: "EduReel Studio 4K",
    category: "AI & INDIA TECH",
    theme: "deep_tech",
    language_mode: "bilingual",
    width: 2160,
    height: 3840,
    fps: 30,
    accent: "#00D2D3",
  },
  scenes: [
    {
      id: "scene_01",
      layout: "big_stat",
      duration: 5,
      heading_en: "India's AI Compute Leap",
      heading_hi: "भारत की AI क्रांति",
      body_en: "New sovereign GPUs are powering local AI models across India.",
      body_hi: "नए स्वदेशी GPU पूरे भारत में स्थानीय AI मॉडल को शक्ति दे रहे हैं।",
      visual: "compute_chips",
      stat_label: "COMPUTE TARGET",
      stat_value: "18,000+ GPUs",
    },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="EduReel"
      component={EduReelComposition}
      durationInFrames={150}
      fps={30}
      width={2160}
      height={3840}
      defaultProps={{ data: defaultData }}
      calculateMetadata={({ props }) => {
        const data = props.data || defaultData;
        const fps = data.project?.fps || 30;
        const width = data.project?.width || 2160;
        const height = data.project?.height || 3840;
        const totalSec = (data.scenes || []).reduce((acc, s) => acc + (s.duration || 6), 0);
        return {
          fps,
          width,
          height,
          durationInFrames: Math.max(1, Math.round(totalSec * fps)),
        };
      }}
    />
  );
};
