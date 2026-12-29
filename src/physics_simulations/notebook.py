"""Ovládání simulací číselnými políčky v Jupyter notebooku."""

from dataclasses import fields

import ipywidgets as widgets
import matplotlib.pyplot as plt
from IPython.display import HTML, display

from .parametry import popisek


def ovladani(modul, trida):
    """Panel s políčky pro všechny parametry a tlačítky Spočítat a Animace."""
    policka = {
        pole.name: widgets.FloatText(
            value=pole.default,
            description=popisek(pole),
            style={"description_width": "300px"},
            layout={"width": "420px"},
        )
        for pole in fields(trida)
    }
    spocitat = widgets.Button(description="Spočítat", button_style="primary")
    animace = widgets.Button(description="Animace")
    vystup = widgets.Output()

    def spust(animovat):
        vystup.clear_output(wait=True)
        with vystup:
            try:
                v = modul.simuluj(trida(**{n: w.value for n, w in policka.items()}))
            except ValueError as chyba:
                print(f"Chybné zadání: {chyba}")
                return
            print(modul.souhrn(v))
            if animovat:
                display(HTML(modul.animace_html(v)))
            else:
                obr = modul.vykresli(v)
                display(obr)
                plt.close(obr)

    spocitat.on_click(lambda _: spust(False))
    animace.on_click(lambda _: spust(True))
    spust(False)
    return widgets.VBox([*policka.values(), widgets.HBox([spocitat, animace]), vystup])
