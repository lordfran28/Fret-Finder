/* Fret Finder: the words over the bar you are playing.

   His rule, from the first arrangement: the singing goes on top of each bar, so you always
   know where you are. The map and the play-through already show it; this puts it where the
   diagrams are, which is where the eyes actually go.

   The page carries the words for each bar in a small block of its own:

       <script type="application/json" id="ff-sing">{"5":"vieni alla fi-"}</script>

   keyed by the bar's number. A song with no block, or a bar with no words, gets nothing.
   Only songs whose words are in the public domain carry the block at all. */
(function () {
  "use strict";

  var css = [
    ".ff-sing{font-style:italic;font-size:.98rem;line-height:1.35;margin:.1rem 0 .45rem;",
    "opacity:.9;letter-spacing:.01em}",
    ".ff-sing b{font-style:normal;font-weight:600;opacity:.55;font-size:.74em;",
    "letter-spacing:.09em;text-transform:uppercase;margin-right:.45rem}"
  ].join("");

  function words() {
    var el = document.getElementById("ff-sing");
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }

  function run(W) {
    var bars = document.querySelectorAll(".fbar");
    if (!bars.length) return false;
    if (!document.getElementById("ff-sing-css")) {
      var s = document.createElement("style"); s.id = "ff-sing-css"; s.textContent = css;
      document.head.appendChild(s);
    }
    Array.prototype.forEach.call(bars, function (bar) {
      if (bar.querySelector(":scope > .ff-sing")) return;
      var btn = bar.querySelector(".ftop button.seek");
      if (!btn) return;
      var w = W[btn.textContent.trim()];
      if (!w) return;
      var d = document.createElement("div");
      d.className = "ff-sing";
      d.innerHTML = '<b>sing</b>';
      d.appendChild(document.createTextNode(w));
      var top = bar.querySelector(".ftop");
      if (top && top.nextSibling) bar.insertBefore(d, top.nextSibling);
      else bar.appendChild(d);
    });
    return true;
  }

  var W = words();
  if (!W) return;
  var tries = 0;
  function go() { if (!run(W) && ++tries < 24) setTimeout(go, 250); }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", function () { setTimeout(go, 120); });
  else setTimeout(go, 120);
})();
