"""Pružné a nepružné odrazy koule od podložky a dvou svislých stěn.

Mezi nárazy se koule pohybuje šikmým vrhem, takže okamžik dalšího nárazu lze spočítat
přesně a výsledek nezávisí na volbě časového kroku. Při nárazu se složka rychlosti kolmá
k překážce obrátí a vynásobí koeficientem restituce e:

    e = 1       dokonale pružný odraz, energie se zachovává
    0 < e < 1   nepružný odraz, při nárazu kolmo na překážku zbude z kinetické energie e²
    e = 0       dokonale nepružný odraz, kolmá složka rychlosti zanikne

Koule je hladká a nerotuje, odpor vzduchu a tření se zanedbávají.
"""

import math
from dataclasses import dataclass

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Circle

from . import platno
from .parametry import Parametry, parametr

NAZEV = "Pružné a nepružné odrazy"

# Nepružně odskakující koule vykoná v konečném čase nekonečně mnoho odrazů.
# Pod touto rychlostí odskoku [m/s] ji proto považujeme za ležící na podložce.
KLIDOVA_RYCHLOST = 1e-3
MAX_ODRAZU = 100_000

MODRA, ORANZOVA, TMAVA, SEDA, MRIZKA = "#257de0", "#f47230", "#191919", "#666666", "#e4e4e4"


@dataclass(frozen=True)
class Odrazy(Parametry):
    e_podlozka: float = parametr(0.8, "Koeficient restituce podložky", "", 0, 1)
    e_stena: float = parametr(0.8, "Koeficient restituce stěn", "", 0, 1)
    vyska: float = parametr(4.0, "Počáteční výška spodku koule", "m", 0, 1000)
    poloha: float = parametr(1.0, "Počáteční vodorovná poloha středu", "m", 0, 1000)
    rychlost: float = parametr(4.0, "Počáteční rychlost", "m/s", 0, 1000)
    uhel: float = parametr(30.0, "Úhel počáteční rychlosti od vodorovné", "°", -180, 180)
    g: float = parametr(9.81, "Tíhové zrychlení", "m/s²", 0, 1000)
    hmotnost: float = parametr(1.0, "Hmotnost koule", "kg", 1e-6, 1e6)
    polomer: float = parametr(0.2, "Poloměr koule", "m", 1e-3, 100)
    sirka: float = parametr(8.0, "Vzdálenost stěn", "m", 0.01, 1000)
    doba: float = parametr(10.0, "Doba simulace", "s", 0.01, 1000)

    def __post_init__(self):
        super().__post_init__()
        if self.sirka <= 2 * self.polomer:
            raise ValueError("Koule se mezi stěny nevejde: zvětšete vzdálenost stěn")
        if not self.polomer <= self.poloha <= self.sirka - self.polomer:
            raise ValueError(
                "Koule na začátku zasahuje do stěny: vodorovná poloha musí být "
                f"{self.polomer:g} až {self.sirka - self.polomer:g} m"
            )


@dataclass(frozen=True)
class Vysledek:
    """Průběh pohybu v zadaných časech; x a y jsou souřadnice středu koule."""

    parametry: Odrazy
    t: np.ndarray
    x: np.ndarray
    y: np.ndarray
    vx: np.ndarray
    vy: np.ndarray
    odrazy: list  # dvojice (čas, "podložka" nebo "stěna")

    @property
    def kineticka(self):
        return 0.5 * self.parametry.hmotnost * (self.vx**2 + self.vy**2)

    @property
    def potencialni(self):
        """Tíhová potenciální energie, nulová pro kouli ležící na podložce."""
        p = self.parametry
        return p.hmotnost * p.g * (self.y - p.polomer)

    @property
    def energie(self):
        return self.kineticka + self.potencialni


def _cas_do_podlozky(vyska, vy, g):
    """Čas, za který koule ve výšce `vyska` nad podložkou narazí do podložky."""
    if g == 0:
        return vyska / -vy if vy < 0 else math.inf
    odmocnina = math.sqrt(vy * vy + 2 * g * vyska)
    # Pro vy < 0 by se ve vzorci (vy + odmocnina) / g odečítala blízká čísla.
    return (vy + odmocnina) / g if vy >= 0 else 2 * vyska / (odmocnina - vy)


def simuluj(p=None, vzorku=None):
    """Spočítá pohyb koule a vrátí jej v `vzorku` rovnoměrně rozložených časech.

    Bez udání `vzorku` jich je aspoň 2001 a nejméně 100 na sekundu.
    """
    p = p or Odrazy()
    vzorku = vzorku or max(2001, math.ceil(100 * p.doba) + 1)
    leva, prava = p.polomer, p.sirka - p.polomer
    smer = math.radians(p.uhel)
    t, x, y = 0.0, p.poloha, p.polomer + p.vyska
    vx, vy = p.rychlost * math.cos(smer), p.rychlost * math.sin(smer)
    lezi = p.vyska == 0 and vy == 0
    useky, odrazy = [], []

    while True:
        # Úsek pohybu do dalšího nárazu: začátek, poloha, rychlost a svislé zrychlení.
        useky.append((t, x, y, vx, vy, 0.0 if lezi else -p.g))
        do_podlozky = math.inf if lezi else _cas_do_podlozky(y - p.polomer, vy, p.g)
        if vx > 0:
            do_steny = (prava - x) / vx
        elif vx < 0:
            do_steny = (leva - x) / vx
        else:
            do_steny = math.inf
        dt = min(do_podlozky, do_steny)
        if t + dt > p.doba:
            break
        if len(odrazy) >= MAX_ODRAZU:
            raise ValueError(
                f"Během simulace nastalo přes {MAX_ODRAZU} odrazů: zkraťte dobu simulace"
            )

        t += dt
        if do_podlozky <= do_steny:
            x += vx * dt
            y = p.polomer
            vy = -p.e_podlozka * (vy - p.g * dt)
            if p.g > 0 and p.e_podlozka < 1 and vy < KLIDOVA_RYCHLOST:
                vy, lezi = 0.0, True
            odrazy.append((t, "podložka"))
        else:
            x = prava if vx > 0 else leva
            if not lezi:
                y += vy * dt - 0.5 * p.g * dt * dt
                vy -= p.g * dt
            vx *= -p.e_stena
            odrazy.append((t, "stěna"))

    casy = np.linspace(0, p.doba, vzorku)
    useky = np.array(useky)
    i = np.searchsorted(useky[:, 0], casy, side="right") - 1
    t0, x0, y0, vx0, vy0, ay = useky[i].T
    dt = casy - t0
    return Vysledek(
        parametry=p,
        t=casy,
        x=x0 + vx0 * dt,
        y=y0 + vy0 * dt + 0.5 * ay * dt**2,
        vx=vx0,
        vy=vy0 + ay * dt,
        odrazy=odrazy,
    )


def _uprav_osy(osa, nadpis, popis_x, popis_y):
    osa.set_title(nadpis, loc="left", fontsize=11, color=TMAVA)
    osa.set_xlabel(popis_x, color=SEDA)
    osa.set_ylabel(popis_y, color=SEDA)
    osa.tick_params(colors=SEDA, length=0)
    osa.grid(color=MRIZKA, linewidth=0.8)
    osa.set_axisbelow(True)
    osa.spines[:].set_visible(False)


def _vrch_sceny(v):
    return 1.05 * (v.y.max() + v.parametry.polomer)


def _priprav_scenu(osa, v):
    p = v.parametry
    vrch = _vrch_sceny(v)
    _uprav_osy(osa, "Dráha středu koule", "x [m]", "y [m]")
    osa.plot([0, 0, p.sirka, p.sirka], [vrch, 0, 0, vrch], color=TMAVA, linewidth=2)
    osa.set_xlim(-0.02 * p.sirka, 1.02 * p.sirka)
    osa.set_ylim(-0.02 * vrch, vrch)
    osa.set_aspect("equal", adjustable="box")


def vykresli(v):
    """Dráha koule, její výška a energie v závislosti na čase."""
    obr, osy = plt.subplot_mosaic(
        [["draha", "vyska"], ["draha", "energie"]], figsize=(12, 5.5), layout="constrained"
    )
    p = v.parametry
    _priprav_scenu(osy["draha"], v)
    osy["draha"].plot(v.x, v.y, color=MODRA, linewidth=1.5)
    osy["draha"].add_patch(Circle((v.x[0], v.y[0]), p.polomer, color=MODRA, alpha=0.35))
    osy["draha"].add_patch(Circle((v.x[-1], v.y[-1]), p.polomer, color=MODRA))

    _uprav_osy(osy["vyska"], "Výška spodku koule nad podložkou", "t [s]", "h [m]")
    osy["vyska"].plot(v.t, v.y - p.polomer, color=MODRA, linewidth=1.5)

    _uprav_osy(osy["energie"], "Mechanická energie", "t [s]", "E [J]")
    osy["energie"].plot(v.t, v.kineticka, color=MODRA, linewidth=1.2, label="kinetická")
    osy["energie"].plot(v.t, v.potencialni, color=ORANZOVA, linewidth=1.2, label="potenciální")
    osy["energie"].plot(v.t, v.energie, color=TMAVA, linewidth=2, label="celková")
    osy["energie"].set_ylim(bottom=0)
    obr.legend(
        *osy["energie"].get_legend_handles_labels(),
        loc="outside lower right", ncols=3, frameon=False, labelcolor=SEDA,
    )
    return obr


def animuj(v, fps=25):
    """Animace v matplotlibu pro okno nebo GIF; do notebooku je `animace_html`."""
    p = v.parametry
    obr, osa = plt.subplots(figsize=(8, 5), layout="constrained")
    _priprav_scenu(osa, v)
    stopa, = osa.plot([], [], color=MODRA, linewidth=1.2, alpha=0.5)
    koule = osa.add_patch(Circle((v.x[0], v.y[0]), p.polomer, color=MODRA))

    def snimek(cas):
        n = np.searchsorted(v.t, cas, side="right")
        stopa.set_data(v.x[:n], v.y[:n])
        koule.center = np.interp(cas, v.t, v.x), np.interp(cas, v.t, v.y)
        osa.set_title(f"t = {cas:.2f} s", loc="left", fontsize=11, color=TMAVA)
        return stopa, koule

    return FuncAnimation(
        obr, snimek, frames=np.arange(0, p.doba, 1 / fps), interval=1000 / fps, repeat=True
    )


def animace_html(v):
    """Animace pohybu v reálném čase pro notebook."""
    p = v.parametry
    vrch = _vrch_sceny(v)
    return platno.animace_html(
        v.t,
        [{"x": v.x, "y": v.y, "r": p.polomer, "barva": MODRA}],
        xlim=(0, p.sirka),
        ylim=(0, vrch),
        cary=[[(0, vrch), (0, 0), (p.sirka, 0), (p.sirka, vrch)]],
    )


def souhrn(v):
    podlozka = sum(druh == "podložka" for _, druh in v.odrazy)
    text = f"Odrazy od podložky: {podlozka}, od stěn: {len(v.odrazy) - podlozka}."
    if v.energie[0] > 0:
        text += f" Na konci zbývá {100 * v.energie[-1] / v.energie[0]:.1f} % počáteční energie."
    return text
