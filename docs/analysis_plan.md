# Rencana analisis

> **STATUS: KERANGKA, BELUM DIKUNCI.** Dikunci di Fase 5 dengan tanggal dan dua nama. Sesudahnya, perubahan hanya lewat `deviation_log.md`.

Dikunci: ____________ Oleh: ____________ dan ____________

1. **Pertanyaan dan hipotesis**; metrik utama tunggal dan selisih terkecil yang berarti:
2. **Target**: definisi utama (k, h), dua alternatif, jendela pencocokan: *(diisi 29 Nov 2026, Fase 3; disetujui tim)*
   - **Utama `impact_event`**: hari kab/kota dengan laporan banjir non-Rob yang (dijumlah per kab/kota-hari, Juklak 4c) memenuhi ambang batas kejadian bencana Juklak BNPB 2023 butir a–c: meninggal ≥ 1, atau luka + menderita/mengungsi ≥ 50, atau rumah rusak (R+S+B) + fasilitas publik rusak ≥ 5. Hari memenuhi di kab/kota yang sama dengan jarak ≤ D = 7 hari digabung menjadi satu episode. k = ambang BNPB (tidak dipilih dari data).
   - **Alternatif longgar**: seperti utama, butir c ikut menghitung rumah terendam.
   - **Alternatif ketat**: rumah rusak (R+S+B) ≥ 5.
   - **Jendela pencocokan h**: pemicu di hari s cocok dengan episode bila s ∈ [mulai − 3, akhir]; pencocokan satu-satu (A3). Sensitivitas: [mulai − 5, akhir + 1].
   - Banjir Rob dikeluarkan dari semua definisi; tanpa `impact_level` (payout biner).
   - Keterbatasan: proxy, bukan kerugian finansial; kebiasaan lapor beda antar daerah; tak dilaporkan = 0; tanggal laporan ≠ tanggal banjir; label = "banjir yang memenuhi ambang bencana resmi".
3. **Satuan analisis**: hari/episode, jarak penggabungan, masa jeda, batas bayar per tahun, aturan pencocokan: episode (A3); penggabungan dan masa jeda D = 7 hari (sensitivitas D = 3); batas bayar 3× anggaran tahunan per wilayah (dibulatkan ke atas, minimal 1); pencocokan satu-satu dengan jendela di butir 2. Tahun pengembangan 2015, 2017–2022; episode tidak melintasi batas tahun yang dikeluarkan atau batas dev/uji.
4. **Pembagian data**: tahun uji akhir, skema CV waktu dan ruang di data pengembangan, blok wilayah:
5. **Model dan hiperparameter** beserta rentang:
6. **Varian gabungan** A/B lengkap (rentang ambang dalam satuan yang sama dengan T1):
7. **Payout**: biner/berjenjang, besaran:
8. **Anggaran bayar**: expected payout per wilayah per tahun; seragam atau mengikuti laju kejadian; ambang dari skor out-of-fold; aturan wilayah baru:
9. **Pembanding**: acak, oracle, regresi logistik:
10. **Metrik** dan rubrik transparansi (penilai, skala):
11. **Pricing**: model frekuensi, prinsip risk loading, tingkat agregasi:
12. **Eksklusi dan data hilang**:
13. **Sensitivitas dan ablation**:
14. **Bukti yang mendukung/menolak tiap hipotesis**:
