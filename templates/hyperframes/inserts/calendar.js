  const c = el(stage, "div", "cal"), hd = el(c, "div", "hd", DATA.label), num = el(c, "div", "num", "1");
  hd.style.background = ACCENT;
  const cap = el(stage, "div", "cap", DATA.caption || "");
  const k = { v: 1 };
  tl.fromTo(c, { opacity: 0, scale: 0.7, rotateX: 45 }, { opacity: 1, scale: 1, rotateX: 0, duration: 0.45, ease: "back.out(1.6)" }, 0.05);
  tl.to(k, { v: DATA.to, duration: Math.max(1, D - 2.0), ease: "power2.out", onUpdate: () => { num.textContent = Math.round(k.v); } }, 0.5);
  tl.fromTo(cap, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.45 }, 0.9);
