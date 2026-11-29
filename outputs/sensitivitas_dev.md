# Uji sensitivitas (data pengembangan, LOYO)

Dibuat dari `outputs/tables/sensitivitas_dev.csv` (`src/models/sensitivitas.py`). Angka = missed payout rate (micro). Tiap skenario mengubah satu hal dari analisis utama (analysis_plan butir 13).

| Skenario | N episode | T1 h3 | T1 h3 Final | Regresi logistik | T2-B | T3 LightGBM | Acak | Oracle |
|---|---|---|---|---|---|---|---|---|
| utama (T3 konfigurasi tetap) | 3830 | 0.825 | – | 0.820 | 0.821 | 0.800 | 0.972 | 0.377 |
| definisi longgar | 4720 | 0.805 | – | 0.804 | 0.804 | 0.782 | 0.966 | 0.345 |
| definisi ketat | 595 | 0.948 | – | 0.943 | 0.934 | 0.951 | 0.994 | 0.249 |
| D = 3 | 4205 | 0.824 | – | 0.823 | 0.818 | 0.797 | 0.972 | 0.390 |
| jendela [mulai−5, akhir+1] | 3830 | 0.771 | – | 0.770 | 0.764 | 0.755 | 0.956 | 0.377 |
| c = 1,5 | 3830 | – | – | – | 0.819 | – | – | – |
| anggaran seragam | 3830 | 0.838 | – | 0.837 | 0.842 | 0.818 | 0.978 | 0.351 |
| tanpa batas bayar | 3830 | 0.824 | – | 0.817 | 0.820 | 0.797 | 0.972 | 0.377 |
| hujan IMERG Final | 3830 | – | 0.821 | – | – | – | – | – |
| semua 514 kab/kota | 4189 | 0.836 | – | 0.832 | 0.832 | 0.820 | 0.975 | 0.373 |

Catatan:
- T3 di semua skenario memakai satu konfigurasi tetap (pilihan mayoritas tuning bersarang LOYO), bukan tuning ulang. Karena konfigurasi itu dipilih dengan melihat semua lipatan, angka T3 di sini sedikit optimis; hasil utama T3 yang berlaku adalah 0,816 dari tuning bersarang (`outputs/tables/hasil_loyo_dev.csv`). Bandingkan T3 antar skenario dengan baris pertama tabel ini (0,800).
- Hujan IMERG Final hanya diuji untuk T1; c = 1,5 hanya mengubah T2-B.
- Ini hasil data pengembangan, bukan data uji akhir.
