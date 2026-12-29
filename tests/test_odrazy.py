import math

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest

from physics_simulations import notebook, odrazy
from physics_simulations.cli import main
from physics_simulations.odrazy import Odrazy, simuluj


def pad(**zmeny):
    """Volný pád bez vodorovného pohybu."""
    return Odrazy(**{"rychlost": 0, "vyska": 5, "g": 10, **zmeny})


def test_pruzny_odraz_zachovava_energii():
    v = simuluj(Odrazy(e_podlozka=1, e_stena=1, doba=100))
    assert len(v.odrazy) > 50
    np.testing.assert_allclose(v.energie, v.energie[0], rtol=1e-9)


def test_casy_narazu_volneho_padu():
    # Pád z 5 m při g = 10 trvá 1 s, let po odskoku rychlostí 5 m/s také 1 s.
    v = simuluj(pad(e_podlozka=0.5, doba=2.4))
    assert [t for t, _ in v.odrazy] == pytest.approx([1, 2])


def test_vyska_odskoku_klesa_s_druhou_mocninou_e():
    v = simuluj(pad(e_podlozka=0.8, doba=2.5), vzorku=20001)
    po_narazu = (v.t > 1) & (v.t < 2.6)
    assert (v.y[po_narazu] - v.parametry.polomer).max() == pytest.approx(5 * 0.8**2, rel=1e-6)


def test_nepruzna_koule_se_zastavi_v_konecnem_case():
    # Součet geometrické řady: t = t1 (1 + e) / (1 - e) = 3 s.
    v = simuluj(pad(e_podlozka=0.5, doba=5))
    assert v.odrazy[-1][0] == pytest.approx(3, abs=1e-3)
    assert v.y[-1] == v.parametry.polomer
    assert v.energie[-1] == 0


def test_dokonale_nepruzny_odraz():
    v = simuluj(pad(e_podlozka=0, doba=5))
    assert len(v.odrazy) == 1
    assert np.all(v.y[v.t > 1] == v.parametry.polomer)


def test_odraz_od_steny_bez_tihy():
    v = simuluj(Odrazy(g=0, uhel=0, rychlost=2, poloha=1, polomer=0.5, sirka=4, e_stena=0.5, doba=2))
    assert v.odrazy == [(pytest.approx(1.25), "stěna")]
    assert v.vx[-1] == pytest.approx(-1)
    assert v.x[-1] == pytest.approx(3.5 - 0.75)


def test_soucasny_naraz_do_rohu():
    p = pad(poloha=1, polomer=0.5, sirka=2.5, rychlost=1, uhel=0, e_podlozka=1, e_stena=1, doba=1.5)
    v = simuluj(p)
    assert sorted(druh for _, druh in v.odrazy) == ["podložka", "stěna"]
    assert v.x[-1] == pytest.approx(1.5)


@pytest.mark.parametrize("e_podlozka", [0, 0.3, 0.99, 1])
@pytest.mark.parametrize("e_stena", [0, 0.7, 1])
@pytest.mark.parametrize("uhel", [-90, -30, 0, 60, 135])
@pytest.mark.parametrize("vyska", [0, 3])
def test_koule_neopusti_prostor_a_energie_neroste(e_podlozka, e_stena, uhel, vyska):
    p = Odrazy(e_podlozka=e_podlozka, e_stena=e_stena, uhel=uhel, vyska=vyska, rychlost=8)
    v = simuluj(p)
    assert v.y.min() >= p.polomer - 1e-9
    assert v.x.min() >= p.polomer - 1e-9
    assert v.x.max() <= p.sirka - p.polomer + 1e-9
    assert np.all(np.diff(v.energie) <= 1e-9 * v.energie[0])


@pytest.mark.parametrize(
    "zmeny",
    [{"e_podlozka": 1.1}, {"e_stena": -0.1}, {"g": math.nan}, {"poloha": 0}, {"sirka": 0.3}],
)
def test_chybne_parametry(zmeny):
    with pytest.raises(ValueError):
        Odrazy(**zmeny)


def test_prikazova_radka_ulozi_graf_i_animaci(tmp_path):
    main(["odrazy", "--e-podlozka", "0.5", "--uloz", str(tmp_path / "graf.png")])
    main(["odrazy", "--doba", "0.2", "--animace", "--uloz", str(tmp_path / "pohyb.gif")])
    assert (tmp_path / "graf.png").stat().st_size > 0
    assert (tmp_path / "pohyb.gif").stat().st_size > 0


def test_animace_dlouhe_simulace_se_vejde_do_zpravy_jupyteru():
    # Jupyter při zprávě nad 10 MB přeruší spojení a výstup zmizí.
    v = simuluj(Odrazy(e_podlozka=1, e_stena=1, doba=1000))
    assert len(odrazy.animace_html(v)) < 5e6


def test_policka_v_notebooku_odpovidaji_parametrum():
    panel = notebook.ovladani(odrazy, Odrazy)
    hodnoty = [w.value for w in panel.children[:-2]]
    assert Odrazy(*hodnoty) == Odrazy()
