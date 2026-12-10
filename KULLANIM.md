# Mart Kampı · mini proje kiti

DataCamp planının her haftasında küçük bir proje var. Projeyi `calisma/` altına yazarsın, `kontrol.py` de doğru olup olmadığını kendisi kontrol eder. Geçince yeşil bir rozet alırsın, ilerlemen `.ilerleme.json` dosyasına yazılır.

```
mart-kampi/
├── KULLANIM.md        ← bu dosya
├── GOREVLER.md        ← 13 haftanın görev tanımları
├── kontrol.py         ← otomatik kontrol
├── veri/              ← hazır veri setleri (sentetik)
└── calisma/h00…h12/   ← senin çözümlerin buraya
```

## Kurulum (bir kere)

1. Zip'i aç, klasörü kalıcı bir yere koy. Öneri: `~/Projects/mart-kampi`
2. Terminal:

   ```bash
   cd ~/Projects/mart-kampi
   kit                                  # ya da: source ~/.venvs/kit/bin/activate
   pip install pandas numpy matplotlib scikit-learn pytest
   python3 kontrol.py                   # durum ekranı
   ```

3. 0. haftada bu klasör senin GitHub repon olacak (GOREVLER.md → Hafta 0).

## Her hafta

1. `GOREVLER.md`'de haftanın görevini oku.
2. Dosyaları birebir o isimlerle `calisma/hXX/` içine yaz.
3. `python3 kontrol.py XX` → kırmızılar biter, rozet gelir.
4. `git add -A && git commit -m "Hafta XX ✓" && git push`

Ayrıntılı hata çıktısı için: `python3 kontrol.py XX -v`

## Keras haftası (7) için ortam

En kolayı Google Colab ya da Kaggle Notebook (ücretsiz GPU, kurulum yok). Çıkan 3 dosyayı indirip `calisma/h07/` içine koyman yeterli.
Yerelde çalışmak istersen:

```bash
pip install keras torch
export KERAS_BACKEND=torch
```

## Sorun giderme

| Durum | Çözüm |
|---|---|
| "Eksik paket: …" | venv açıkken `pip install <paket>` |
| `git push` reddedildi | Önce `git pull`, sonra tekrar `git push` |
| HTTPS push şifre istiyor | Şifre yerine Personal Access Token (PAT) kullan ya da `gh auth login` |
| `permission denied: ./betik.sh` | `bash betik.sh` diye çalıştır ya da `chmod +x betik.sh` |
| Kontrol "gizli test verisi"nde kırılıyor | Cevabı ezberlemişsin: betik `$1` ile gelen dosyayı işlemeli |

> Not: `kontrol.py` senin kodunu senin bilgisayarında çalıştırır. Kontrol, ağ bağlantısı olmadan da çalışır.
