# HC Productivity Dashboard (Streamlit)

Dashboard internal PA frontliner (Jan-Sep 2026) dan benchmark peers multifinance (2021-2025).

## Jalankan lokal
```
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Streamlit Community Cloud: push folder ini ke GitHub, pilih `app.py` sebagai main file.

## Isi
- `app.py` : aplikasi (6 tab: Ringkasan, Segmentasi, Dinamika karyawan, Pendorong PA, Adira vs Peers, Catatan data)
- `data/pa_panel.parquet` : panel PA per karyawan-bulan (tanpa nama; NIP dummy)
- `data/employees.parquet` : ringkasan per karyawan (bulan masuk/terakhir, PA terakhir, status keluar proxy)
- `data/peers.csv` : data peers setelah pembersihan
