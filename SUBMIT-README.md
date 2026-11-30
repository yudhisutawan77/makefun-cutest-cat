# SUBMIT-README — Cutest Cat Picture Showdown

- **Bounty:** Cutest Cat Picture Showdown
- **Slug:** u-mfnakmal-cutest-cat-picture-showdown-f9f5e429
- **Repo:** yudhisutawan77/makefun-cutest-cat
- **Prize:** $2, free entry. Deadline: 1 Dec 2026 20:10 WITA.

## Gambar

Seekor anak kucing oranye (tabby) mengintip dari dalam kotak kardus:
kepala besar bulat, telinga runcing dengan telinga dalam pink, dua mata
besar berkilau warna emas dengan highlight putih, pipi merona, hidung
pink kecil, mulut "w" dengan lidah menjulur sedikit, kumis putih, dua
cakar kecil memegang tepi kotak, ekor melingkar keluar dari sisi kotak.
Kotak kardus cokelat dengan selotip, stempel hati dan jejak kaki.
Latar gradien hangat krem-peach dengan bokeh lembut dan sparkle.

- **Ukuran PNG:** 1024 x 1024 piksel, 38.240 byte (< 1 MiB)
- **Format:** PNG, digambar 100% oleh kode (Python stdlib saja, TANPA
  Pillow — rasterizer + encoder PNG ditulis sendiri), tanpa foto
  eksternal dan tanpa download.

## Cara kerja main.py

`python3 main.py` menggambar gambar dengan stdlib saja (gradien latar,
bokeh, kotak, kepala/telinga kucing, mata, wajah, cakar, ekor) lalu
menyimpannya ke output yang di-resolve: `ENTRY_OUT` (file atau direktori)
→ `MAKEFUN_OUTPUT_DIR` → `/output/entry.png` → `cwd/entry.png`.

## Uji grader-style

Dijalankan dari cwd read-only dengan `python3 -P -s -S main.py`
(site-packages dimatikan, mensimulasikan image grader tanpa Pillow),
`ENTRY_OUT` unset dan `MAKEFUN_OUTPUT_DIR` ke direktori kosong: exit 0,
`entry.png` valid (1024x1024, PNG, 38.240 byte, CRC + IDAT
terverifikasi).

## File di work dir

- `main.py` — generator gambar (ditulis fresh di sesi ini, 2 langkah
  write + edit)
- `README.md` — 3 badge make.fun (URL ber-segmen slug) + link bounty
- `LICENSE` — MIT
- `.makefun/owner.json` — 57 byte, tanpa trailing newline
- `SUBMIT-README.md` — file ini
