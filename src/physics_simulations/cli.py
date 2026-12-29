"""Spouštění simulací z příkazové řádky: `simulace odrazy --e-podlozka 0.9`."""

import argparse
from dataclasses import fields

import matplotlib.pyplot as plt

from . import odrazy
from .parametry import popisek

# Další simulace se přidá sem: název příkazu -> (modul, třída s parametry).
SIMULACE = {"odrazy": (odrazy, odrazy.Odrazy)}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="simulace", description="Fyzikální simulace")
    prikazy = parser.add_subparsers(dest="simulace", required=True)
    for nazev, (modul, trida) in SIMULACE.items():
        prikaz = prikazy.add_parser(nazev, help=modul.NAZEV, description=modul.NAZEV)
        for pole in fields(trida):
            prikaz.add_argument(
                "--" + pole.name.replace("_", "-"),
                type=float, default=pole.default, metavar="ČÍSLO",
                help=f"{popisek(pole)}, výchozí {pole.default:g}",
            )
        prikaz.add_argument("--animace", action="store_true", help="přehrát pohyb")
        prikaz.add_argument("--uloz", metavar="SOUBOR",
                            help="uložit místo zobrazení (graf .png, animace .gif)")

    volby = parser.parse_args(argv)
    modul, trida = SIMULACE[volby.simulace]
    try:
        vysledek = modul.simuluj(trida(**{p.name: getattr(volby, p.name) for p in fields(trida)}))
    except ValueError as chyba:
        parser.error(str(chyba))

    print(modul.souhrn(vysledek))
    # Odkaz na animaci musí zůstat živý, dokud se okno nezavře.
    vystup = modul.animuj(vysledek) if volby.animace else modul.vykresli(vysledek)
    if not volby.uloz:
        plt.show()
    elif volby.animace:
        vystup.save(volby.uloz, writer="pillow")
    else:
        vystup.savefig(volby.uloz, dpi=150)


if __name__ == "__main__":
    main()
