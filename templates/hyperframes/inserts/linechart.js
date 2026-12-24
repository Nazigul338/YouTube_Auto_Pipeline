  const p = el(stage, "div", "panel"); el(p, "h2", "", DATA.title); el(p, "div", "src", DATA.source);
  const vals = DATA.points.map(x => x[1]), lo = Math.min(0, ...vals), hi = Math.max(...vals), span = (hi - lo) || 1;
  const xy = vals.map((v, i) => [i * 1200 / (vals.length - 1), 420 - (v - lo) / span * 420]);
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg"), path = document.createElementNS(NS, "path");
  svg.setAttribute("viewBox", "0 0 1200 420");
  path.setAttribute("d", xy.map((q, i) => (i ? "L" : "M") + q[0] + "," + q[1]).join(" "));
  for (const [k, v] of Object.entries({ fill: "none", stroke: ACCENT, "stroke-width": 9, "stroke-linecap": "round", "stroke-linejoin": "round", pathLength: 1, "stroke-dasharray": 1 })) path.setAttribute(k, v);
  svg.appendChild(path); p.appendChild(svg);
  const draw = Math.min(2.4, D - 1.8);
  tl.fromTo(p, { opacity: 0, y: 60 }, { opacity: 1, y: 0, duration: 0.45, ease: "power3.out" }, 0.05);
  tl.fromTo(path, { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: draw, ease: "none" }, 0.5);
  DATA.points.forEach(([label, v], i) => {
    const at = 0.5 + draw * i / (vals.length - 1);
    const x = el(p, "div", "x", label), t = el(p, "div", "v", String(v));
    x.style.left = (110 + xy[i][0]) + "px"; t.style.left = (110 + xy[i][0]) + "px"; t.style.top = (250 + xy[i][1] - 60) + "px";
    tl.fromTo(t, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.25 }, at);
  });
