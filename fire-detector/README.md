# Deteksi Api — Web (Vercel)

Struktur:
```
fire-detector/
├── api/
│   ├── detect.py     ← endpoint POST /api/detect (Vercel Python Function)
│   └── _fire.py      ← pipeline dari notebook Colab (HSV, YCbCr, morfologi, kontur)
├── public/
│   └── index.html    ← tampilan web + notice
├── requirements.txt
├── vercel.json
└── dev.py            ← tes lokal (tidak dipakai Vercel)
```

## Tes lokal (opsional)
```
pip install -r requirements.txt
python dev.py
```
Buka http://localhost:3000

## Deploy ke Vercel (gratis)

### Cara 1 — lewat GitHub (paling gampang)
1. Buat repo baru di GitHub, upload semua isi folder ini.
2. Buka vercel.com → Add New → Project → pilih repo tadi.
3. Framework Preset: **Other**. Biarkan sisanya default → **Deploy**.

### Cara 2 — lewat CLI
```
npm i -g vercel
vercel login
vercel --prod
```

## Catatan
- Batas body Vercel ±4,5 MB. File ≤3,5 MB dikirim apa adanya; yang lebih besar otomatis diperkecil di browser sebelum dikirim.
- Mengubah parameter deteksi: edit `CONFIG` di `api/_fire.py`.
