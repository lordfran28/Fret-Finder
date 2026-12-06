/* Fret Finder: a run reads as one run.

   A run that crosses a bar line is drawn in two diagrams, and each of them used to start
   its numbering again at 1, so a five-note run came out as "1 2 3", then "1", then "1 2".
   His words, 6 December 2026: "sometimes you have random diagrams with a single note on it
   and you call that a run… it's confusing and hard to read and I end up not incorporating it."

   Here the numbering carries straight through the whole run, the diagrams after the first say
   so, and a lone note that is nobody's continuation stops calling itself a run. Nothing moves
   and no note changes: this only renumbers what the page has already drawn. */
(function () {
  "use strict";

  var css = [
    ".step.is-run.ff-cont .tag{opacity:.72}",
    ".step.is-run.ff-one .tag{letter-spacing:.06em}"
  ].join("\n");

  function stepsInOrder() {
    return Array.prototype.slice.call(document.querySelectorAll(".step"));
  }

  function barOf(st) { return st.closest(".fbar") || st.parentNode; }

  /* the runs that follow one another with nothing in between: one run, drawn in pieces */
  function chains(steps) {
    var out = [], cur = null;
    for (var i = 0; i < steps.length; i++) {
      var st = steps[i];
      if (!st.classList.contains("is-run")) { cur = null; continue; }
      if (cur && adjacent(cur[cur.length - 1], st)) { cur.push(st); continue; }
      cur = [st]; out.push(cur);
    }
    return out;
  }

  /* two run diagrams belong to one run when they sit side by side, in the same bar or in
     the one straight after it */
  function adjacent(a, b) {
    var ba = barOf(a), bb = barOf(b);
    if (ba === bb) return true;
    var n = ba.nextElementSibling;
    while (n && !n.classList.contains("fbar")) n = n.nextElementSibling;
    return n === bb;
  }

  function dotsOf(st) {
    var ns = Array.prototype.slice.call(st.querySelectorAll("svg text.rnum"));
    ns.sort(function (p, q) { return (parseInt(p.textContent, 10) || 0) - (parseInt(q.textContent, 10) || 0); });
    return ns;
  }

  /* the line under the diagram reads "1 G · 2 F · 3 D♯": renumber it the same way */
  function renumberSeq(st, from) {
    var seq = st.querySelector(".seq") || st.querySelector(".sub");
    if (!seq) return;
    var n = from;
    seq.textContent = seq.textContent.replace(/(^|·\s*)(\d+)(\s)/g, function (m, pre, d, post) {
      return pre + (n++) + post;
    });
  }

  /* a page whose every beat is its own figure says so, and nothing is joined there */
  function separate() {
    var m = document.querySelector('meta[name="ff-runs"]');
    return !!m && m.getAttribute("content") === "separate";
  }

  function run() {
    if (separate()) return true;
    var steps = stepsInOrder();
    if (!steps.length) return false;
    if (!document.getElementById("ff-runs-css")) {
      var s = document.createElement("style"); s.id = "ff-runs-css"; s.textContent = css;
      document.head.appendChild(s);
    }
    chains(steps).forEach(function (ch) {
      var n = 1, total = 0;
      ch.forEach(function (st) { total += dotsOf(st).length; });
      ch.forEach(function (st, k) {
        var ds = dotsOf(st), from = n;
        ds.forEach(function (t) { t.textContent = String(n++); });
        renumberSeq(st, from);
        if (k > 0) {
          st.classList.add("ff-cont");
          var sn = st.querySelector(".sn");
          if (sn && !/going on/.test(sn.textContent)) sn.textContent = "the same run, going on";
        }
      });
      if (total === 1) {
        var only = ch[0];
        only.classList.add("ff-one");
        var tag = only.querySelector(".tag"), sn2 = only.querySelector(".sn");
        if (tag && tag.textContent.trim().toUpperCase() === "RUN") tag.textContent = "NOTE";
        if (sn2 && /at a time/.test(sn2.textContent)) sn2.textContent = "one note";
        var t0 = dotsOf(only)[0];
        if (t0) t0.textContent = "";
        var sq = only.querySelector(".seq") || only.querySelector(".sub");
        if (sq) sq.textContent = sq.textContent.replace(/^\s*\d+\s*/, "");
      }
    });
    return true;
  }

  /* the page draws its diagrams a moment after loading, and again when a part opens */
  var tries = 0;
  function go() { if (!run() && ++tries < 24) setTimeout(go, 250); }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { setTimeout(go, 120); });
  else setTimeout(go, 120);
})();
