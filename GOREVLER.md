# Görevler · 13 mini proje

Her görevin altında **Kontrol neye bakar** listesi var: `kontrol.py` tam olarak bunları dener. Dosya ve fonksiyon adlarını birebir kullan (Türkçe karakter yok).

Veri setlerinin sütunları:

| Dosya | Sütunlar |
|---|---|
| `veri/magaza_satis.csv` (1168 satır) ve `veri/aylik/*.csv` | 1 tarih · 2 magaza · 3 sehir · 4 kategori · 5 urun · 6 adet · 7 birim_fiyat · 8 tutar |
| `veri/kampanya_satis.csv` (1600 satır) | sehir · kategori · hafta_sonu · kampanya · indirim_orani (eksikler var) · sicaklik (eksikler var) · fiyat · **adet** (hedef) |

---

## Hafta 0 · Kamp reposu · 10–13 Aralık · ~60 dk

Bu kit klasörü senin GitHub repon olacak. Sonraki bütün haftalar buraya commit'lenecek.

1. `cd ~/Projects/mart-kampi` → `git init -b main`
2. Kimlik ayarlı değilse: `git config --global user.name "Adın"` ve `git config --global user.email "eposta"`
3. `.gitignore` oluştur, içine en az şunları yaz: `__pycache__/`, `.DS_Store`, `.venv/` → commit
4. Kit dosyalarını ekle → commit (`git add -A`)
5. `git switch -c hafta-0` → `calisma/h00/NOTLAR.md` yaz: Git kurslarında öğrendiğin **en az 3 şey**, her biri `- ` ile başlayan bir madde → commit
6. `git switch main` → `git merge --no-ff hafta-0`
7. GitHub'da boş bir repo aç (README ekleme): `mart-kampi` → `git remote add origin https://github.com/<kullanici>/mart-kampi.git` → `git push -u origin main`

**Kontrol neye bakar:** depo kökü bu klasör · git kimliği · en az 3 commit · `.gitignore` (`__pycache__` ve `.DS_Store`) commit'li · NOTLAR.md'de 3 madde, commit'li · main'e birleştirilmiş bir dal · `origin` GitHub'a bağlı · son commit push'lu · commit'lenmemiş değişiklik yok.

---

## Hafta 1 · Profesyonel repo · 14–20 Aralık · ~75 dk

Gerçek bir ekipteki akışı tek başına yaşa: issue → dal → PR → merge.

1. GitHub'da **Issue #1** aç: "Repo'yu profesyonelleştir".
2. `git switch -c profesyonel`
3. Bu dosyaları ekle:
   - `README.md`: en az 3 tane `## ` başlığı (ör. Amaç · Haftalar · Kullandığım araçlar) ve profilinin linki (`https://github.com/...`)
   - `requirements.txt`: kullandığın paketler, her satıra bir tane (en az 2)
   - `SECURITY.md`: açık nasıl bildirilir, hangi sürüm destekleniyor (en az 3 satır)
   - `.github/CODEOWNERS`: `* @MuhammedYasarGunes`
   - `.github/dependabot.yml`:

     ```yaml
     version: 2
     updates:
       - package-ecosystem: "pip"
         directory: "/"
         schedule:
           interval: "weekly"
     ```
4. Commit mesajında issue'yu kapat: `git commit -m "Repo profesyonelleşti (Closes #1)"`
5. `git push -u origin profesyonel` → GitHub'da PR aç → kendi PR'ını incele → **Create a merge commit** ile birleştir (issue kendiliğinden kapanır).
6. Yerelde: `git switch main && git pull`

**Kontrol neye bakar:** README (3 bölüm + github.com linki) · requirements.txt (2+ paket) · dependabot.yml alanları · SECURITY.md · CODEOWNERS · "Closes #n" içeren bir commit · "Merge pull request #" ile başlayan bir merge commit · GitHub ile senkron.

**Bonus:** GitHub Projects'te bir board aç (Orta Düzey GitHub Kavramları 1. bölüm), issue'yu karta bağla.

---

## Hafta 2 · Shell dedektifi · 21–27 Aralık · ~90 dk

### `calisma/h02/analiz.sh`

Kullanım: `bash calisma/h02/analiz.sh veri/magaza_satis.csv`. Çıktı tam olarak bu 5 bölümden oluşsun:

```
== satir
<başlık hariç satır sayısı>
== sehir_sayisi
<farklı şehir sayısı>
== en_cok_sehir
<en çok satırda geçen şehir (önünde sayı olabilir: "342 Istanbul")>
== izmir_elektronik
<şehri Izmir VE kategorisi elektronik olan satır sayısı>
== kategoriler
<farklı kategoriler, alfabetik, her biri ayrı satırda>
```

- Dosya yolunu `$1`'den al, sabit yazma. Kontrol betiği her seferinde farklı bir **gizli CSV** ile de çalıştırır; ezber cevap geçmez.
- Araçlar: `tail -n +2`, `cut -d , -f N`, `sort`, `uniq`, `uniq -c`, `sort -n`, `wc -l`, `grep`, pipe `|`.

### `calisma/h02/toplu.sh`

Kullanım: `bash calisma/h02/toplu.sh veri/aylik/*.csv` → her dosya için dosya adı ve başlıksız satır sayısı (aynı satırda ya da hemen alt satırda). `for` döngüsü kullan.

**Kontrol neye bakar:** gerçek veride 5 cevap · gizli veride 5 cevap · toplu.sh'de `for` · aylık dosyalarda ve 3 gizli dosyada doğru sayılar.

**İpucu:** `for f in "$@"; do ... done` · `$1` her zaman tırnak içinde: `"$1"`.

---

## Hafta 3 · pandas ısınma · Final hazırlığı · ~20 dk

`calisma/h03/isinma.py`:

```python
import pandas as pd

def df_olustur(ulkeler, baskentler, nufuslar): ...  # sütunlar sırasıyla: ulke, baskent, nufus
def csv_oku(yol): ...                               # ilk sütun index olsun
def kolon_serisi(df, kolon): ...                    # Series döndür
def kolon_df(df, kolonlar): ...                     # DataFrame döndür (kolonlar bir liste)
def loc_sec(df, satirlar, kolonlar): ...            # etiketle seç
def iloc_sec(df, satirlar, kolonlar): ...           # konumla seç
```

**Kontrol neye bakar:** her fonksiyonun sonucu pandas'ın beklenen nesnesiyle birebir aynı mı.

---

## Hafta 4 · Filtrele · Finaller · ~20 dk

`calisma/h04/filtrele.py`:

- `aralikta(dizi, alt, ust)` → `alt < x < ust` olan elemanlar, `np.ndarray` olarak (uçlar hariç; girdi liste de olabilir)
- `sehir_filtre(df, sehir)` → o şehrin satırları
- `cok_satanlar(df, esik)` → `adet > esik` **ve** `kategori != "gida"` olan satırlar
- `etiket(tutar)` → `>= 1000` ise `"yuksek"`, `>= 250` ise `"orta"`, değilse `"dusuk"`

**Kontrol neye bakar:** gerçek veride sonuçlar · sınır değerleri (1000, 250).

---

## Hafta 5 · Döngü atölyesi · Finaller · ~25 dk

`calisma/h05/donguler.py`:

- `sozluk_satirlari(sozluk)` → `["elma: 3", "armut: 5"]` (sıra korunur)
- `numaralandir(liste)` → `["1. kahve", "2. cay"]`
- `kac_adim(hedef, adim=7)` → 0'dan başlayıp `adim` adım ilerleyerek hedefe ulaşmak (ya da geçmek) için kaç adım gerekir (`while`)
- `sehir_toplamlari(df)` → `{sehir: toplam_tutar}` (2 basamağa yuvarla)
- `uzunluk_ekle(df)` → df'ye `urun_uzunluk` sütunu (ürün adının uzunluğu) ekleyip döndür (`apply` ile)

**Kontrol neye bakar:** örnek girdilerde sonuçlar · `kac_adim(10, 3) == 4` · ilk 300 satırda şehir toplamları.

---

## Hafta 6 · Kule tırmanışı + fonksiyon atölyesi · Tatil · ~90 dk

### `calisma/h06/zar.py`

- `tirmanis(adim=100, tohum=None)` → konum listesi (0 ile başlar, `adim + 1` eleman). Her adımda bir zar at (1–6):
  - 1 → 2 basamak in (0'ın altına inme)
  - 2, 3, 4 → +1
  - 5 → +2
  - 6 → bir zar daha at, gelen sayı kadar çık
  - Her adımdan sonra **%0,5** ihtimalle düş: konum 0
  - Aynı tohum aynı yürüyüşü vermeli: `rng = np.random.default_rng(tohum)`
- `simulasyon(n=500, adim=100, tohum=42)` → n yürüyüşün son konumları (`np.ndarray`); aynı tohum → aynı sonuç
- `olasilik(sonlar, esik=60)` → `sonlar >= esik` oranı
- `grafik_kaydet(sonlar, yol)` → son konumların histogramı (PNG)

`if __name__ == "__main__":` içinde 60. basamağa çıkma olasılığını yazdır, grafiği `calisma/h06/dagilim.png` olarak kaydet.

### `calisma/h06/fonksiyonlar.py`

- `selamla(isim, selam="Merhaba")` → `"Merhaba, Ali!"`
- `topla(*sayilar)` → toplam (hiç sayı yoksa 0)
- `etiketle(**bilgiler)` → `"ad=Ali, yas=22"` (verildiği sırayla, `", "` ile)
- `kareler(sayilar)` → `map` + `lambda` ile kareler listesi
- `bol(a, b)` → `a / b`; `b == 0` ise `ValueError`, sayı olmayan girdide `TypeError` (ikisi de açıklamalı mesajla)
- `sayac()` → her çağrıldığında 1, 2, 3… döndüren **bir fonksiyon** döndürür (closure + `nonlocal`); iki sayaç birbirinden bağımsız

**Kontrol neye bakar:** tekrarlanabilirlik, adım kuralları, olasılık hesabı, PNG · her fonksiyonun davranışı ve fırlattığı hata türleri.

---

## Hafta 7 · İlk Keras modelim · Tatil · ~2 saat

Ortam: Colab/Kaggle (önerilen) ya da yerelde `keras` + `torch` (KULLANIM.md).

Veriyi **aynen** böyle hazırla (kontrol aynı bölmeyle yeniden değerlendirir):

```python
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

X, y = load_digits(return_X_y=True)   # 8x8 rakam görüntüleri → 64 özellik, 10 sınıf
X = X / 16.0
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
```

Model: `Sequential`, en az 2 gizli `Dense` katman, çıkış `Dense(10, activation="softmax")`, loss `"sparse_categorical_crossentropy"`, `epochs=100`, `validation_split=0.2` ve şu iki callback:

- `EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True)`
- `ModelCheckpoint("calisma/h07/en_iyi_model.keras", monitor="val_loss", save_best_only=True)`

Çıktılar (`calisma/h07/`): `en_iyi_model.keras` · `ogrenme_egrisi.png` (loss ve val_loss aynı grafikte) · `sonuc.json`:

```python
sonuc = {"test_accuracy": float(acc), "epochs_run": len(h.history["loss"]), "max_epochs": 100,
         "early_stopping": True, "history": {k: [float(x) for x in v] for k, v in h.history.items()}}
```

**Kontrol neye bakar:** test doğruluğu ≥ 0.93 · erken durma (epochs_run < 100) · history uzunlukları · model dosyası · grafik · (yerelde keras varsa) modeli yükleyip doğruluğu yeniden ölçer.

---

## Hafta 8 · Satış tahmini pipeline · Tatil · ~2 saat

`calisma/h08/tahmin.py`, veri `veri/kampanya_satis.csv`:

- `hazirla(df)` → `(X, y)`: `y = df["adet"]`; X = geri kalan sütunlar, kategorikler `pd.get_dummies(..., drop_first=True)` ile sayısal
- `pipeline_olustur(alpha=1.0)` → `Pipeline`: `SimpleImputer` → `StandardScaler` → `Ridge(alpha=alpha)` (adımın adı `model` olsun)
- `degerlendir(df)` → `{"rmse_cv": ...}`: `KFold(n_splits=5, shuffle=True, random_state=42)` ile ortalama RMSE
- `en_iyi_alpha(df)` → `GridSearchCV` ile `[0.01, 0.1, 1, 10, 100]` arasından en iyi alpha

**Kontrol neye bakar:** X'te hedef sütun yok (sızıntı) · X tamamen sayısal · imputer ve scaler pipeline'ın içinde · test RMSE, ortalama tahmincisinin %75'inin altında · CV RMSE mantıklı · alpha ızgaradan.

**Bonus:** Aynı pipeline'ı kendi bir veri setine uygula (ör. satış tahmini yaptığın tasarım projesi).

---

## Hafta 9 · Büyük dosya okuyucu · ~90 dk

`calisma/h09/okuyucu.py`:

- `satirlar(yol)` → **generator**: dosyanın her satırını `strip()` edip `yield` et
- `parca_topla(yol, kolon, boyut=200)` → `pd.read_csv(..., chunksize=boyut)` ile parça parça okuyup kolonu topla
- `sozluge_cevir(anahtarlar, degerler)` → `dict(zip(...))`
- `cift_kareler(n)` → `range(n)` içindeki çift sayıların kareleri (list comprehension)
- `tek_cift(sayilar)` → `["tek", "cift", ...]` (koşullu comprehension)
- `ilk_n(yinelenebilir, n)` → `iter()` + `next()` ile ilk n eleman (daha azsa hepsi); sonsuz üreteçte de çalışmalı

**Kontrol neye bakar:** `satirlar` gerçekten generator mı · toplamlar · `ilk_n(itertools.count(), 5)` takılmadan dönüyor mu.

---

## Hafta 10 · Test avcısı · ~90 dk

`calisma/h10/hesap.py` hazır, **değiştirme**. Sen `calisma/h10/test_hesap.py` yaz:

- En az 6 test fonksiyonu (`test_` ile başlayan), en az 1 `@pytest.fixture`, en az 1 `pytest.raises`
- Testlerin orijinal kodda geçmeli: `pytest calisma/h10 -q`

**Kontrol neye bakar:** testlerin orijinal kodda geçiyor mu · sonra `hesap.py`'nin **6 bozuk sürümünü (mutant)** üretip testlerini her birine karşı çalıştırır. **En az 5'ini yakalamalısın.** Mutantlar söylenmez: her fonksiyonun docstring'deki sözleşmesini test et (normal değer, sınır değer, varsayılan argüman, hata durumu).

---

## Hafta 11 · Otomasyon scripti · 22–28 Şubat · ~90 dk

`calisma/h11/yedekle.sh` · kullanım: `bash calisma/h11/yedekle.sh <kaynak_klasor> <hedef_klasor> [uzanti]`

- 2'den az argüman → `Kullanım: ...` yaz, **exit 1**
- Kaynak klasör yoksa → mesaj, **exit 2**
- Uzantı verilmezse `csv`. Sadece `csv`, `txt`, `log` desteklenir (`case` ile); başkası → mesaj, **exit 3**
- Hedef klasör yoksa oluştur (`mkdir -p`)
- Kaynaktaki o uzantılı dosyaları hedefe kopyala, en sonda `Kopyalanan: N` yazdır
- En az bir fonksiyon (ör. `kopyala`) ve bir döngü kullan

`calisma/h11/cron.txt`: yedekle.sh'yi **hafta içi her gün 09:30'da** çalıştıran crontab satırı. Gerçekten kurmak istersen: `crontab -e`.

**Kontrol neye bakar:** fonksiyon/case/döngü var mı · geçici klasörde 5 senaryo (argümansız, olmayan kaynak, csv, txt, desteklenmeyen uzantı) · cron satırı.

---

## Hafta 12 · Kapanış projesi · Mart · 4–6 saat

Hepsini birleştir: `calisma/h12/`

- `birlestir.sh` → `bash calisma/h12/birlestir.sh cikti.csv veri/aylik/*.csv`: tek başlık + tüm veri satırları
- `analiz.py` → `ozet(df)`: `{"toplam_tutar": ..., "en_cok_satan_kategori": ..., "sehir_sayisi": ...}` (en çok satan kategori **toplam adete** göre) · komut satırından CSV yolu alıp özeti yazdıran `if __name__ == "__main__":` bloğu · en az bir generator fonksiyon önerilir
- `test_analiz.py` → en az 3 pytest testi, geçmeli
- `README.md`'ye `## Kapanış Projesi` bölümü: ne yapıyor, nasıl çalıştırılır

**Bonus:** `.github/workflows/test.yml` ile her push'ta pytest'i GitHub Actions'ta çalıştır.

**Kontrol neye bakar:** birleştirme doğru · ozet doğru · main bloğu · testler geçiyor · README bölümü.
