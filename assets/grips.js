/* Fret Finder: arrows under each chord diagram of an arrangement step through other ways to play it there.
   First the same notes in other places on the neck, the nearest to the chords around it first; then the other
   chords the page itself suggests for that bar. A tap draws the new grip in place, sounds it, and is remembered
   on this device for that spot. Pages that don't draw their diagrams this way are left as they are.
   A bar of a page's track may carry a whole other version of its progression, lower on the neck:
   bar.low = {g: group, grips: [[name, frets] or null, one per chord diagram], why}. It comes second in every
   diagram's list, and choosing it on one diagram switches every diagram of its group together. */
(function () {
  "use strict";
  var OPEN = window.FF_TUNING || [40, 45, 50, 55, 59, 64], NSTR = OPEN.length;
  var TOPF = 17;   // the highest fret the arrows look at (his guitars go to the 19th and 20th)
  var PCN = { C: 0, "C#": 1, Db: 1, D: 2, "D#": 3, Eb: 3, E: 4, F: 5, "F#": 6, Gb: 6, G: 7, "G#": 8, Ab: 8, A: 9, "A#": 10, Bb: 10, B: 11 };
  var KEY = "ff.grip:" + location.pathname;

  var css = [
    ".ffg{display:flex;align-items:center;justify-content:center;gap:2px;margin:1px auto 0;font:600 12px/1 var(--sans,system-ui,sans-serif);color:var(--muted,#777);user-select:none}",
    ".ffg button{all:unset;cursor:pointer;width:26px;height:22px;display:grid;place-items:center;border-radius:11px;font-size:17px;line-height:1;color:var(--ink,#333)}",
    ".ffg button:hover{background:var(--accent-soft,rgba(160,40,30,.1))}",
    ".ffg button:focus-visible{outline:2px solid var(--accent,#a0281e);outline-offset:1px}",
    ".ffg .ffg-n{min-width:2.6em;text-align:center;font-variant-numeric:tabular-nums}",
    ".step.ff-alt .sn{color:var(--accent,#a0281e)}",
    ".ffg-why{display:block;max-width:12em;margin:1px auto 0;font:italic 11px/1.25 var(--serif,Georgia,serif);color:var(--muted,#777);text-align:center}",
    ".ffg-why.low{font-style:normal;font-weight:700;color:var(--accent,#a0281e)}",
    ".ffg-why.was{font-style:normal;color:var(--ink,#333)}",
    ".step.ff-low{box-shadow:0 0 0 2px var(--accent,#a0281e) inset}"
  ].join("\n");

  function parse(svg) {
    var m = /^(.*), ([x\d ]+)$/.exec(svg.getAttribute("aria-label") || "");
    if (!m) return null;
    var s = m[2].trim(), f = (s.indexOf(" ") >= 0 ? s.split(/\s+/) : s.split("")).map(function (x) { return x === "x" ? -1 : +x; });
    return f.length === NSTR && f.some(function (x) { return x >= 0; }) ? { name: m[1], f: f } : null;
  }
  var plain = function (n) { return String(n).replace(/♭/g, "b").replace(/♯/g, "#"); };
  /* a grip the page recorded for six strings, read on an eight-string page: the two low
     strings are simply not in it. Without this the shape is drawn two strings out of
     place. */
  function pad(f) {
    if (!f || f.length === NSTR) return f;
    if (f.length < NSTR) { var a = []; for (var i = f.length; i < NSTR; i++) a.push(-1); return a.concat(f); }
    return f.slice(f.length - NSTR);
  }
  var disp = function (n) {
    return String(n).replace(/^([A-G])b/, "$1♭").replace(/^([A-G])#/, "$1♯").replace(/\/([A-G])b/, "/$1♭").replace(/\/([A-G])#/, "/$1♯")
      .replace(/b9/g, "♭9").replace(/b13/g, "♭13").replace(/b5/g, "♭5").replace(/#5/g, "♯5").replace(/#9/g, "♯9").replace(/#11/g, "♯11");
  };
  function rootPc(name) { var m = /^([A-G](?:#|b)?)/.exec(plain(name)); return m ? PCN[m[1]] : null; }
  function degLabel(iv, name) {
    var q = plain(name).replace(/^[A-G](#|b)?/, "").replace(/\/.*/, "");
    var map = { 0: "R", 1: "♭9", 2: "9", 3: "♭3", 4: "3", 5: "11", 6: "♭5", 7: "5", 8: "♭13", 9: "13", 10: "♭7", 11: "7" };
    if (iv === 5 && /sus4/.test(q)) return "4";
    if (iv === 9 && /6/.test(q) && !/13/.test(q)) return "6";
    if (iv === 9 && /dim7/.test(q)) return "♭♭7";
    if (iv === 8 && (/aug/.test(q) || /#5/.test(q))) return "♯5";
    if (iv === 3 && /7#9/.test(q)) return "♯9";
    if (iv === 6 && /#11/.test(q)) return "♯11";
    if (iv === 6 && /m7b5|dim/.test(q)) return "♭5";
    return map[iv];
  }
  var notes = function (f) { return f.map(function (x, i) { return x >= 0 ? OPEN[i] + x : null; }); };
  var fstr = function (f) {
    var big = f.some(function (x) { return x > 9; });
    return f.map(function (x) { return x < 0 ? "x" : String(x); }).join(big ? " " : "");
  };
  var pos = function (f) { var p = f.filter(function (x) { return x > 0; }); return p.length ? Math.min.apply(null, p) : 0; };
  /* How many fingers a grip really needs, and whether a hand can hold it.
     The frets in use take finger 1, 2, 3, 4 lowest first. At one fret a finger may lie
     across several strings, but only across strings that are silent or stopped further
     up the neck: a string it crossed lower down would sound from under the finger
     instead. Barring is a choice, not a must. The first finger lies right across the
     neck - that is how the index takes the 8th string with the chord above it - while
     the others reach about four strings. (6 December 2026: the old count called every
     pressed string a finger and threw out any barre that crossed a silent string, so
     the arrows never offered the shapes that use the two low strings.) */
  function fingersOf(f) {
    var pressed = [];
    f.forEach(function (x, i) { if (x > 0) pressed.push([i, x]); });
    if (!pressed.length) return 0;
    var frets = [];
    pressed.forEach(function (p) { if (frets.indexOf(p[1]) < 0) frets.push(p[1]); });
    frets.sort(function (a, b) { return a - b; });
    var n = 0;
    frets.forEach(function (fr) {
      var idx = pressed.filter(function (p) { return p[1] === fr; }).map(function (p) { return p[0]; });
      var wide = fr === frets[0], i = 0;
      while (i < idx.length) {
        var j = i;
        while (j + 1 < idx.length) {
          var a = idx[j], b = idx[j + 1], can = true;
          for (var k = a + 1; k < b; k++) if (!(f[k] < 0 || f[k] > fr)) { can = false; break; }
          if (!can || (!wide && b - idx[i] > 3)) break;
          j++;
        }
        n++; i = j + 1;
      }
    });
    return n;
  }
  /* How contorted a shape is: a finger lying across strings with a string stopped
     higher up inside its span is an arch - the next finger has to come down over it.
     Once is ordinary; twice, or an arch under a finger that is not the first, is the
     kind of shape he cannot actually get his hand into, so it goes last in the list. */
  function arches(f) {
    var pressed = [];
    f.forEach(function (x, i) { if (x > 0) pressed.push([i, x]); });
    if (!pressed.length) return 0;
    var frets = [];
    pressed.forEach(function (p) { if (frets.indexOf(p[1]) < 0) frets.push(p[1]); });
    frets.sort(function (a, b) { return a - b; });
    var n = 0;
    frets.forEach(function (fr) {
      var idx = pressed.filter(function (p) { return p[1] === fr; }).map(function (p) { return p[0]; });
      if (idx.length < 2) return;
      for (var j = 0; j + 1 < idx.length; j++)
        for (var k = idx[j] + 1; k < idx[j + 1]; k++)
          if (f[k] > fr) n += (fr === frets[0] ? 1 : 2);
    });
    return n;
  }
  function holdable(f) {
    var fr = f.filter(function (x) { return x > 0; });
    if (fr.length && Math.max.apply(null, fr) - Math.min.apply(null, fr) > (Math.min.apply(null, fr) >= 7 ? 4 : 3)) return false;
    return fingersOf(f) <= 4;
  }
  function ordinal(n) { var s = ["th", "st", "nd", "rd"], v = n % 100; return n + (s[(v - 20) % 10] || s[v] || s[0]); }
  /* what each string is called, worked out from the tuning, so an 8-string
     page says "low A" and "low B" where a six-string says "low E" */
  var LET = ["C", "C\u266f", "D", "E\u266d", "E", "F", "F\u266f", "G", "A\u266d", "A", "B\u266d", "B"];
  var SIX = ["low E", "A", "D", "G", "B", "high E"];
  var SNAME = OPEN.map(function (m, i) {
    var k = i - (OPEN.length - 6);
    return k >= 0 ? SIX[k] : "low " + LET[m % 12];
  });
  var EXTRA = Math.max(0, NSTR - 6);          // the low strings a six-string hasn't got
  function describe(f) {
    var p = pos(f), lo = f.findIndex(function (x) { return x >= 0; });
    var top = Math.max.apply(null, f), opens = f.some(function (x) { return x === 0; });
    if (!p) return "Open position";
    var fr = top > p ? ordinal(p) + "–" + ordinal(top) + " fret" : ordinal(p) + " fret";
    return "Bass on the " + SNAME[lo] + " string, " + fr + (opens ? ", with open strings" : "");
  }
  function describeDeep(f, f0) {
    var a = notes(f).filter(function (m) { return m !== null; });
    var b = notes(f0).filter(function (m) { return m !== null; });
    var oct = Math.round((Math.min.apply(null, b) - Math.min.apply(null, a)) / 12);
    var lo = f.findIndex(function (x) { return x >= 0; });
    return "The whole chord down here, bass " + (oct === 1 ? "an octave" : oct + " octaves")
      + " lower on the " + SNAME[lo] + " string" + (pos(f) ? ", " + ordinal(pos(f)) + " fret" : ", open");
  }

  /* the diagram, drawn the way the arrangement pages draw theirs */
  function barreOf(f) {
    var fr = [];
    f.forEach(function (x, i) { if (x > 0) fr.push([x, i]); });
    if (fr.length < 3) return null;
    var lo = Math.min.apply(null, fr.map(function (p) { return p[0]; }));
    var at = fr.filter(function (p) { return p[0] === lo; }).map(function (p) { return p[1]; });
    if (at.length < 2) return null;
    var a = at[0], b = at[at.length - 1];
    for (var k = a; k <= b; k++) if (f[k] < lo) return null;
    if (b - a < 2) return null;
    return [lo, a, b];
  }
  function chordSVG(f, name, degs) {
    var played = f.filter(function (x) { return x > 0; });
    var minF = played.length ? Math.min.apply(null, played) : 1, maxF = played.length ? Math.max.apply(null, played) : 1;
    var start = maxF <= 5 ? 1 : minF, rows = Math.max(4, maxF - start + 1);
    var SW = 14, FH = 16, L = 12, T = 17, W = L + (NSTR - 1) * SW + 26, H = T + rows * FH + 17, g = "", r = rootPc(name), i, k;
    for (i = 0; i < NSTR; i++) g += '<line class="str" x1="' + (L + i * SW) + '" y1="' + T + '" x2="' + (L + i * SW) + '" y2="' + (T + rows * FH) + '"/>';
    for (k = 0; k <= rows; k++) {
      var y = T + k * FH;
      g += (k === 0 && start === 1) ? '<line class="nut" x1="' + (L - 1) + '" y1="' + y + '" x2="' + (L + (NSTR - 1) * SW + 1) + '" y2="' + y + '"/>'
        : '<line class="frt" x1="' + L + '" y1="' + y + '" x2="' + (L + (NSTR - 1) * SW) + '" y2="' + y + '"/>';
    }
    if (start > 1) g += '<text class="fno" x="' + (L + (NSTR - 1) * SW + 9) + '" y="' + (T + FH * 0.72) + '">' + start + "fr</text>";
    var bar = barreOf(f);
    if (bar) { var by = T + (bar[0] - start + 0.5) * FH; g += '<rect class="bar" x="' + (L + bar[1] * SW - 5.5) + '" y="' + (by - 5.5) + '" width="' + ((bar[2] - bar[1]) * SW + 11) + '" height="11" rx="5.5"/>'; }
    f.forEach(function (x, i) {
      var cx = L + i * SW;
      if (x < 0) { g += '<text class="mute" x="' + cx + '" y="' + (T - 6) + '">×</text>'; return; }
      var m = OPEN[i] + x, iv = r === null ? null : ((m - r) % 12 + 12) % 12;
      var lab = degs && degs[m % 12] ? degs[m % 12] : (iv === null ? "" : degLabel(iv, name));
      if (x === 0) g += '<circle class="open" cx="' + cx + '" cy="' + (T - 9) + '" r="3.6"/>';
      else {
        var onBar = bar && x === bar[0] && i >= bar[1] && i <= bar[2];
        if (!onBar || iv === 0) g += '<circle class="' + (iv === 0 ? "root" : "dot") + '" cx="' + cx + '" cy="' + (T + (x - start + 0.5) * FH) + '" r="5.4"/>';
      }
      if (lab) g += '<text class="deg" x="' + cx + '" y="' + (H - 4) + '">' + lab + "</text>";
    });
    var el = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    el.setAttribute("class", "dg"); el.setAttribute("viewBox", "0 0 " + W + " " + H); el.setAttribute("role", "img");
    el.setAttribute("aria-label", disp(name) + ", " + fstr(f));
    el.innerHTML = g;
    return el;
  }

  /* the same notes elsewhere on the neck */
  function sameChord(f0, near) {
    var n0 = notes(f0), have = n0.filter(function (m) { return m !== null; });
    var pcs = {}; have.forEach(function (m) { pcs[m % 12] = 1; });
    var npc = Object.keys(pcs).length, bass = Math.min.apply(null, have) % 12, top0 = Math.max.apply(null, have), cnt = have.length;
    var opens0 = f0.some(function (x) { return x === 0; });
    var opt = OPEN.map(function (o) {
      var a = [-1];
      for (var fr = 0; fr <= TOPF; fr++) if (pcs[(o + fr) % 12]) a.push(fr);
      return a;
    });
    var out = [], f = [0, 0, 0, 0, 0, 0];
    // The search drops a branch as soon as check() could no longer pass it. Each test here is one of check()'s own,
    // applied early: the four-fret span, at most one muted string inside the grip, no more sounding strings than
    // allowed, and enough strings left for the chord's missing notes. (Without them the search tried every fret on
    // every string for every diagram on the page, and the page crawled, worst of all on eight strings.)
    var need = 0, pcBit = OPEN.map(function (o, i) { return opt[i].map(function (x) { return x < 0 ? 0 : 1 << ((o + x) % 12); }); });
    Object.keys(pcs).forEach(function (k) { need |= 1 << (+k); });
    function bits(v) { var c = 0; while (v) { v &= v - 1; c++; } return c; }
    var cap6 = 6;   // a full six-string grip is fine whatever the page's own grip holds
    (function rec(i, lo, hi, got, nOn, first, prev, inner) {
      if (i === NSTR) { check(f.slice()); return; }
      var left = NSTR - i - 1;
      for (var j = 0; j < opt[i].length; j++) {
        var x = opt[i][j], l = lo, h = hi, g = got, n = nOn, fs = first, pv = prev, inn = inner;
        if (x >= 0) {
          if (x > 0) { if (x < l) l = x; if (x > h) h = x; if (h - l > 4) continue; }
          if (n >= 1) {
            var gap = i - pv - 1;
            if (!(n === 1 && EXTRA && fs < EXTRA && i - fs <= EXTRA + 2)) inn += gap;
            if (inn > 1) continue;
          } else fs = i;
          n++; pv = i; g |= pcBit[i][j];
          if (n > ((EXTRA && fs < EXTRA) ? NSTR : cap6)) continue;
        }
        if (bits(need & ~g) > left) continue;
        f[i] = x; rec(i + 1, l, h, g, n, fs, pv, inn);
      }
    })(0, 99, 0, 0, 0, -1, -1, 0);
    function check(f) {
      var ns = notes(f), on = [];
      ns.forEach(function (m, i) { if (m !== null) on.push(i); });
      var low8 = EXTRA && on[0] < EXTRA;                // bass down on the 7th or 8th string
      if (on.length < Math.max(3, Math.min(cnt, 4) - 1)
          || on.length > (low8 ? NSTR : 6)) return;
      var got = {}; ns.forEach(function (m) { if (m !== null) got[m % 12] = 1; });
      if (Object.keys(got).length !== npc) return;
      var low = Math.min.apply(null, ns.filter(function (m) { return m !== null; }));
      if (low % 12 !== bass) return;
      // a bass way down on one of the extra strings with the chord up top is
      // how an 8-string is played, so the gap under the chord doesn't count
      var body = (EXTRA && on[0] < EXTRA && on.length > 1 && on[1] - on[0] <= EXTRA + 2) ? 1 : 0;
      var inner = 0;
      for (var s = on[body]; s <= on[on.length - 1]; s++) if (f[s] < 0) inner++;
      if (inner > 1) return;
      var fr = f.filter(function (x) { return x > 0; });
      var hasOpen = f.some(function (x) { return x === 0; });
      if (!fr.length) return;
      var lo = Math.min.apply(null, fr), hi = Math.max.apply(null, fr);
      // an open low A or B under a grip up the neck is the point of the extra
      // strings, so that one doesn't count as an open-string grip
      var openHi = f.some(function (x, i) { return x === 0 && i >= EXTRA; });
      if (openHi && !opens0 && hi > 4) return;
      // open strings belong with a grip down by the nut: an open string under a hand at the 10th or 17th fret is no way to hold a chord
      if (openHi && hi > 7) return;
      if (hi - lo > (lo >= 7 ? 4 : 3)) return;
      if (fingersOf(f) > 4) return;
      // eight strings, his rule (17 December 2026): the low strings can be barred, but not all eight strings at once,
      // and not a barre on the low strings while a finger reaches up the neck on the high E or B
      if (EXTRA) {
        // and the two low strings are held down near the nut or the middle of the neck, not up past the 12th fret
        if (f.some(function (x, i) { return i < EXTRA && x > 12; })) return;
        var lowAt = f.some(function (x, i) { return i < EXTRA && x === lo; });
        var topF = f.slice(NSTR - 2).filter(function (x) { return x > 0; });
        if (lowAt && topF.some(function (x) { return x === lo || x - lo >= 3; })) return;
      }
      if (fstr(f) === fstr(f0)) return;
      var p = lo, d = near.reduce(function (s, q) { return s + q[1] * Math.abs(p - q[0]); }, 0);
      var topN = Math.max.apply(null, ns.filter(function (m) { return m !== null; }));
      // a grip that reaches the extra low strings is worth seeing, so it is
      // not pushed down the list the way an ordinary open-string grip is
      var deep = EXTRA && on[0] < EXTRA;
      // the chord held with its own bass an octave further down, on a string a
      // six-string guitar has not got. That is the whole point of the instrument, so
      // it keeps a place in the arrows however far from the hand's own position it is.
      var deeper = deep && low < Math.min.apply(null, have);
      var score = d - 0.35 * on.length + (topN === top0 ? -0.6 : 0) + (openHi ? 0.8 : 0)
        + (inner ? 0.4 : 0) + 0.15 * (hi - lo) + (deep ? -1.1 : 0)
        + 0.9 * arches(f) + 0.3 * fingersOf(f);
      // a barre with fingers stopping strings above it is the plainest grip there is: only an arch made by a
      // finger that is not the barre counts against a grip here
      var a2 = arches(f), aLow = 0;
      (function () { var on1 = [], m1 = 99; f.forEach(function (x, i) { if (x > 0) { on1.push(i); if (x < m1) m1 = x; } });
        var at = on1.filter(function (i) { return f[i] === m1; });
        for (var u = 0; u + 1 < at.length; u++) for (var v = at[u] + 1; v < at[u + 1]; v++) if (f[v] > m1) aLow++; })();
      var q = -0.8 * on.length + 0.15 * (hi - lo) + 0.9 * (a2 - aLow) + 0.1 * aLow + 0.3 * fingersOf(f) + (openHi ? 0.8 : 0)
        + (inner ? 0.6 : 0) + (topN === top0 ? -0.2 : 0) + 0.02 * d;
      var mids = ns.filter(function (m) { return m !== null; }).sort(function (a, b) { return a - b; });
      out.push({ f: f, score: score, q: q, p: p, hi: hi, deeper: deeper, deep: deep, low: low, mids: mids, bassStr: on[0] });
    }
    /* Only grips that are really another voicing. His rule, 17 December 2026: the arrows are for the chord
       voiced differently across the fretboard, never the same grip with a finger taken off or put on.
       Two grips are the same voicing when the notes of one are all in the other, or when they share
       three notes in four; of those only the best is kept, and none that is the page's own grip again.
       Then one grip for each stretch of the neck and each part of the strings (the bass strings or the
       top ones), laid out from the nut upward, so stepping through them walks up the neck. */
    function sameVoicing(a, b) {
      // the same notes somewhere else on the neck are another place to play it; near the same place they are the same grip
      if (Math.abs(a.p - b.p) > 3) return false;
      var A = a.mids, B = b.mids, inter = 0, j = 0;
      for (var i = 0; i < A.length; i++) { while (j < B.length && B[j] < A[i]) j++; if (j < B.length && B[j] === A[i]) inter++; }
      var small = Math.min(A.length, B.length);
      return inter === small || inter / small >= 0.75;
    }
    var own = { mids: notes(f0).filter(function (m) { return m !== null; }).sort(function (a, b) { return a - b; }), p: pos(f0) };
    out.sort(function (a, b) { return a.q - b.q; });
    var fam = [];
    out.forEach(function (o) {
      if (sameVoicing(o, own)) return;
      if (fam.some(function (k) { return sameVoicing(o, k); })) return;
      fam.push(o);
    });
    var band = function (o) { return Math.floor(o.p / 3); };
    var part = function (o) { return o.deep ? "d" : (o.bassStr - EXTRA <= 1 ? "b" : "t"); };
    var seenB = {}, spread = [];
    fam.forEach(function (o) {
      var k = band(o) + part(o);
      if (seenB[k]) return;
      seenB[k] = 1; spread.push(o);
    });
    var keep = [], lim = EXTRA ? 10 : 8;
    // on eight strings, first the chord with its bass down on the extra strings (at most two), then up the neck
    var dd = spread.filter(function (o) { return o.deep; }).sort(function (a, b) { return a.low - b.low || a.q - b.q; }).slice(0, EXTRA ? 2 : 0);
    var rest = spread.filter(function (o) { return dd.indexOf(o) < 0 && !o.deep; });
    // the best of them if there are too many, then in order up the neck
    rest = rest.slice(0, lim - dd.length).sort(function (a, b) { return a.p - b.p || a.hi - b.hi; });
    keep = dd.concat(rest);
    return keep.map(function (o) { return { name: null, f: o.f, why: o.deeper ? describeDeep(o.f, f0) : describe(o.f) }; });
  }

  /* the same grip with one of the extra low strings under it.
     The point of the 8th and 7th string is not a new shape: it is the grip he
     already knows with a bass a long way below it. These come first in the
     arrows, before the other places on the neck, so they are easy to find.
     Only what the hand can really hold: the open string, or a fret at or under
     the grip's lowest, where the index can take it. */
  var IVNAME = { 0: "the root", 2: "the 9th", 3: "the 3rd", 4: "the 3rd", 5: "the 4th",
                 7: "the 5th", 9: "the 6th", 10: "the 7th", 11: "the 7th" };
  function lowAdds(f0, name) {
    if (!EXTRA) return [];
    var r = rootPc(name);
    if (r === null) return [];
    var on = [], i;
    for (i = 0; i < NSTR; i++) if (f0[i] >= 0) on.push(i);
    if (!on.length || on[0] < EXTRA) return [];          // already down there
    var fr0 = f0.filter(function (x) { return x > 0; });
    var lo0 = fr0.length ? Math.min.apply(null, fr0) : 0;
    var hi0 = fr0.length ? Math.max.apply(null, fr0) : 0;
    var bass0 = (OPEN[on[0]] + f0[on[0]]) % 12;
    var have = {}, lowest = 999;
    notes(f0).forEach(function (m) { if (m !== null) { have[m % 12] = 1; lowest = Math.min(lowest, m); } });
    var out = [];
    for (var s = EXTRA - 1; s >= 0; s--) {               // the 7th string, then the 8th
      if (on[0] - s > EXTRA + 2) continue;               // too wide a gap to damp
      for (var fr = 0; fr <= 12; fr++) {
        if (OPEN[s] + fr >= lowest) continue;            // it has to be under the chord
        var pc = (OPEN[s] + fr) % 12, iv = (pc - r + 12) % 12;
        if (!(iv in IVNAME)) continue;                   // nothing under it that grates
        // held down: a note of the chord, or the root, the 5th, the 9th, the 6th.
        // open: anything the ear takes, since a ringing low A or B under a chord it
        // doesn't belong to often works - his own finding, and it costs no finger.
        if (fr > 0 && !have[pc] && iv !== 0 && iv !== 7 && iv !== 2 && iv !== 9) continue;
        if (fr > 0) {
          if (!fr0.length || fr > lo0) continue;         // the index has to take it
          if (hi0 - fr > (fr >= 7 ? 4 : 3)) continue;    // and the hand has to span it
          var nf = f0.slice(); nf[s] = fr;
          var at = []; nf.forEach(function (x, k) { if (x === fr) at.push(k); });
          var held = nf.filter(function (x) { return x > 0; }).length;
          if (held - (at.length > 1 ? at.length - 1 : 0) > 4) continue;
        }
        var f = f0.slice(); f[s] = fr;
        var what = IVNAME[iv] + (have[pc] ? "" : " as a pedal");
        var kind = iv === 0 ? 0 : pc === bass0 ? 1 : iv === 7 ? 2 : have[pc] ? 3 : 4;
        out.push({
          name: null, f: f, _k: [kind, fr ? 1 : 0, EXTRA - s],
          why: "With " + what + " under it: " +
               (fr ? ordinal(fr) + " fret of the " + SNAME[s] : "the open " + SNAME[s]) + " string"
        });
      }
    }
    out.sort(function (a, b) { return a._k[0] - b._k[0] || a._k[1] - b._k[1] || a._k[2] - b._k[2]; });
    var keep = [], seen = {};
    out.forEach(function (o) {
      var pc = null; o.f.forEach(function (x, k) { if (k < EXTRA && x >= 0) pc = (OPEN[k] + x) % 12; });
      if (seen[pc] || keep.length >= 1) return;
      seen[pc] = 1; keep.push(o);
    });
    return keep;
  }

  /* the other chords the page suggests for this bar (its compendium's chord options) */
  var CP = null;
  try { var cpEl = document.getElementById("cp-data"); if (cpEl) CP = JSON.parse(cpEl.textContent); } catch (e) { CP = null; }
  var D = (typeof DATA !== "undefined") ? DATA : null; // eslint-disable-line no-undef
  function pageOptions(step, k, nChords) {
    var out = [];
    if (!CP || !CP.opts || !D || !D.tracks) return out;
    var m = /^fs-(.+)-(\d+)-(\d+)$/.exec((step.getAttribute("data-mark") || "").split(" ")[0]);
    if (!m) return out;
    var T = D.tracks.filter(function (t) { return (t.key || "full") === m[1]; })[0];
    var B = T && T.bars && T.bars[+m[2]];
    if (!B) return out;
    var row = CP.opts.filter(function (o) { return o.bar === B.label; })[0];
    if (!row) return out;
    var groups = {}, order = [];
    (row.opts || []).forEach(function (o) {
      if (!o.ch || o.ch.length !== nChords || !o.f || !o.f[k]) return;
      if ((o.rub || []).length) return;
      var g = o.grp || "";
      if (!groups[g]) { groups[g] = []; order.push(g); }
      groups[g].push({ name: plain(o.ch[k][0]), f: pad(o.f[k]), why: o.why || "" });
    });
    // a few of each kind: other colors, stand-ins, darker chords, bass moves
    for (var r = 0; out.length < 6 && r < 6; r++) order.forEach(function (g) { if (out.length < 6 && groups[g][r]) out.push(groups[g][r]); });
    return out;
  }

  /* what used to be in this bar.
     A chord the arrangement replaced never disappears: the page already records every
     one of them (cp-data.replaced, bar by bar, with the grips), and this puts them
     back under the diagram they belonged to, first in the arrows. His rule, 6 December
     2026, after bar 24 of Я вас любил gave its last beat to a bass run and there was
     no way to see the chord that had been there. */
  function wasHere(step, k) {
    var out = [];
    if (!CP || !CP.replaced || !D || !D.tracks) return out;
    var m = /^fs-(.+)-(\d+)-(\d+)$/.exec((step.getAttribute("data-mark") || "").split(" ")[0]);
    if (!m) return out;
    var T = D.tracks.filter(function (t) { return (t.key || "full") === m[1]; })[0];
    var B = T && T.bars && T.bars[+m[2]];
    if (!B) return out;
    var rows = CP.replaced.filter(function (r) {
      return String(r.where || "").replace(/^Bars?\s+/, "").split(/[\u2013\u2014-]/)[0].trim() === String(B.label);
    });
    if (!rows.length) return out;
    // the chords the bar holds now, in order
    var now = [];
    (B.items || []).forEach(function (it) {
      if (it && (it[0] === "C" || it[0] === "K" || it[0] === "T") && it[2] && it[2].length) now.push({ name: plain(it[1]), f: it[2] });
    });
    rows.forEach(function (r) {
      var old = [];
      (r.chords || []).forEach(function (bar) { (bar || []).forEach(function (c) { if (c && c.f) old.push({ name: plain(c.c), f: pad(c.f) }); }); });
      var why = r.title || "";
      old.forEach(function (o, j) {
        var here = now[k];
        var gone = !now.some(function (c) { return c.name === o.name; });
        // the same chord, held another way -> under its own diagram
        if (here && here.name === o.name && j === k && fstr(o.f) !== fstr(here.f)) {
          out.push({ name: null, f: o.f, was: 1, why: "The grip that was here before" + (why ? ": " + why : "") });
        } else if (gone && k === 0) {
          // a chord the bar no longer has -> under the bar's first diagram, by name
          out.push({ name: o.name, f: o.f, was: 1, why: "The chord that was here before: " + disp(o.name) + (why ? ". " + why : "") });
        }
      });
    });
    var seen = {}, keep = [];
    out.forEach(function (o) { var kk = (o.name || "") + fstr(o.f); if (seen[kk]) return; seen[kk] = 1; keep.push(o); });
    return keep.slice(0, 4);
  }

  /* the low version of the whole progression, when the page gives one */
  function lowOption(step, k) {
    if (!D || !D.tracks) return null;
    var m = /^fs-(.+)-(\d+)-(\d+)$/.exec((step.getAttribute("data-mark") || "").split(" ")[0]);
    if (!m) return null;
    var T = D.tracks.filter(function (t) { return (t.key || "full") === m[1]; })[0];
    var B = T && T.bars && T.bars[+m[2]];
    if (!B || !B.low || !B.low.grips || !B.low.grips[k]) return null;
    return { name: plain(B.low.grips[k][0]), f: pad(B.low.grips[k][1]), why: B.low.why || "Low option: the whole progression lower on the neck", low: m[1] + ":" + B.low.g };
  }

  /* a soft plucked strum, so the new grip can be heard at once */
  var AC = null;
  function strum(f) {
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      if (AC.state === "suspended") AC.resume();
      var t0 = AC.currentTime + 0.02;
      notes(f).forEach(function (m, i) {
        if (m === null) return;
        var hz = 440 * Math.pow(2, (m - 69) / 12), sr = AC.sampleRate, len = Math.floor(sr * 2.2);
        var buf = AC.createBuffer(1, len, sr), d = buf.getChannelData(0), P = Math.round(sr / hz), ring = new Float32Array(P);
        for (var j = 0; j < P; j++) ring[j] = Math.random() * 2 - 1;
        var idx = 0, prev = 0;
        for (var n = 0; n < len; n++) {
          var cur = ring[idx], nx = ring[(idx + 1) % P];
          var v = 0.4985 * (cur + nx); ring[idx] = v; idx = (idx + 1) % P;
          prev = prev * 0.25 + v * 0.75; d[n] = prev;
        }
        var src = AC.createBufferSource(), g = AC.createGain();
        src.buffer = buf; g.gain.value = 0.22;
        src.connect(g); g.connect(AC.destination);
        src.start(t0 + i * 0.035);
      });
    } catch (e) { /* no sound here */ }
  }

  function load() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } }
  function save(o) { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) { /* storage unavailable */ } }

  function setup() {
    var steps = Array.prototype.slice.call(document.querySelectorAll(".step")).filter(function (s) {
      return !s.classList.contains("is-run") && s.querySelector(":scope > svg.dg") && parse(s.querySelector(":scope > svg.dg"));
    });
    if (!steps.length) return false;
    var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    var saved = load(), groups = {};
    // which chord of its bar each diagram is: the n-th chord diagram among the bar's steps
    var perBar = {};
    steps.forEach(function (s) {
      var m = /^fs-(.+)-(\d+)-(\d+)$/.exec((s.getAttribute("data-mark") || "").split(" ")[0])   // a diagram that goes on into later bars keeps its first bar's mark first;
      var key = m ? m[1] + "-" + m[2] : null;
      s.__ffBar = key; s.__ffK = key ? (perBar[key] = (perBar[key] || 0) + 1) - 1 : 0;
    });
    steps.forEach(function (step, si) {
      var svg0 = step.querySelector(":scope > svg.dg"), g0 = parse(svg0);
      var sn = step.querySelector(".sn"), sub = step.querySelector(".sub");
      var name0 = sn ? sn.textContent : g0.name, sub0 = sub ? sub.textContent : "";
      // the chord tone each pitch is in the page's own drawing
      var degs = {};
      Array.prototype.forEach.call(svg0.querySelectorAll("text.deg"), function (t) {
        var i = Math.round((parseFloat(t.getAttribute("x")) - 12) / 14);
        if (i >= 0 && i < NSTR && g0.f[i] >= 0) degs[(OPEN[i] + g0.f[i]) % 12] = t.textContent;
      });
      var list = null, idx = 0, mark = step.getAttribute("data-mark") || String(si);
      function build() {
        if (list) return list;
        var near = [];
        var pv = steps[si - 1] && parse(steps[si - 1].querySelector(":scope > svg.dg"));
        var nx = steps[si + 1] && parse(steps[si + 1].querySelector(":scope > svg.dg"));
        if (pv) near.push([pos(pv.f), 1]);
        if (nx) near.push([pos(nx.f), 0.6]);
        near.push([pos(g0.f), 0.25]);
        var nChords = step.__ffBar ? perBar[step.__ffBar] : 1;
        var lo = lowOption(step, step.__ffK);
        list = [{ name: null, f: g0.f, why: "" }].concat(wasHere(step, step.__ffK), lo ? [lo] : [],
          sameChord(g0.f, near), pageOptions(step, step.__ffK, nChords));
        // (the same grip with a low string added under it is no longer offered: one finger put on or taken off
        // is the same chord, not another way to play it. His rule, 17 December 2026.)
        // never the same grip twice in one list
        var seenF = {};
        list = list.filter(function (o) { var kk = (o.name || "") + "|" + fstr(o.f); if (seenF[kk]) return false; seenF[kk] = 1; return true; });
        return list;
      }
      var box = document.createElement("div");
      box.className = "ffg";
      box.innerHTML = '<button type="button" aria-label="Another way to play it, back">‹</button><span class="ffg-n"></span><button type="button" aria-label="Another way to play it">›</button>';
      var why = document.createElement("span"); why.className = "ffg-why";
      (sub || svg0).insertAdjacentElement("afterend", box);
      box.insertAdjacentElement("afterend", why);
      var num = box.querySelector(".ffg-n");
      num.textContent = "1";
      function show(i, sound) {
        build();
        idx = (i + list.length) % list.length;
        var o = list[idx], cur = step.querySelector(":scope > svg.dg");
        var el = idx === 0 ? svg0 : chordSVG(o.f, o.name || plain(g0.name), o.name ? null : degs);
        if (cur !== el) cur.replaceWith(el);
        if (sn) sn.textContent = o.name ? disp(o.name) : name0;
        if (sub) sub.textContent = idx === 0 ? sub0 : fstr(o.f);
        step.classList.toggle("ff-alt", idx > 0);
        step.classList.toggle("ff-low", !!o.low);
        why.classList.toggle("low", !!o.low);
        why.classList.toggle("was", !!o.was);
        if (idx > 0) step.setAttribute("data-ff-alt", "1"); else step.removeAttribute("data-ff-alt");
        num.textContent = (idx + 1) + "/" + list.length;
        why.textContent = idx === 0 ? "" : (o.low || o.was) ? o.why : (o.name ? "Another chord: " + o.why : o.why);
        if (sound) strum(o.f);
      }
      // the low option belongs to a whole progression: the other diagrams of its group follow
      function follow(was) {
        var now = list[idx].low || "", before = was || "";
        if (now) (groups[now] || []).forEach(function (h) { if (h.self !== step) h.set(true); });
        else if (before) (groups[before] || []).forEach(function (h) { if (h.self !== step) h.set(false); });
      }
      function pick(i) { var was = list && list[idx] ? list[idx].low : ""; show(i, true); remember(); follow(was); }
      box.querySelectorAll("button")[0].addEventListener("click", function (e) { e.stopPropagation(); pick(idx - 1); });
      box.querySelectorAll("button")[1].addEventListener("click", function (e) { e.stopPropagation(); pick(idx + 1); });
      var lo0 = lowOption(step, step.__ffK);
      if (lo0) (groups[lo0.low] = groups[lo0.low] || []).push({ self: step, set: function (on) { build(); var j = on ? 1 : 0; if (on ? !list[idx].low : list[idx].low) { show(j, false); remember(); } } });
      function remember() { var o = load(); if (idx) o[mark] = fstr(list[idx].f) + "|" + (list[idx].name || ""); else delete o[mark]; save(o); }
      if (saved[mark]) {
        build();
        var want = saved[mark];
        for (var j = 1; j < list.length; j++) if (fstr(list[j].f) + "|" + (list[j].name || "") === want) { show(j, false); break; }
      } else {
        // the count shows once the list is known. The list is only worked out for diagrams on or near the screen:
        // working it out for every diagram of a long page kept a phone busy for minutes and made playing stutter
        lazy(step, function () { build(); num.textContent = "1/" + list.length; });
      }
    });
    return true;
  }
  var idle = window.requestIdleCallback || function (fn) { return setTimeout(fn, 200); };
  var lazyFns = [], lazyIO = null;
  function lazy(el, fn) {
    if (!window.IntersectionObserver) { idle(fn); return; }
    if (!lazyIO) lazyIO = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        lazyIO.unobserve(e.target);
        for (var i = 0; i < lazyFns.length; i++) if (lazyFns[i][0] === e.target) { idle(lazyFns[i][1]); lazyFns.splice(i, 1); break; }
      });
    }, { rootMargin: "900px 0px" });
    lazyFns.push([el, fn]); lazyIO.observe(el);
  }
  // the page draws its diagrams itself, sometimes a moment after loading: wait for them
  var tries = 0;
  function go() { if (!setup() && ++tries < 20) setTimeout(go, 250); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { setTimeout(go, 0); });
  else setTimeout(go, 0);
})();
