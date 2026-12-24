  const H = 176, step = Math.min(0.8, (D - 1.6) / DATA.items.length), cards = [];
  DATA.items.forEach(([who, msg], i) => {
    const n = el(stage, "div", "n"), dot = el(n, "div", "dot", who.slice(0, 1)), box = el(n, "div");
    dot.style.background = ACCENT; el(box, "div", "who", who); el(box, "div", "msg", msg);
    const at = 0.25 + i * step;
    tl.set(n, { opacity: 0 }, 0);
    tl.fromTo(n, { opacity: 0, y: -60, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.28, ease: "power3.out", immediateRender: false }, at);
    cards.forEach((old, j) => tl.to(old, { y: (i - j) * H, duration: 0.25, ease: "power3.out" }, at));
    cards.push(n);
  });
