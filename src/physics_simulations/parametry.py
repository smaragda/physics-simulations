"""Číselné parametry simulací.

Každá simulace popíše své parametry jednou, jako dataclass s poli `parametr(...)`.
Z tohoto popisu se odvodí kontrola mezí, přepínače příkazové řádky i políčka v notebooku.
"""

import math
from dataclasses import dataclass, field, fields


def parametr(vychozi, popis, jednotka="", minimum=-math.inf, maximum=math.inf):
    """Číselný parametr s popisem, jednotkou a povolenými mezemi (včetně)."""
    return field(
        default=vychozi,
        metadata={
            "popis": popis,
            "jednotka": jednotka,
            "minimum": minimum,
            "maximum": maximum,
        },
    )


def popisek(pole):
    jednotka = pole.metadata["jednotka"]
    return pole.metadata["popis"] + (f" [{jednotka}]" if jednotka else "")


@dataclass(frozen=True)
class Parametry:
    """Společný základ: po vytvoření ověří, že hodnoty leží v povolených mezích."""

    def __post_init__(self):
        for pole in fields(self):
            hodnota = getattr(self, pole.name)
            dolni, horni = pole.metadata["minimum"], pole.metadata["maximum"]
            if not math.isfinite(hodnota) or not dolni <= hodnota <= horni:
                raise ValueError(
                    f"{popisek(pole)}: hodnota {hodnota} je mimo rozsah {dolni} až {horni}"
                )
