import React from "react";
import { Composition, staticFile } from "remotion";
import { loadFonts } from "./fonts";
import { MapVideo } from "./Video";
import { CastSheet } from "./CastSheet";
import type { Story } from "./types";
import { H, W } from "./geo";

loadFonts();

const loadStory = async (props: { story: Story | null }) => {
  const story: Story = props.story ?? (await fetch(staticFile("story.json")).then((r) => r.json()));
  return story;
};

export const Root: React.FC = () => (
  <>
  <Composition
    id="CastSheet"
    component={CastSheet as any}
    width={W}
    height={H}
    fps={30}
    durationInFrames={1}
    defaultProps={{ story: null as unknown as Story }}
    calculateMetadata={async ({ props }) => ({ props: { story: await loadStory(props as any) } })}
  />
  <Composition
    id="MapShort"
    component={MapVideo as any}
    width={W}
    height={H}
    fps={30}
    durationInFrames={300}
    defaultProps={{ story: null as unknown as Story }}
    calculateMetadata={async ({ props }) => {
      const story: Story = props.story ?? (await fetch(staticFile("story.json")).then((r) => r.json()));
      return { props: { story }, fps: story.fps ?? 30, durationInFrames: Math.ceil(story.durationSec * (story.fps ?? 30)) };
    }}
  />
  </>
);
