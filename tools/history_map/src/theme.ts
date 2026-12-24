export type Theme = {
  ocean: string; oceanDeep: string; oceanLight: string; shallow: string; land: string; border: string; coast: string;
  relief: boolean; borderW: number; satFilter: string; satBg: string;
  cap: "pop" | "bar" | "top" | "type" | "stack" | "doc";
  capColor: string; capAccent: string; capStroke: string; capBg: string;
  capFont: "display" | "serif" | "mono";
  struct?: { intro?: string; progress?: string; frame?: string; outro?: string };
};
export const DEFAULT_THEME: Theme = {
  ocean: "#4B7282", oceanDeep: "#3A5F70", oceanLight: "#5A8494", shallow: "#7FA6AE", land: "#D2BE94", border: "#6B5A3E", coast: "#3B3122",
  relief: true, borderW: 1.3, satFilter: "none", satBg: "#0b2340",
  cap: "pop", capColor: "#fff", capAccent: "#FFE14D", capStroke: "#111", capBg: "rgba(0,0,0,0.6)", capFont: "display",
};
export const THEME: Theme = { ...DEFAULT_THEME };
export const applyTheme = (t?: Partial<Theme>) => { Object.assign(THEME, DEFAULT_THEME, t ?? {}); };
