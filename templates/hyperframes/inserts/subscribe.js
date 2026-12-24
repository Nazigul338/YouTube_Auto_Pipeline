  const b = el(stage, "div", "btn", DATA.cta); b.style.background = ACCENT;
  const c = el(stage, "div", "cur");
  c.innerHTML = '<svg viewBox="0 0 24 24" width="90" height="90"><path d="M5 2.5v17.2l4.3-4.1 2.8 6.4 2.9-1.3-2.8-6.3H18z" fill="#000" stroke="#fff" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  tl.fromTo(b, { opacity: 0, scale: 0.55 }, { opacity: 1, scale: 1, duration: 0.35, ease: "back.out(1.8)" }, 0.05);
  tl.fromTo(c, { opacity: 0 }, { opacity: 1, duration: 0.2 }, 0.4);
  tl.to(c, { x: -260, y: -170, duration: 0.6, ease: "power3.inOut" }, 0.6);
  tl.to([b, c], { scale: 0.92, duration: 0.1 }, 1.5);
  tl.set(b, { textContent: DATA.done, backgroundColor: "#e8e8ed" }, 1.6);
  tl.to([b, c], { scale: 1, duration: 0.35, ease: "back.out(3)" }, 1.6);
