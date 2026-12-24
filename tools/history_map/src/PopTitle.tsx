import React, { useLayoutEffect, useRef } from "react";
import { DISPLAY } from "./fonts";
import { W } from "./geo";

/** Big title on its own canvas, redrawn from zero for every frame.
 *  As scaled HTML text it was cut into browser tiles, and an old slice of the larger pop-in frame could stay on screen. */
export const PopTitle: React.FC<{ text: string; x: number; y: number; size: number; color: string; scale: number; rotate: number; opacity: number }> = ({ text, x, y, size, color, scale, rotate, opacity }) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const h = Math.ceil(size * 2.4 + Math.abs(Math.sin((rotate * Math.PI) / 180)) * W);
  useLayoutEffect(() => {
    const g = ref.current!.getContext("2d")!;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, h);
    g.translate(x, h / 2); g.rotate((rotate * Math.PI) / 180); g.scale(scale, scale);
    g.font = `700 ${size}px ${DISPLAY}`; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.lineJoin = "miter"; g.miterLimit = 4;
    (g as unknown as { letterSpacing: string }).letterSpacing = "1px";
    const m = g.measureText("H"), dy = m.actualBoundingBoxAscent / 2;
    g.shadowColor = "rgba(0,0,0,0.45)"; g.shadowBlur = 14 * scale; g.shadowOffsetY = 6 * scale;
    g.strokeStyle = "#1B1410"; g.lineWidth = 12; g.strokeText(text, 0, dy);
    g.shadowColor = "transparent"; g.fillStyle = color; g.fillText(text, 0, dy);
  });
  return <canvas ref={ref} width={W} height={h} style={{ position: "absolute", left: 0, top: y - h / 2, opacity }} />;
};
