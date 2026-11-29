import sys
from pathlib import Path

import numpy as np
import pytest
import geopandas as gpd
from shapely.geometry import box

AKAR = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR / "src" / "data"), str(AKAR / "src" / "features")]

import muat  # noqa: E402
import wilayah  # noqa: E402
from hujan_kabkota import matriks_bobot  # noqa: E402


def test_rencana_kerangka_tidak_terkunci():
    assert not muat.rencana_terkunci("> **STATUS: KERANGKA, BELUM DIKUNCI.**\nDikunci: ____")


def test_rencana_bertanggal_terkunci():
    assert muat.rencana_terkunci("# Rencana\nDikunci: 2027-02-01 Oleh: A dan B")


def test_rencana_bertanggal_tapi_masih_kerangka():
    assert not muat.rencana_terkunci("BELUM DIKUNCI\nDikunci: 2027-02-01")


def test_uji_menolak_selama_rencana_belum_dikunci():
    if muat.rencana_terkunci():
        pytest.skip("rencana analisis sudah dikunci")
    with pytest.raises(PermissionError):
        muat.muat_dibi_uji()


def test_tahun_dev_dan_uji_terpisah():
    assert not set(muat.TAHUN_DEV) & set(muat.TAHUN_UJI)


def test_norm_nama():
    assert wilayah.norm("Kabupaten Aceh Barat Daya") == wilayah.norm("Aceh Barat Daya")
    assert wilayah.norm("Kota Banjar") != wilayah.norm("Kabupaten Banjar")


def test_kelompok_pulau_tidak_tumpang_tindih():
    semua = [p for ps in wilayah.KELOMPOK_PULAU.values() for p in ps]
    assert len(semua) == len(set(semua))


def test_bobot_kotak_sederhana():
    lon = np.round(np.arange(100.05, 101.0, 0.1), 2)
    lat = np.round(np.arange(-0.95, 0.0, 0.1), 2)
    kk = gpd.GeoDataFrame({"kode": ["a", "b"]},
                          geometry=[box(100.0, -1.0, 100.2, -0.9), box(100.52, -0.48, 100.58, -0.42)],
                          crs="EPSG:4326")
    W = matriks_bobot(kk, lon, lat).toarray()
    assert np.allclose(W.sum(axis=1), 1)
    assert (W[0] > 0).sum() == 2          # dua sel penuh di baris paling selatan
    assert (W[1] > 0).sum() == 1          # poligon kecil di dalam satu sel


def test_tahun_dikeluarkan_tidak_di_dev():
    assert not set(muat.TAHUN_DIKELUARKAN) & set(muat.TAHUN_DEV)
    assert set(muat.TAHUN_DEV) <= set(muat.TAHUN_KANDIDAT_DEV)


def test_muat_dev_hanya_tahun_dev():
    if not muat.BERKAS_DEV.exists():
        pytest.skip("data interim belum dibuat")
    assert set(muat.muat_dibi_dev()["tahun"].unique()) == set(muat.TAHUN_DEV)


def test_kriteria_bnpb_batas():
    import pandas as pd
    from dampak import KOLOM_DAMPAK, berdampak
    nol = {c: 0 for c in KOLOM_DAMPAK}
    d = pd.DataFrame([
        nol,
        nol | {"meninggal": 1},
        nol | {"luka_sakit": 20, "menderita_mengungsi": 30},
        nol | {"menderita_mengungsi": 49},
        nol | {"rumah_rusak_ringan": 3, "kantor_rusak": 2},
        nol | {"rumah_terendam": 500},
    ])
    assert berdampak(d).tolist() == [False, True, True, False, True, False]


def test_panel_dev_utuh():
    import pandas as pd
    p_path = muat.INTERIM / "panel_dev.parquet"
    if not p_path.exists():
        pytest.skip("panel belum dibuat")
    p = pd.read_parquet(p_path, columns=["kode_kab", "tanggal", "tahun", "hujan_late"])
    assert set(p["tahun"].unique()) == set(muat.TAHUN_DEV)          # tidak ada tahun uji/dikeluarkan
    assert not p.duplicated(["kode_kab", "tanggal"]).any()
    assert p["kode_kab"].nunique() == 514
    assert p["hujan_late"].notna().all()
