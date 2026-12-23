# InsertImage — тарыхый иллюстрация карточкасы (Remotion)

Карта видеосуна (Remotion `MapShort`, 1080×1920) үстүнө, сөз айтылганда гана чыгуучу сүрөт карточкасы.
Кошумча компонент: карта анимациясынын кодун өзгөртпөйт.

## Орнотуу (бир видео проектине)
1. `InsertImage.tsx` → `src/InsertImage.tsx`
2. `src/types.ts`:
   ```ts
   export type Insert = { src: string; t0: number; t1: number; y?: number; w?: number; h?: number; pos?: string; zoom?: number; base?: number };
   // Story ичине: inserts?: Insert[];
   ```
3. `src/Video.tsx`: `import { InsertImages } from "./InsertImage";` жана
   `<InsertImages story={story} t={t} />` — `<StructOverlay …/>` алдына (субтитрлер үстүндө калат).
4. Сүрөттөр `public/img/*.png`; `public/story.json` → `"inserts": [{"src":"img/x.png","t0":12.4,"t1":15.1,"pos":"50% 65%"}]`.

## Эрежелер
- `t0` = ачкыч сөздүн башталышы − 0.25 сек, `t1` = фраза аягы (макс ~4.6 сек): сүрөт айтылган сөзгө дал келет.
- Демейки: карточка w 0.76, h 0.40, y 0.58; zoom 1.25→1.42; жарыктык 1.18.
- `story.json` кайра түзүлгөндө (`gen_story_en.py` → `assign_struct.py` → `split_long.py`) `inserts` өчөт — кайра кошуу керек.
- Сүрөттөр: `pipeline/hm_images.py` + workflow `hm_images_generate.yml` (Cloudflare FLUX.1 schnell, ≤8/күнүнө ~50 акысыз).
- Сүрөттөмөдө «AI-generated illustrations, illustrative only» деп белгилөө.

## Full-screen archive scenes (2026-12-23, standard for history-map videos)
- `FullScene.tsx`: `story.scenes[]` = `{src, t0, t1, ratio, motion: kenburns|pan|parallax, layers.near, dir, amp, sway, smoke, dust}`. The picture covers the whole frame (map, chibi, pins hidden); captions/frame UI stay on top. Add `<FullScenes story={story} t={t} />` in `Video.tsx` right after `<InsertImages …/>`.
- `pipeline/hm_upscale.py`: free 4× ONNX upscale of small collage crops. `pipeline/hm_qa_scenes.py`: QA (count == uploaded pictures, 4–8 s windows, motion present).
- Collage splitting is still manual (boxes cropped by hand); no auto-splitter yet.
