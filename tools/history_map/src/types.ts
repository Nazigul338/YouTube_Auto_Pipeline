export type LonLat = [number, number];

export type Costume = {
  skin?: string; // face colour
  coat: string; // main body colour
  vest?: string; // front panel colour (omit for none)
  sash?: string; // diagonal sash colour
  belt?: string;
  hat?: "none" | "bicorne" | "tricorne" | "crown" | "tophat" | "shako" | "turban" | "roman" | "fez" | "pickelhaube" | "kepi" | "viking" | "cap" | "wig" | "laurel" | "headscarf" | "pith" | "mongol" | "kalpak" | "doppi" | "brimhat" | "mitre";
  hatColor?: string;
  hatTrim?: string; // fur trim (mongol hat)
  plume?: string;
  hair?: "none" | "short" | "long" | "curly" | "bun" | "wig" | "braids";
  hairColor?: string;
  beard?: "none" | "full" | "moustache" | "goatee" | "mongol";
  beardColor?: string;
  epaulets?: boolean;
  collar?: "none" | "cravat" | "ruff" | "tie" | "deel";
  trim?: string; // deel lapel colour
};

export type CastMember = { name: string; costume: Costume };

export type Pose = "idle" | "wave" | "point" | "cheer" | "shock" | "hold" | "fight" | "sad" | "shrug" | "think" | "give";
export type Expr = "smile" | "grin" | "open" | "shock" | "jawdrop" | "sad" | "angry" | "dead" | "smug" | "worried";
export type HoldItem = "none" | "sword" | "scroll" | "moneybag" | "baguette" | "flag" | "musket" | "spear" | "map" | "crown" | "goblet" | "briefcase" | "torch" | "dagger" | "pointer" | "coin" | "letter" | "whiteflag" | "bow" | "nugget";

export type CharacterInBeat = {
  id: string; // key into story.cast
  at?: LonLat; // map mode: geographic position
  x?: number; // scene mode: 0..1 across the screen
  y?: number; // scene mode: 0..1 ground line (default 0.78)
  moveTo?: LonLat | [number, number]; // map: lon/lat, scene: [x,y]
  moveStart?: number; // seconds from beat start
  moveEnd?: number;
  hop?: boolean; // bouncy walk while moving (default true)
  enter?: number; // seconds from beat start when it pops in
  exit?: number; // seconds from beat start when it pops out
  pose?: Pose;
  poseAt?: { t: number; pose?: Pose; expr?: Expr; hold?: HoldItem; face?: "left" | "right" | "front" }[];
  expr?: Expr;
  face?: "left" | "right" | "front";
  hold?: HoldItem;
  holdFlag?: string; // flag code when hold = "flag"
  size?: number; // 1 = default (≈ 230px tall on map, larger in scenes)
  fall?: number; // seconds from beat start: tips over
  tint?: string; // e.g. sick yellow
  bubble?: { text: string; t: number; style?: "cloud" | "speech" | "badge"; dur?: number };
};

export type Highlight = {
  match: string[]; // names to match
  by?: "NAME" | "SUBJECTO" | "PARTOF";
  fill: string;
  label?: string;
  labelAt?: LonLat;
  labelSize?: number;
  flag?: string; // file in public/flags without .svg
  t?: number; // seconds from beat start when it fills in
  pulse?: boolean;
  maxZoom?: number; // hide the label when the camera is zoomed in further than this
};

export type Route = {
  from: LonLat;
  to: LonLat;
  path?: LonLat[]; // full polyline (smoothed); overrides from/to/via
  via?: LonLat; // control point for the curve
  kind: "attack" | "ship" | "trade" | "march" | "line";
  color?: string;
  t0?: number;
  t1?: number;
  label?: string;
  sailFlag?: string; // ship sail colour/flag
  count?: number; // ships in a fleet
  size?: number; // ship icon scale (default 0.8)
  spread?: number; // sideways distance between ships of a fleet, px (default 46; small near a coast)
  gap?: number; // distance between ships, share of the path (default 0.05)
};

export type Pin = { at: LonLat; label?: string; icon?: PropIcon; t?: number; size?: number; labelSide?: "left" | "right" | "top" | "bottom" };

export type PropIcon = "city" | "castle" | "capital" | "battle" | "skull" | "coins" | "gold" | "crown" | "cannon" | "tent" | "fire" | "ship" | "scroll" | "moneybag" | "church" | "mosque" | "pyramid" | "tree" | "mountain" | "wheat" | "barrel" | "sugar" | "check" | "cross" | "question" | "exclaim" | "sword" | "treaty" | "bomb" | "plague" | "yurt" | "throne" | "shield" | "barrier" | "qr" | "barcode" | "phone";

export type PropInBeat = {
  icon: PropIcon;
  at?: LonLat;
  x?: number;
  y?: number;
  t?: number;
  size?: number;
  moveTo?: LonLat | [number, number];
  moveStart?: number;
  moveEnd?: number;
  label?: string;
  count?: number; // repeat in a small cluster (e.g. coins, soldiers)
  fade?: number; // seconds from beat start: shrink out
};

export type Camera = { center: LonLat; zoom: number; move?: number; drift?: number; shake?: number };

export type Beat = {
  basemap?: string; // switch period borders from this beat on (persists until changed)
  start: number; // seconds in the voice-over
  end: number;
  mode?: "map" | "scene" | "card" | "globe";
  globe?: { dir: string; frames: number }; // globe mode: pre-rendered frames public/<dir>/f_000.jpg …
  bigText?: { text: string; t?: number; x?: number; y?: number; rotate?: number; size?: number; color?: string }[];
  camera?: Camera; // map mode
  env?: "desert" | "atacama" | "field" | "beach" | "sea" | "snow" | "palace" | "battlefield" | "city" | "forest" | "night" | "throne" | "tent";
  bgImage?: string; // optional scene background image in public/
  highlights?: Highlight[];
  routes?: Route[];
  pins?: Pin[];
  characters?: CharacterInBeat[];
  props?: PropInBeat[];
  year?: string;
  rewind?: boolean; // VHS rewind overlay at the end of this beat
  title?: string; // big centred title card (card mode)
  subtitle?: string;
  callout?: { text: string; at?: LonLat; x?: number; y?: number; t?: number };
  clearHighlights?: boolean | string[]; // drop persisted highlights (all, or by match key "A|B")
  overlays?: { d: string; t?: number; color?: string; width?: number; fill?: string; fillOpacity?: number; solid?: boolean; pulse?: boolean; noStroke?: boolean }[]; // dashed outline in map space (e.g. a modern border), path from scripts/overlay_path.mjs
  note?: string; // storyboard note: what happens and why
};

export type Word = { w: string; start: number; end: number };
export type Sfx = { t: number; file: string; gain?: number };

/** A selected 3D scene: full screen, 3–8 s, between two map parts. `why` = what the shot shows that a map cannot. */
export type Scene3DDef = {
  id: string; // clip file name: public/clips3d/<id>.mp4
  scene: string; // module in scenes3d/scenes/<scene>.js
  shot: string; // shot name inside the module
  t0: number;
  t1: number;
  at: LonLat; // the place the map camera dives into
  why: string;
  tag?: { title: string; sub?: string };
};

export type Story = {
  scenes3d?: Scene3DDef[];
  title: string;
  fps: number;
  durationSec: number;
  voice?: string; // file in public/
  voiceGain?: number;
  music?: string;
  musicGain?: number;
  basemap: string; // e.g. "basemap/borders.geojson"
  cast: Record<string, CastMember>;
  beats: Beat[];
  words?: Word[];
  sfx?: Sfx[];
  showCaptions?: boolean;
  satellite?: string; // Mercator square texture in public/ (lat ±85.05) → satellite look instead of parchment
};
