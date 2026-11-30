# Portfolio Vintage Flask

## Menjalankan di Windows

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
$env:SECRET_KEY="ganti-dengan-string-acak-yang-panjang"
flask --app app create-admin
flask --app app run --debug
```

Buka http://127.0.0.1:5000

Admin dibuat melalui perintah `create-admin`; tidak ada password bawaan.
Untuk membuat admin lain, jalankan perintah yang sama dengan username berbeda.

## Catatan deployment
- SQLite dan penyimpanan file lokal tidak cocok untuk deployment Vercel serverless yang membutuhkan data persisten.
- Untuk Vercel, pindahkan database ke layanan database eksternal (mis. PostgreSQL) dan upload gambar ke object storage.
- Atur `SECRET_KEY` sebagai environment variable yang kuat.
- Jangan aktifkan debug di production.
