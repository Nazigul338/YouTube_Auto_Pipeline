  const p = el(stage, "div", "panel"); el(p, "h2", "", DATA.title);
  const step = Math.min(1.3, (D - 1.8) / DATA.items.length);
  tl.fromTo(p, { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: 0.5, ease: "power3.out" }, 0.05);
  DATA.items.forEach((t, i) => {
    const r = el(p, "div", "row"), b = el(r, "div", "box"); el(r, "div", "tx", t);
    b.innerHTML = '<svg viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#10131a" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1"/></svg>';
    const at = 0.8 + i * step;
    tl.fromTo(r, { opacity: 0, x: -30 }, { opacity: 1, x: 0, duration: 0.3 }, 0.3 + i * 0.12);
    tl.to(b, { backgroundColor: ACCENT, borderColor: ACCENT, duration: 0.18 }, at);
    tl.to(b.querySelector("path"), { strokeDashoffset: 0, duration: 0.25 }, at + 0.08);
    tl.fromTo(b, { scale: 0.8 }, { scale: 1, duration: 0.3, ease: "back.out(2.6)", immediateRender: false }, at);
  });
