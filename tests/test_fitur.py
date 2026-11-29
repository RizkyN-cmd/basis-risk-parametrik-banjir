import sys
from pathlib import Path

import numpy as np
import pandas as pd

AKAR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "features")]

from fitur import fitur_deret  # noqa: E402


def deret(n=80, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-01", periods=n, freq="D")
    return pd.DataFrame({"a": rng.gamma(0.5, 10, n), "b": rng.gamma(0.5, 10, n)}, index=idx)


def test_tanpa_kebocoran_masa_depan():
    w = deret()
    t = 50
    w2 = w.copy()
    w2.iloc[t + 1:] = 999.0                      # ubah semua hari sesudah t
    f1, f2 = fitur_deret(w), fitur_deret(w2)
    for nama in f1:
        pd.testing.assert_series_equal(f1[nama].iloc[t], f2[nama].iloc[t], check_names=False, obj=nama)


def test_awal_tidak_memakai_hari_t_sampai_t_min_3():
    w = deret()
    t = 50
    w2 = w.copy()
    w2.iloc[t - 3:t + 1] = 999.0
    assert np.allclose(fitur_deret(w)["awal_4_30"].iloc[t], fitur_deret(w2)["awal_4_30"].iloc[t])
    assert np.allclose(fitur_deret(w)["api"].iloc[t - 3], fitur_deret(w2)["api"].iloc[t - 3])


def test_nilai_akumulasi():
    w = pd.DataFrame({"a": np.arange(1.0, 21.0)}, index=pd.date_range("2020-01-01", periods=20))
    f = fitur_deret(w)
    assert f["h3"]["a"].iloc[9] == 8 + 9 + 10
    assert f["maks3_4"]["a"].iloc[9] == 8 + 9 + 10        # deret naik: maks = hari terakhir
    assert f["awal_4_30"]["a"].iloc[:30].isna().all()     # butuh 27 hari ditambah geser 4 hari
