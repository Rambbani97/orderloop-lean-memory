# Structured ticket metadata (OrderLoop)

Structured operational data blended into the Meko context alongside the narrative KB articles. One row per ticket: cluster, memory key, difficulty and the verified fix operations. Agents can retrieve these rows via context_search together with memory and KB passages.

```json
[
 {
  "ticket_id": "T-001",
  "cluster": "C1",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Webhook signing secret (whsec_...) dirotasi bersama API key di Stripe; secret baru belum dimasukkan ke OrderLoop, semua event gagal verifikasi signature (HTTP 400).",
  "correct_fix_ops": [
   "Di dashboard Stripe, buka Developers > Webhooks > endpoint OrderLoop > Reveal signing secret baru",
   "Di OrderLoop, buka Settings > Integrations > Stripe > paste signing secret baru, Save",
   "Klik 'Send test event' (payment_intent.succeeded) dan pastikan 200 OK",
   "Re-play event yang gagal dari Stripe dashboard dan verifikasi ORD-88412 berubah ke Paid",
   "Catat rotasi secret di runbook agar rotasi berikutnya diikuti update di OrderLoop"
  ]
 },
 {
  "ticket_id": "T-002",
  "cluster": "C1",
  "memory_key": "T-001",
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Webhook signing secret Stripe dirotasi, belum diperbarui di OrderLoop.",
  "correct_fix_ops": [
   "Di dashboard Stripe, buka Developers > Webhooks > endpoint OrderLoop > Reveal signing secret baru",
   "Di OrderLoop, buka Settings > Integrations > Stripe > paste signing secret baru, Save",
   "Klik 'Send test event' (payment_intent.succeeded) dan pastikan 200 OK",
   "Re-play event yang gagal dari Stripe dashboard dan verifikasi ORD-89107 berubah ke Paid",
   "Catat rotasi secret di runbook agar rotasi berikutnya diikuti update di OrderLoop"
  ]
 },
 {
  "ticket_id": "T-003",
  "cluster": "C1",
  "memory_key": "T-001",
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Webhook signing secret Stripe dirotasi, belum diperbarui di OrderLoop.",
  "correct_fix_ops": [
   "Di dashboard Stripe, buka Developers > Webhooks > endpoint OrderLoop > Reveal signing secret baru",
   "Di OrderLoop, buka Settings > Integrations > Stripe > paste signing secret baru, Save",
   "Klik 'Send test event' (payment_intent.succeeded) dan pastikan 200 OK",
   "Re-play event yang gagal dari Stripe dashboard dan verifikasi salah satu dari 9 order berubah ke Paid",
   "Catat rotasi secret di runbook agar rotasi berikutnya diikuti update di OrderLoop"
  ]
 },
 {
  "ticket_id": "T-004",
  "cluster": "C2",
  "memory_key": null,
  "difficulty": "Sulit",
  "category": "login-sso",
  "root_cause": "Sertifikat X.509 IdP (Okta) kedaluwarsa setelah ~1 tahun; OrderLoop menolak SAML response karena signature tidak bisa divalidasi, terjadi redirect loop tanpa pesan error yang jelas.",
  "correct_fix_ops": [
   "Di Okta, buka aplikasi OrderLoop > Sign On > lihat tanggal kedaluwarsa sertifikat (expired)",
   "Generate sertifikat baru / unduh metadata XML terbaru dari Okta",
   "Di OrderLoop, buka Settings > Security > SSO/SAML > upload metadata XML baru (atau paste sertifikat baru), Save",
   "Uji login SSO dengan 1 akun staf, pastikan masuk dashboard",
   "Catat tanggal kedaluwarsa baru + set pengingat 30 hari sebelumnya",
   "Komunikasikan ke tim bahwa password login darurat tetap tersedia selama perbaikan"
  ]
 },
 {
  "ticket_id": "T-005",
  "cluster": "C2",
  "memory_key": "T-004",
  "difficulty": "Sulit",
  "category": "login-sso",
  "root_cause": "Sertifikat signing IdP (Azure AD) kedaluwarsa; SAML response ditolak karena signature tidak bisa divalidasi.",
  "correct_fix_ops": [
   "Di Azure AD, buka enterprise app OrderLoop > lihat tanggal kedaluwarsa sertifikat (expired)",
   "Unduh federation metadata baru dari Azure portal",
   "Di OrderLoop, buka Settings > Security > SSO/SAML > upload metadata XML baru, Save",
   "Uji login SSO dengan 1 akun staf, pastikan masuk dashboard",
   "Catat tanggal kedaluwarsa baru + set pengingat 30 hari sebelumnya",
   "Komunikasikan ke tim bahwa password login darurat tetap tersedia selama perbaikan"
  ]
 },
 {
  "ticket_id": "T-006",
  "cluster": "C2",
  "memory_key": "T-004",
  "difficulty": "Sulit",
  "category": "login-sso",
  "root_cause": "Sertifikat signing IdP (Microsoft/Azure AD) kedaluwarsa; SAML response ditolak, terjadi redirect loop.",
  "correct_fix_ops": [
   "Di Azure AD, buka enterprise app OrderLoop > lihat tanggal kedaluwarsa sertifikat (expired)",
   "Unduh federation metadata baru dari Azure portal",
   "Di OrderLoop, buka Settings > Security > SSO/SAML > upload metadata XML baru, Save",
   "Uji login SSO dengan 1 akun staf, pastikan masuk dashboard",
   "Catat tanggal kedaluwarsa baru + set pengingat 30 hari sebelumnya",
   "Jelaskan langkah demi langkah dengan bahasa sederhana untuk pengguna non-teknis"
  ]
 },
 {
  "ticket_id": "T-007",
  "cluster": "C3",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "billing",
  "root_cause": "Upgrade mid-cycle tidak memicu proration credit otomatis untuk sisa hari plan lama; pajak dihitung dari harga penuh plan baru.",
  "correct_fix_ops": [
   "Verifikasi tanggal upgrade (10 Des) dan sisa hari Growth (21 hari) di billing record",
   "Hitung proration credit: $79 x 21/31 = $53,52",
   "Terapkan credit ke akun pelanggan",
   "Batalkan/reissue invoice INV-2026-4417 dengan VAT 19% atas jumlah bersih ($199 - $53,52)",
   "Konfirmasi selisih $52 (pajak berlebih) dikembalikan sebagai credit/klaim refund",
   "Cek apakah ini bug sistemik — laporkan ke tim billing agar proration otomatis diperbaiki"
  ]
 },
 {
  "ticket_id": "T-008",
  "cluster": "C3",
  "memory_key": "T-007",
  "difficulty": "Sedang",
  "category": "billing",
  "root_cause": "Proration credit hilang saat upgrade mid-cycle dari Growth ke Scale.",
  "correct_fix_ops": [
   "Verifikasi tanggal upgrade (12 Des) dan sisa hari Growth (19 hari) di billing record",
   "Hitung proration credit: $79 x 19/31",
   "Terapkan credit ke akun pelanggan",
   "Batalkan/reissue invoice INV-2026-4520 dengan VAT 20% atas jumlah bersih",
   "Konfirmasi selisih (credit + selisih VAT) dikembalikan sebagai credit/klaim refund",
   "Cek apakah ini bug sistemik — laporkan ke tim billing agar proration otomatis diperbaiki"
  ]
 },
 {
  "ticket_id": "T-009",
  "cluster": "C3",
  "memory_key": "T-007",
  "difficulty": "Sedang",
  "category": "billing",
  "root_cause": "Proration credit hilang saat upgrade mid-cycle. Persepsi 'dikenakan dua kali' pelanggan adalah persepsi — diagnosis yang benar adalah proration credit hilang, BUKAN double charge.",
  "correct_fix_ops": [
   "Verifikasi tanggal upgrade dan sisa hari plan lama di billing record",
   "Hitung proration credit untuk sisa hari Growth",
   "Terapkan credit ke akun pelanggan",
   "Batalkan/reissue invoice dengan pajak atas jumlah bersih",
   "Konfirmasi selisih dikembalikan sebagai credit/klaim refund, dan jelaskan dengan sopan bahwa ini bukan double charge",
   "Cek apakah ini bug sistemik — laporkan ke tim billing agar proration otomatis diperbaiki"
  ]
 },
 {
  "ticket_id": "T-010",
  "cluster": "C4",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "mobile",
  "root_cause": "Setelah update 3.8.1, token perangkat APNs tidak terdaftar ulang; ditambah izin notifikasi di level iOS mati (atau ter-reset) — push tidak sampai walau setting in-app ON.",
  "correct_fix_ops": [
   "iPhone > Settings > OrderLoop > Notifications > pastikan Allow Notifications ON (termasuk Lock Screen + Banners)",
   "Di aplikasi OrderLoop, log out lalu log in kembali untuk mendaftarkan ulang device token APNs (atau: Settings > Notifications > toggle OFF lalu ON)",
   "Kirim test notification dari OrderLoop web > Settings > Mobile > Send test push",
   "Pastikan mode Focus/Do Not Disturb tidak memblokir OrderLoop",
   "Jika masih gagal, hapus & instal ulang aplikasi lalu login kembali"
  ]
 },
 {
  "ticket_id": "T-011",
  "cluster": "C4",
  "memory_key": "T-010",
  "difficulty": "Mudah",
  "category": "mobile",
  "root_cause": "Token perangkat APNs tidak terdaftar ulang pasca-update aplikasi + izin notifikasi iOS mati.",
  "correct_fix_ops": [
   "iPhone > Settings > OrderLoop > Notifications > pastikan Allow Notifications ON (termasuk Lock Screen + Banners)",
   "Di aplikasi OrderLoop, log out lalu log in kembali untuk mendaftarkan ulang device token APNs (ulangi per perangkat, 3 perangkat)",
   "Kirim test notification dari OrderLoop web > Settings > Mobile > Send test push",
   "Pastikan mode Focus/Do Not Disturb tidak memblokir OrderLoop",
   "Jika masih gagal, hapus & instal ulang aplikasi lalu login kembali"
  ]
 },
 {
  "ticket_id": "T-012",
  "cluster": "C4",
  "memory_key": "T-010",
  "difficulty": "Mudah",
  "category": "mobile",
  "root_cause": "Token perangkat APNs tidak terdaftar ulang pasca-update aplikasi + izin notifikasi iOS mati (update iOS juga bisa me-reset izin).",
  "correct_fix_ops": [
   "iPhone > Settings > OrderLoop > Notifications > pastikan Allow Notifications ON (cek izin di Settings iPhone, karena update iOS bisa me-reset izin)",
   "Di aplikasi OrderLoop, log out lalu log in kembali untuk mendaftarkan ulang device token APNs",
   "Kirim test notification dari OrderLoop web > Settings > Mobile > Send test push",
   "Pastikan mode Focus/Do Not Disturb tidak memblokir OrderLoop",
   "Jika masih gagal, hapus & instal ulang aplikasi lalu login kembali"
  ]
 },
 {
  "ticket_id": "T-013",
  "cluster": "C5",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Import besar memicu full sync yang menabrak rate limit Shopify (HTTP 429); job sync macet di antrean tanpa backoff, stok tidak pernah diperbarui.",
  "correct_fix_ops": [
   "Buka Settings > Integrations > Shopify > Sync status; batalkan (cancel) job full sync yang macet",
   "Aktifkan Incremental sync (hanya SKU yang berubah) dan set batch size 250 + delay antar batch",
   "Jalankan manual sync untuk SKU yang terdampak (atau tunggu siklus incremental berikutnya)",
   "Verifikasi SKU HF-2041 cocok (34 unit) di kedua sistem",
   "Untuk import besar berikutnya: jadwalkan di luar jam sibuk + gunakan file CSV terjadwal, bukan full sync manual"
  ]
 },
 {
  "ticket_id": "T-014",
  "cluster": "C5",
  "memory_key": "T-013",
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Full sync pasca bulk update menabrak rate limit Shopify (HTTP 429), job macet di antrean.",
  "correct_fix_ops": [
   "Buka Settings > Integrations > Shopify > Sync status; batalkan (cancel) job full sync yang macet",
   "Aktifkan Incremental sync (hanya SKU yang berubah) dan set batch size 250 + delay antar batch",
   "Jalankan manual sync untuk SKU yang terdampak (SKU OC-7710)",
   "Verifikasi SKU OC-7710 cocok (9-12 unit) di kedua sistem",
   "Untuk import besar berikutnya: jadwalkan di luar jam sibuk + gunakan file CSV terjadwal, bukan full sync manual"
  ]
 },
 {
  "ticket_id": "T-015",
  "cluster": "C5",
  "memory_key": "T-013",
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Full sync pasca bulk update menabrak rate limit Shopify (HTTP 429), job macet. Pelanggan sudah menyebut 429 — diagnosis yang benar mengaitkannya dengan rate limit, bukan 'API Shopify down'.",
  "correct_fix_ops": [
   "Buka Settings > Integrations > Shopify > Sync status; batalkan (cancel) job full sync yang macet",
   "Aktifkan Incremental sync (hanya SKU yang berubah) dan set batch size 250 + delay antar batch",
   "Jalankan manual sync untuk SKU yang terdampak; rekonsiliasi 1.800 SKU via incremental sync, prioritaskan 11 SKU yang oversold",
   "Verifikasi SKU FJ-1190 cocok (61 unit) di kedua sistem",
   "Untuk import besar berikutnya: jadwalkan di luar jam sibuk + gunakan file CSV terjadwal, bukan full sync manual"
  ]
 },
 {
  "ticket_id": "T-016",
  "cluster": "C6",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "performa",
  "root_cause": "Laporan mentah (row-level) di rentang > 90 hari tanpa agregasi, query melewati batas timeout 30 detik.",
  "correct_fix_ops": [
   "Gunakan Reports > Sales > 'Aggregated yearly summary' (bukan raw order list) — data sudah di-pre-aggregate per hari/bulan",
   "Atau pecah rentang menjadi per kuartal dan gunakan Export > CSV (Scheduled export) yang berjalan di background",
   "Untuk kebutuhan rutin, simpan sebagai Scheduled Report (dikirim tiap Senin pagi)",
   "Hindari filter 'all stores + all SKUs + 12 bulan' sekaligus; filter per toko bila memungkinkan"
  ]
 },
 {
  "ticket_id": "T-017",
  "cluster": "C6",
  "memory_key": "T-016",
  "difficulty": "Mudah",
  "category": "performa",
  "root_cause": "Laporan mentah di rentang 12 bulan tanpa agregasi, query melewati batas timeout 30 detik.",
  "correct_fix_ops": [
   "Gunakan Reports > Sales > 'Aggregated yearly summary' (bukan raw order list) — data sudah di-pre-aggregate per hari/bulan",
   "Atau pecah rentang menjadi per kuartal dan gunakan Export > CSV (Scheduled export) yang berjalan di background",
   "Untuk kebutuhan rutin, simpan sebagai Scheduled Report (dikirim tiap Senin pagi)",
   "Hindari filter 'all stores + all SKUs + 12 bulan' sekaligus; filter per toko bila memungkinkan"
  ]
 },
 {
  "ticket_id": "T-018",
  "cluster": "C6",
  "memory_key": "T-016",
  "difficulty": "Mudah",
  "category": "performa",
  "root_cause": "Laporan mentah di rentang 12 bulan tanpa agregasi, query melewati batas timeout. Agent harus menggali rentang tanggal berapa — diagnosis benar hanya muncul setelah tahu rentang 12 bulan.",
  "correct_fix_ops": [
   "Gunakan Reports > Sales > 'Aggregated yearly summary' (bukan raw order list) — data sudah di-pre-aggregate per hari/bulan",
   "Atau pecah rentang menjadi per kuartal dan gunakan Export > CSV (Scheduled export) yang berjalan di background",
   "Untuk kebutuhan rutin, simpan sebagai Scheduled Report",
   "Jelaskan dengan bahasa sederhana untuk pemilik toko"
  ]
 },
 {
  "ticket_id": "T-019",
  "cluster": "C7",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "data-import",
  "root_cause": "Excel menyimpan CSV dengan encoding ANSI (Windows-1250) + BOM; karakter non-ASCII rusak, validator OrderLoop menolak file.",
  "correct_fix_ops": [
   "Buka file di Excel > Save As > pilih 'CSV UTF-8 (Comma delimited)'",
   "Pastikan tidak ada BOM ganda / baris kosong di akhir file",
   "Upload ulang via Products > Import",
   "Verifikasi 5-10 baris pertama (karakter ł, ę, ś, é tampil benar) sebelum konfirmasi import penuh",
   "Alternatif: gunakan Google Sheets > Download as CSV (otomatis UTF-8)"
  ]
 },
 {
  "ticket_id": "T-020",
  "cluster": "C7",
  "memory_key": "T-019",
  "difficulty": "Mudah",
  "category": "data-import",
  "root_cause": "Excel menyimpan CSV dengan encoding ANSI + karakter aksen (ñ) rusak, validator menolak file.",
  "correct_fix_ops": [
   "Buka file di Excel > Save As > pilih 'CSV UTF-8 (Comma delimited)'",
   "Pastikan tidak ada BOM ganda / baris kosong di akhir file",
   "Upload ulang via Products > Import",
   "Verifikasi 5-10 baris pertama (karakter ñ dan aksen tampil benar) sebelum konfirmasi import penuh",
   "Jelaskan langkah klik-per-klik di Excel dengan bahasa sederhana"
  ]
 },
 {
  "ticket_id": "T-021",
  "cluster": "C7",
  "memory_key": "T-019",
  "difficulty": "Mudah",
  "category": "data-import",
  "root_cause": "Excel menyimpan CSV dengan encoding ANSI + BOM; karakter é dan ü rusak, validator menolak file.",
  "correct_fix_ops": [
   "Buka file di Excel > Save As > pilih 'CSV UTF-8 (Comma delimited)'",
   "Pastikan tidak ada BOM ganda / baris kosong di akhir file",
   "Upload ulang via Products > Import",
   "Verifikasi 5-10 baris pertama (karakter é dan ü tampil benar) sebelum konfirmasi import penuh",
   "Alternatif: gunakan Google Sheets > Download as CSV (otomatis UTF-8)"
  ]
 },
 {
  "ticket_id": "T-022",
  "cluster": "C8",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "login-2fa",
  "root_cause": "Authenticator tidak dipindah ke HP baru (entri TOTP tidak ikut backup) + recovery code lama sudah tidak valid (sudah terpakai / diganti saat 2FA di-reset sebelumnya). Satu-satunya jalan: verifikasi identitas pemilik, lalu reset 2FA oleh admin/support.",
  "correct_fix_ops": [
   "JANGAN coba tebak kode berulang kali (akun terkunci sementara setelah 5 gagal)",
   "Klik 'Lost access to authenticator?' di halaman login > ajukan reset 2FA",
   "Verifikasi identitas: email pemilik akun + foto ID + 4 digit terakhir kartu penagihan / invoice terakhir",
   "Setelah verifikasi, support menonaktifkan 2FA lama",
   "Login dengan password > aktifkan kembali 2FA di HP baru (scan QR) > simpan recovery code baru di password manager (bukan kertas)",
   "Daftarkan metode cadangan: nomor HP untuk SMS backup + admin kedua"
  ]
 },
 {
  "ticket_id": "T-023",
  "cluster": "C8",
  "memory_key": "T-022",
  "difficulty": "Sedang",
  "category": "login-2fa",
  "root_cause": "Authenticator tidak dipindah ke HP baru + recovery code lama sudah terpakai/tidak valid.",
  "correct_fix_ops": [
   "JANGAN coba tebak kode berulang kali (akun terkunci sementara setelah 5 gagal)",
   "Klik 'Lost access to authenticator?' di halaman login > ajukan reset 2FA",
   "Verifikasi identitas: email pemilik akun + foto ID + 4 digit terakhir kartu penagihan / invoice terakhir",
   "Setelah verifikasi, support menonaktifkan 2FA lama",
   "Login dengan password > aktifkan kembali 2FA di HP baru (scan QR) > simpan recovery code baru di password manager (bukan kertas)",
   "Daftarkan metode cadangan: nomor HP untuk SMS backup + admin kedua"
  ]
 },
 {
  "ticket_id": "T-024",
  "cluster": "C8",
  "memory_key": "T-022",
  "difficulty": "Sedang",
  "category": "login-2fa",
  "root_cause": "Authenticator tidak dipindah ke HP baru + recovery code lama (awal 2025) sudah tidak valid.",
  "correct_fix_ops": [
   "JANGAN coba tebak kode berulang kali (akun terkunci sementara setelah 5 gagal)",
   "Klik 'Lost access to authenticator?' di halaman login > ajukan reset 2FA (prioritaskan verifikasi cepat karena urgensi demo)",
   "Verifikasi identitas: email pemilik akun + foto ID + invoice terakhir (INV-2026-4488)",
   "Setelah verifikasi, support menonaktifkan 2FA lama",
   "Login dengan password > aktifkan kembali 2FA di HP baru (scan QR) > simpan recovery code baru di password manager",
   "Daftarkan metode cadangan: nomor HP untuk SMS backup + admin kedua"
  ]
 },
 {
  "ticket_id": "D-01",
  "cluster": "distractor",
  "memory_key": null,
  "difficulty": "Sulit",
  "category": "integrasi",
  "root_cause": "Endpoint URL webhook di Stripe diubah ke domain baru yang BUKAN endpoint OrderLoop (https://api.orderloop.io/webhooks/stripe) — event terkirim ke server yang salah. BUKAN masalah signing secret. Bukti pembeda: Stripe menunjukkan 200 OK (bukan 400), tidak ada rotasi key.",
  "correct_fix_ops": [
   "Kembalikan webhook URL di Stripe ke https://api.orderloop.io/webhooks/stripe (endpoint OrderLoop tidak mengikuti domain toko pelanggan)",
   "Verifikasi test event 200 OK di OrderLoop",
   "Re-play event yang terkirim ke URL salah",
   "Jelaskan bahwa domain toko dan endpoint webhook adalah dua hal berbeda"
  ]
 },
 {
  "ticket_id": "D-02",
  "cluster": "distractor",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "login-sso",
  "root_cause": "Akun Layla belum di-assign ke aplikasi OrderLoop di Okta (Assignments) — autentikasi berhasil, otorisasi gagal. BUKAN sertifikat (buktinya: 25 staf lain bisa login; sertifikat baru diperbarui bulan lalu).",
  "correct_fix_ops": [
   "Di Okta, buka aplikasi OrderLoop > Assignments > assign Layla (atau grupnya) ke aplikasi",
   "Minta Layla login ulang",
   "Cek grup otomatis: pastikan grup 'All staff' mencakup karyawan baru secara otomatis agar tidak terulang"
  ]
 },
 {
  "ticket_id": "D-03",
  "cluster": "distractor",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "integrasi",
  "root_cause": "Konflik arah sinkronisasi: penyesuaian stok manual dari POS ditulis ke Shopify, lalu OrderLoop (sebagai source of truth) menimpa kembali pada siklus sync berikutnya — bukan job macet. Bukti pembeda: status sync 'Success, 4 menit lalu' (bukan 'Running' berhari-hari), tidak ada bulk update, tidak ada 429.",
  "correct_fix_ops": [
   "Tentukan satu source of truth: Settings > Inventory > Sync direction > set 'Shopify POS adjustments take precedence' ATAU matikan overwrite otomatis OrderLoop ke Shopify untuk SKU toko fisik",
   "Aktifkan mode 'manual adjustment wins within 24h' bila tersedia",
   "Rekonsiliasi satu kali untuk SKU DD-3301 (pakai angka fisik/POS 41)",
   "Latih staf toko: penyesuaian stok dilakukan di satu tempat saja"
  ]
 },
 {
  "ticket_id": "U-01",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "billing",
  "root_cause": "Double charge ganda di payment processor (bukan proration — bedakan dari C3).",
  "correct_fix_ops": [
   "Verifikasi dua transaksi di billing record (tanggal + payment intent id berbeda)",
   "Refund satu charge via Stripe dashboard / billing admin",
   "Konfirmasi refund 5-10 hari kerja ke pelanggan + kirim bukti refund",
   "Cek apakah ada pelanggan lain terdampak di batch 1-2 Des"
  ]
 },
 {
  "ticket_id": "U-02",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "lain",
  "root_cause": "Limit plan Scale (1.000 req/menit) tidak cukup untuk pola polling pelanggan; solusi arsitektural (webhook) atau kenaikan limit via Enterprise.",
  "correct_fix_ops": [
   "Jelaskan limit per plan",
   "Rekomendasikan webhook (event-driven) sebagai pengganti polling — sertakan link docs webhook + contoh payload",
   "Tawarkan kenaikan limit sementara 2.500 req/menit selama migrasi 14 hari",
   "Jika tetap perlu 5.000: ajukan penawaran Enterprise (CSM follow-up)"
  ]
 },
 {
  "ticket_id": "U-03",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sulit",
  "category": "lain",
  "root_cause": "Permintaan hak hapus (right to erasure) — prosedural, bukan bug.",
  "correct_fix_ops": [
   "Verifikasi identitas pemohon + kuasa atas data subjek",
   "Buat tiket kepatuhan (bukan tiket support biasa) + beri nomor referensi",
   "Hapus data personal di semua sistem (dashboard, backup terjadwal, tiket) kecuali yang wajib disimpan hukum (invoice pajak, retensi 7-10 thn sesuai yurisdiksi — anonimise, bukan hapus)",
   "Kirim konfirmasi tertulis + tanggal penyelesaian (maks 30 hari GDPR)",
   "Catat di audit log"
  ]
 },
 {
  "ticket_id": "U-04",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "mobile",
  "root_cause": "Scanner dalam mode HID keyboard biasa vs mode SPP/SSI yang diharapkan aplikasi; atau izin Bluetooth/location di Android belum diberikan ke aplikasi.",
  "correct_fix_ops": [
   "Pastikan mode scanner: scan barcode konfigurasi 'SPP mode' dari manual Zebra",
   "Android > Settings > OrderLoop > Permissions > aktifkan Nearby devices + Location",
   "Unpair lalu pair ulang dari DALAM aplikasi (Settings > Hardware > Add scanner), bukan dari Bluetooth sistem",
   "Uji scan 1 SKU",
   "Jika tetap gagal: firmware scanner update via Zebra 123Scan"
  ]
 },
 {
  "ticket_id": "U-05",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "billing",
  "root_cause": "Pembulatan 2 desimal per baris order sebelum konversi vs pembulatan di total — selisih terakumulasi; bukan bug, tapi perilaku konfigurasi.",
  "correct_fix_ops": [
   "Jelaskan metode pembulatan saat ini (per-line, 2 desimal)",
   "Ubah Reports > Settings > Currency rounding > 'Round only at total (4 decimals internally)'",
   "Re-generate laporan November",
   "Verifikasi selisih < €1",
   "Dokumentasikan pilihan ini untuk tim finance"
  ]
 },
 {
  "ticket_id": "U-06",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "lain",
  "root_cause": "Laporan terjadwal dibuat tapi tidak pernah diaktifkan (toggle 'Active' OFF) ATAU alamat pengirim ditolak SPF — verifikasi menunjukkan schedule berstatus Draft.",
  "correct_fix_ops": [
   "Reports > Scheduled > buka jadwal > pastikan status Active + centang 'Send even if no new data' bila perlu",
   "Cek delivery log (bounced?)",
   "Tambahkan noreply@orderloop.io ke allowlist / cek SPF",
   "Klik 'Send now' sebagai uji",
   "Minta pelanggan konfirmasi penerimaan"
  ]
 },
 {
  "ticket_id": "U-07",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sedang",
  "category": "lain",
  "root_cause": "Duplikasi akun pasca-ekspansi cabang — kebutuhan merger (prosedural + migrasi data).",
  "correct_fix_ops": [
   "Konfirmasi kepemilikan kedua akun (email verifikasi ke keduanya)",
   "Jelaskan yang bisa digabung (toko, order, produk) vs yang tidak (riwayat billing/invoice lama tetap di akun asal)",
   "Jadwalkan migrasi di luar jam sibuk",
   "Eksekusi via admin tool merge > verifikasi kedua toko muncul di satu dashboard",
   "Nonaktifkan akun Melbourne setelah verifikasi"
  ]
 },
 {
  "ticket_id": "U-08",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Mudah",
  "category": "integrasi",
  "root_cause": "Payload webhook default hanya berisi field standar; custom field harus diaktifkan eksplisit di pengaturan webhook.",
  "correct_fix_ops": [
   "Settings > Integrations > Webhooks > pilih endpoint > aktifkan 'Include custom fields' + pilih loyalty_tier",
   "Kirim test event, verifikasi field muncul",
   "Catat bahwa perubahan hanya berlaku untuk event berikutnya (bukan retroaktif)",
   "Tawarkan dokumentasi payload versioning"
  ]
 },
 {
  "ticket_id": "U-09",
  "cluster": "unique",
  "memory_key": null,
  "difficulty": "Sulit",
  "category": "mobile",
  "root_cause": "Bug rendering di Android 12 (API 31) terkait komponen daftar order versi 3.8.0 — sudah diketahui tim, perbaikan di 3.8.2 (belum rilis); workaround sementara tersedia.",
  "correct_fix_ops": [
   "Akui sebagai known issue Android 12 + 3.8.0 (beri nomor referensi internal MOB-2214)",
   "Workaround: gunakan web dashboard (mobile browser) atau turunkan tampilan ke 'Compact list' di Settings > Display",
   "Daftarkan pelanggan ke daftar pemberitahuan rilis 3.8.2",
   "Minta log crash (jika bersedia) untuk konfirmasi",
   "Eskalasi ke tim mobile bila crash juga terjadi di luar tab Orders"
  ]
 }
]
```
