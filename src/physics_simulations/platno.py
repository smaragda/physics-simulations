"""Animace pohybu těles kreslená přímo v prohlížeči.

Do notebooku se přenesou jen souřadnice, ne vykreslené snímky. Animace je proto hned
připravená, plynulá a vejde se do limitu velikosti zprávy Jupyteru i u dlouhých simulací.
"""

import json
import uuid

import numpy as np

_SABLONA = """
<div id="__ID__" style="max-width:720px">
  <canvas style="width:100%;display:block;background:#fff"></canvas>
  <div style="display:flex;gap:12px;align-items:center;padding:6px 0">
    <button type="button" style="width:80px">Pauza</button>
    <input type="range" min="0" step="any" value="0" aria-label="Čas" style="flex:1">
    <span style="min-width:80px;text-align:right;font-variant-numeric:tabular-nums"></span>
  </div>
</div>
<script>
(() => {
  const D = __DATA__, STOPA = 2000;
  function start(pokusu) {
    // Jupyter může skript spustit dřív, než výstup vloží do stránky.
    const koren = document.getElementById("__ID__");
    if (!koren) { if (pokusu > 0) setTimeout(() => start(pokusu - 1), 50); return; }
    const platno = koren.querySelector("canvas"), c = platno.getContext("2d");
    const tlacitko = koren.querySelector("button"), posuvnik = koren.querySelector("input");
    const popisek = koren.querySelector("span");
    const [x0, x1] = D.xlim, [y0, y1] = D.ylim, L = 40, P = 10, H = 10, S = 25;
    const m = Math.min((720 - L - P) / (x1 - x0), 460 / (y1 - y0));
    const sirka = 720, vyska = Math.max(60, m * (y1 - y0)) + H + S;
    const posun = (720 - L - P - m * (x1 - x0)) / 2;
    const X = x => L + posun + (x - x0) * m, Y = y => vyska - S - (y - y0) * m;
    platno.width = 2 * sirka; platno.height = 2 * vyska; c.scale(2, 2);
    const konec = D.t[D.t.length - 1];
    posuvnik.max = konec;

    function krok(rozsah) {
      const r = rozsah / 6, z = 10 ** Math.floor(Math.log10(r));
      return z * [1, 2, 5, 10].find(n => n * z >= r);
    }
    function mrizka() {
      c.lineWidth = 1; c.strokeStyle = "#e4e4e4"; c.fillStyle = "#666666";
      c.font = "11px sans-serif";
      const k = krok(Math.max(x1 - x0, y1 - y0));
      c.textAlign = "center";
      for (let i = Math.ceil(x0 / k); i * k <= x1; i++) {
        c.beginPath(); c.moveTo(X(i * k), Y(y0)); c.lineTo(X(i * k), Y(y1)); c.stroke();
        c.fillText(+(i * k).toPrecision(6), X(i * k), vyska - 8);
      }
      c.textAlign = "right";
      for (let i = Math.ceil(y0 / k); i * k <= y1; i++) {
        c.beginPath(); c.moveTo(X(x0), Y(i * k)); c.lineTo(X(x1), Y(i * k)); c.stroke();
        c.fillText(+(i * k).toPrecision(6), X(x0) - 6, Y(i * k) + 4);
      }
    }
    function kresli(cas) {
      c.clearRect(0, 0, sirka, vyska);
      mrizka();
      c.strokeStyle = "#191919"; c.lineWidth = 2;
      for (const cara of D.cary) {
        c.beginPath(); cara.forEach(([x, y]) => c.lineTo(X(x), Y(y))); c.stroke();
      }
      // Vzorky jsou v čase rozložené rovnoměrně, takže index lze spočítat přímo.
      const poloha = cas / konec * (D.t.length - 1);
      const i = Math.min(Math.floor(poloha), D.t.length - 2), w = poloha - i;
      for (const b of D.telesa) {
        const x = b.x[i] + w * (b.x[i + 1] - b.x[i]), y = b.y[i] + w * (b.y[i + 1] - b.y[i]);
        c.strokeStyle = c.fillStyle = b.barva;
        c.globalAlpha = 0.5; c.lineWidth = 1.2; c.beginPath();
        for (let j = Math.max(0, i - STOPA); j <= i; j++) c.lineTo(X(b.x[j]), Y(b.y[j]));
        c.lineTo(X(x), Y(y)); c.stroke();
        c.globalAlpha = 1; c.beginPath();
        c.arc(X(x), Y(y), Math.max(2, b.r * m), 0, 2 * Math.PI); c.fill();
      }
      posuvnik.value = cas;
      popisek.textContent = "t = " + cas.toFixed(2) + " s";
    }

    let cas = 0, minule = null, bezi = true;
    function nastav(stav) {
      bezi = stav; minule = null;
      tlacitko.textContent = bezi ? "Pauza" : "Přehrát";
      if (bezi) requestAnimationFrame(snimek);
    }
    function snimek(ted) {
      if (!bezi || !koren.isConnected) return;
      if (minule !== null) cas = Math.min(konec, cas + (ted - minule) / 1000);
      minule = ted;
      kresli(cas);
      if (cas >= konec) nastav(false); else requestAnimationFrame(snimek);
    }
    tlacitko.onclick = () => { if (!bezi && cas >= konec) cas = 0; nastav(!bezi); };
    posuvnik.oninput = () => { cas = +posuvnik.value; nastav(false); kresli(cas); };
    kresli(0);
    nastav(true);
  }
  start(100);
})();
</script>
"""


def _cisla(pole):
    return [float(f"{h:.5g}") for h in pole]


def animace_html(t, telesa, xlim, ylim, cary=()):
    """HTML s animací v reálném čase, tlačítkem Přehrát/Pauza a časovým posuvníkem.

    t       rovnoměrně rozložené časy od nuly
    telesa  seznam slovníků {"x": pole, "y": pole, "r": poloměr, "barva": "#rrggbb"}
    cary    pevné překážky, každá jako seznam bodů (x, y)
    """
    data = {
        "t": _cisla(t),
        "telesa": [
            {"x": _cisla(b["x"]), "y": _cisla(b["y"]), "r": b["r"], "barva": b["barva"]}
            for b in telesa
        ],
        "xlim": np.asarray(xlim, float).tolist(),
        "ylim": np.asarray(ylim, float).tolist(),
        "cary": [np.asarray(cara, float).tolist() for cara in cary],
    }
    html = _SABLONA.replace("__ID__", f"animace-{uuid.uuid4().hex}")
    return html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
