# Fyzikální simulace

Sbírka fyzikálních simulací v Pythonu v duchu programu FAMULUS: zvolíte číselné parametry, spustíte model a sledujete pohyb i grafy. Vše jde spustit z příkazové řádky i v Jupyter notebooku.

![Animace odrazů](docs/odrazy.gif)

## Instalace

Potřebujete [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/smaragda/physics-simulations.git
cd physics-simulations
uv sync
```

## Spuštění

V notebooku, s políčky pro zadání hodnot:

```bash
uv run jupyter lab notebooks/01_odrazy.ipynb
```

Z příkazové řádky:

```bash
uv run simulace odrazy --e-podlozka 0.9 --e-stena 0.5 --vyska 6
uv run simulace odrazy --e-podlozka 1 --e-stena 1 --animace
uv run simulace odrazy --help
```

## Simulace

### Pružné a nepružné odrazy

Koule se pohybuje v tíhovém poli a odráží se od podložky a dvou svislých stěn. Pružnost určuje koeficient restituce *e*, zvlášť pro podložku a pro stěny: 1 je dokonale pružný odraz, 0 dokonale nepružný. Nastavit lze také počáteční polohu, rychlost a úhel, tíhové zrychlení, hmotnost a poloměr koule, vzdálenost stěn a dobu simulace.

![Dráha, výška a energie](docs/odrazy.png)

Časy nárazů se počítají přesně z rovnic šikmého vrhu, takže výsledek nezávisí na volbě časového kroku. Koule je hladká a nerotuje, odpor vzduchu a tření se zanedbávají.

## Přidání další simulace

1. Vytvořte modul v `src/physics_simulations/` podle `odrazy.py`: `NAZEV`, třída s parametry a funkce `simuluj`, `vykresli`, `animuj`, `animace_html` a `souhrn`.
2. Přidejte ho do slovníku `SIMULACE` v `cli.py`. Přepínače vzniknou z popisu parametrů samy.
3. V notebooku zavolejte `ovladani(modul, TridaParametru)`, políčka vzniknou stejně.

Testy se spouštějí příkazem `uv run pytest`.
