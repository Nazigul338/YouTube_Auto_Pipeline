import { loadFont } from "@remotion/fonts";
import { staticFile } from "remotion";
// Kyrgyz Cyrillic (ң ө ү) needs fonts with Cyrillic coverage: PT Serif Bold for labels, Oswald for captions.
export const SERIF = "MapSerif, 'PT Serif', Georgia, serif";
export const DISPLAY = "MapDisplay, Oswald, Impact, sans-serif";
export const loadFonts = () =>
  Promise.all([
    loadFont({ family: "MapSerif", url: staticFile("fonts/MapSerif.ttf"), weight: "100 900" }),
    loadFont({ family: "MapDisplay", url: staticFile("fonts/MapDisplay.ttf"), weight: "200 700" }),
  ]);
