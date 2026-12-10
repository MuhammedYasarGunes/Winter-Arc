#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Mart Kampı · otomatik kontrol
==============================
  python3 kontrol.py        -> tüm haftaların durumu ve sıradaki görev
  python3 kontrol.py 2      -> 2. haftanın mini projesini kontrol et
  python3 kontrol.py 2 -v   -> ayrıntılı çıktı (hata mesajlarının tamamı)

Görev tanımları: GOREVLER.md · Kurulum: KULLANIM.md
Sadece Python standart kütüphanesi gerekir; bazı haftalar pandas, numpy,
scikit-learn, pytest gibi paketleri ister (kontrol sana söyler).
"""
from __future__ import annotations

import ast
import contextlib
import csv
import importlib.util
import inspect
import io
import itertools
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True  # öğrenci klasörlerine __pycache__ bırakma

KOK = Path(__file__).resolve().parent
CAL = KOK / "calisma"
VERI = KOK / "veri"
ILERLEME = KOK / ".ilerleme.json"
AYRINTI = False

RENKLI = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def _r(kod, s):
    return f"\033[{kod}m{s}\033[0m" if RENKLI else s


def yesil(s): return _r("32", s)
def kirmizi(s): return _r("31", s)
def sari(s): return _r("33", s)
def soluk(s): return _r("2", s)
def kalin(s): return _r("1", s)


HAFTALAR = {
    0: ("Kamp reposu", "10–13 Ara"),
    1: ("Profesyonel repo", "14–20 Ara"),
    2: ("Shell dedektifi", "21–27 Ara"),
    3: ("pandas ısınma", "28 Ara–3 Oca"),
    4: ("Filtrele", "4–10 Oca"),
    5: ("Döngü atölyesi", "11–17 Oca"),
    6: ("Kule tırmanışı + fonksiyon atölyesi", "18–24 Oca"),
    7: ("İlk Keras modelim", "25–31 Oca"),
    8: ("Satış tahmini pipeline", "1–7 Şub"),
    9: ("Büyük dosya okuyucu", "8–14 Şub"),
    10: ("Test avcısı", "15–21 Şub"),
    11: ("Otomasyon scripti", "22–28 Şub"),
    12: ("Kapanış projesi", "Mart"),
}


# ---------------------------------------------------------------- rapor
class Rapor:
    def __init__(self):
        self.hata_sayisi = 0
        self.uyari_sayisi = 0
        self.ok_sayisi = 0

    def ok(self, mesaj):
        self.ok_sayisi += 1
        print(f"  {yesil('✓')} {mesaj}")

    def hata(self, mesaj, ipucu=None, ayrinti=None):
        self.hata_sayisi += 1
        print(f"  {kirmizi('✗')} {mesaj}")
        if ipucu:
            print(f"      {soluk('↳ ' + ipucu)}")
        if ayrinti:
            metin = str(ayrinti).strip()
            if not AYRINTI and len(metin) > 600:
                metin = metin[-600:] + "\n      (tamamı için: -v)"
            for satir in metin.splitlines():
                print("      " + soluk(satir))

    def uyari(self, mesaj):
        self.uyari_sayisi += 1
        print(f"  {sari('!')} {mesaj}")

    def kontrol(self, kosul, ok_mesaj, hata_mesaj, ipucu=None, ayrinti=None):
        if kosul:
            self.ok(ok_mesaj)
        else:
            self.hata(hata_mesaj, ipucu, ayrinti)
        return bool(kosul)

    def baslik(self, s):
        print("\n" + kalin(s))


# ---------------------------------------------------------------- yardımcılar
def oku(yol: Path) -> str:
    try:
        return Path(yol).read_text(encoding="utf-8", errors="ignore")
    except (FileNotFoundError, IsADirectoryError):
        return ""


def calistir(komut, cwd=KOK, zaman=60, ortam=None):
    env = dict(os.environ)
    env.setdefault("LC_ALL", "C")
    env["LC_ALL"] = "C"
    if ortam:
        env.update(ortam)
    try:
        return subprocess.run(komut, cwd=str(cwd), capture_output=True, text=True, timeout=zaman, env=env)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(komut, 124, "", f"Zaman aşımı ({zaman} sn): komut bitmedi. Sonsuz döngü ya da girdi bekleyen bir komut olabilir.")


def git(*args):
    p = calistir(["git", *args])
    return p.returncode, (p.stdout or "").strip()


def paket_var(ad):
    try:
        return importlib.util.find_spec(ad) is not None
    except (ImportError, ValueError):
        return False


def paketleri_iste(r, *adlar):
    eksik = [a for a in adlar if not paket_var(a)]
    if eksik:
        pipadi = {"sklearn": "scikit-learn"}
        r.hata("Eksik paket: " + ", ".join(eksik),
               "Kur: pip install " + " ".join(pipadi.get(a, a) for a in eksik) + "   (kit venv'in açıkken)")
        return False
    return True


_SAYAC = itertools.count()


def modul_yukle(r, yol: Path):
    """Öğrencinin dosyasını taze bir modül olarak yükler. Hata olursa raporlar, None döner."""
    if not yol.exists():
        r.hata(f"Dosya bulunamadı: {yol.relative_to(KOK)}", "GOREVLER.md'deki dosya adını birebir kullan")
        return None
    ad = f"ogrenci_{yol.stem}_{next(_SAYAC)}"
    spec = importlib.util.spec_from_file_location(ad, yol)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(yol.parent))
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(mod)
    except Exception:
        r.hata(f"{yol.name} yüklenirken hata verdi", "Dosyayı tek başına çalıştırıp hatayı gör: python3 " + str(yol.relative_to(KOK)),
               traceback.format_exc(limit=3))
        return None
    finally:
        with contextlib.suppress(ValueError):
            sys.path.remove(str(yol.parent))
    r.ok(f"{yol.relative_to(KOK)} yüklendi")
    return mod


def fonk(r, mod, ad):
    f = getattr(mod, ad, None)
    if not callable(f):
        r.hata(f"'{ad}' fonksiyonu yok", "İsmi GOREVLER.md'deki gibi yaz (Türkçe karakter kullanmadan)")
        return None
    return f


def dene(_rapor, _etiket, _islem, *args, **kwargs):
    """Fonksiyonu çağırır; hata olursa raporlar ve (False, None) döner."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            return True, _islem(*args, **kwargs)
    except Exception as e:  # noqa: BLE001
        _rapor.hata(f"{_etiket}(...) çağrılınca hata: {type(e).__name__}: {e}", None, traceback.format_exc(limit=2) if AYRINTI else None)
        return False, None


def git_hazir(r):
    if not shutil.which("git"):
        r.hata("git bulunamadı", "macOS: xcode-select --install")
        return False
    kod, top = git("rev-parse", "--show-toplevel")
    if kod != 0:
        r.hata("Bu klasör henüz bir Git deposu değil", "Önce 0. haftayı yap: git init")
        return False
    if Path(top).resolve() != KOK:
        r.hata(f"Depo kökü kit klasörü değil: {top}", "git init komutunu mart-kampi klasörünün içinde çalıştır")
        return False
    return True


def kirli_dosyalar():
    _, cikti = git("status", "--porcelain")
    return [s[3:] for s in cikti.splitlines() if s.strip() and ".ilerleme.json" not in s]


def senkron(r):
    kod, up = git("rev-parse", "@{u}")
    if kod != 0:
        r.hata("Dal GitHub'a gönderilmemiş (upstream yok)", "git push -u origin main")
        return
    _, head = git("rev-parse", "HEAD")
    r.kontrol(up == head, "GitHub ile senkron (son commit gönderilmiş)", "Yerelde gönderilmemiş commit var ya da GitHub'daki değişiklikler çekilmemiş",
              "git pull, ardından git push")


def commit_hatirlat(r, klasor):
    if not shutil.which("git") or git("rev-parse", "--is-inside-work-tree")[0] != 0:
        return
    kirli = [k for k in kirli_dosyalar() if k.startswith(f"calisma/{klasor}")]
    if kirli:
        r.uyari(f"calisma/{klasor} içinde commit'lenmemiş dosyalar var — geçince commit'le ve push'la")


def bloklari_ayir(cikti):
    bloklar, ad = {}, None
    for s in cikti.splitlines():
        m = re.match(r"^==\s*([\w_]+)\s*$", s.strip())
        if m:
            ad = m.group(1)
            bloklar[ad] = []
        elif ad and s.strip():
            bloklar[ad].append(s.strip())
    return bloklar


def ilk_sayi(satirlar):
    m = re.search(r"-?\d+", " ".join(satirlar))
    return int(m.group()) if m else None


def png_mi(yol):
    try:
        with open(yol, "rb") as f:
            return f.read(8) == b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False


def pytest_calistir(klasor, dosya, zaman=120):
    return calistir([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", dosya], cwd=klasor, zaman=zaman)


# ================================================================ HAFTA 0
def hafta0(r):
    if not shutil.which("git"):
        r.hata("git bulunamadı", "macOS: xcode-select --install")
        return
    kod, top = git("rev-parse", "--show-toplevel")
    if kod != 0:
        r.hata("Bu klasör henüz bir Git deposu değil", "mart-kampi klasöründe: git init")
        return
    if Path(top).resolve() != KOK:
        r.hata(f"Depo kökü kit klasörü değil: {top}", "git init komutunu mart-kampi klasörünün içinde çalıştır")
        return
    r.ok("Git deposu hazır")

    _, ad = git("config", "user.name")
    _, eposta = git("config", "user.email")
    r.kontrol(ad and eposta, f"Git kimliği: {ad} <{eposta}>", "Git kullanıcı adı/e-postası ayarlı değil",
              'git config --global user.name "Adın Soyadın"  ve  git config --global user.email "eposta@..."')

    kod, n = git("rev-list", "--count", "HEAD")
    n = int(n) if kod == 0 and n.isdigit() else 0
    r.kontrol(n >= 3, f"{n} commit var", f"En az 3 commit gerekli (şu an {n})", "Küçük adımlarla commit'le")

    gi = oku(KOK / ".gitignore")
    eksik = [p for p in ("__pycache__", ".DS_Store") if p not in gi]
    r.kontrol(gi and not eksik, ".gitignore: __pycache__ ve .DS_Store yok sayılıyor",
              ".gitignore yok" if not gi else ".gitignore şunları içermiyor: " + ", ".join(eksik),
              "Bir satıra __pycache__/ , bir satıra .DS_Store yaz")
    r.kontrol(git("ls-files", ".gitignore")[1], ".gitignore commit'lenmiş", ".gitignore henüz commit'lenmemiş")

    notlar = oku(CAL / "h00" / "NOTLAR.md")
    maddeler = [s for s in notlar.splitlines() if re.match(r"^\s*[-*]\s+\S.{9,}", s)]
    r.kontrol(len(maddeler) >= 3, f"NOTLAR.md: {len(maddeler)} madde",
              "calisma/h00/NOTLAR.md içinde en az 3 madde olmalı ('- ' ile başlayan, 10+ karakter)",
              "DataCamp'te öğrendiğin 3 şeyi kendi cümlelerinle yaz")
    r.kontrol(git("ls-files", "calisma/h00/NOTLAR.md")[1], "NOTLAR.md commit'lenmiş", "NOTLAR.md commit'lenmemiş")

    _, mevcut = git("rev-parse", "--abbrev-ref", "HEAD")
    _, birlesmis = git("branch", "--merged", "HEAD", "--format=%(refname:short)")
    diger = [b for b in birlesmis.split() if b != mevcut]
    _, merge_log = git("log", "--merges", "--oneline")
    r.kontrol(diger or merge_log, "Birleştirilmiş dal var: " + (", ".join(diger) or "merge commit"),
              "Henüz bir dalı main'e birleştirmemişsin",
              "git switch -c hafta-0 → değiştir+commit → git switch main → git merge --no-ff hafta-0")

    kod, url = git("remote", "get-url", "origin")
    r.kontrol(kod == 0 and "github.com" in url, f"origin → {url}", "origin uzak deposu GitHub'a bağlı değil",
              "GitHub'da boş bir repo aç → git remote add origin <url>")
    senkron(r)
    kirli = kirli_dosyalar()
    r.kontrol(not kirli, "Çalışma alanı temiz", "Commit'lenmemiş değişiklik var: " + ", ".join(kirli[:5]), "git add -A && git commit -m '...'")


# ================================================================ HAFTA 1
def hafta1(r):
    if not git_hazir(r):
        return
    readme = oku(KOK / "README.md")
    basliklar = [s for s in readme.splitlines() if s.startswith("## ")]
    r.kontrol(len(basliklar) >= 3, f"README.md: {len(basliklar)} bölüm", "README.md en az 3 '## ' başlığı içermeli",
              "Örn: ## Amaç · ## Haftalar · ## Kullandığım araçlar")
    r.kontrol("github.com/" in readme, "README'de GitHub bağlantısı var", "README'de github.com/... bağlantısı yok", "Profilinin linkini ekle")

    req = [s for s in oku(KOK / "requirements.txt").splitlines() if s.strip() and not s.strip().startswith("#")]
    r.kontrol(len(req) >= 2, f"requirements.txt: {len(req)} paket", "requirements.txt en az 2 paket içermeli", "Her satıra bir paket: pandas, numpy ...")

    dep = oku(KOK / ".github" / "dependabot.yml") or oku(KOK / ".github" / "dependabot.yaml")
    alanlar = [("version: 2", r"version:\s*2"), ("updates", r"updates:"),
               ("package-ecosystem (pip ya da github-actions)", r"package-ecosystem:\s*[\"']?(pip|github-actions)"),
               ("directory", r"directory:"), ("schedule → interval", r"interval:\s*[\"']?(daily|weekly|monthly)")]
    eksik = [a for a, desen in alanlar if not re.search(desen, dep)]
    r.kontrol(dep and not eksik, "Dependabot ayarlı (.github/dependabot.yml)",
              ".github/dependabot.yml yok" if not dep else "dependabot.yml'de eksik: " + ", ".join(eksik), "GOREVLER.md'deki örneğe bak")

    sec = [s for s in oku(KOK / "SECURITY.md").splitlines() if s.strip()]
    r.kontrol(len(sec) >= 3, "SECURITY.md var", "SECURITY.md yok ya da 3 satırdan kısa", "Açık nasıl bildirilir, hangi sürüm destekleniyor")

    co = oku(KOK / ".github" / "CODEOWNERS") or oku(KOK / "CODEOWNERS") or oku(KOK / "docs" / "CODEOWNERS")
    r.kontrol(re.search(r"^\S+\s+@\S+", co, re.M), "CODEOWNERS tanımlı", "CODEOWNERS yok ya da '* @kullanici' satırı eksik",
              ".github/CODEOWNERS içine:  * @KullaniciAdin")

    _, govde = git("log", "--format=%B")
    r.kontrol(re.search(r"(?i)\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#\d+", govde),
              "Bir commit bir issue'yu kapatıyor (Closes #n)", "Hiçbir commit mesajında 'Closes #1' gibi bir ifade yok",
              "Örn: git commit -m \"README eklendi (Closes #1)\"")
    _, mesajlar = git("log", "--merges", "--format=%s")
    r.kontrol("Merge pull request #" in mesajlar, "GitHub'da bir PR birleştirilmiş", "PR ile birleştirme izi yok",
              "PR'ı GitHub'da 'Create a merge commit' ile birleştir, sonra yerelde: git switch main && git pull")
    senkron(r)


# ================================================================ HAFTA 2
SEHIR_HAVUZU = ["Istanbul", "Izmir", "Ankara", "Bursa", "Elazig", "Antalya", "Trabzon", "Konya"]
KAT_HAVUZU = ["elektronik", "giyim", "gida", "kitap", "oyuncak", "spor"]


def csv_beklenen(yol):
    with open(yol, encoding="utf-8") as f:
        satirlar = list(csv.DictReader(f))
    sehir = Counter(s["sehir"] for s in satirlar)
    return {
        "satir": len(satirlar),
        "sehir_sayisi": len(sehir),
        "en_cok_sehir": sehir.most_common(1)[0][0],
        "izmir_elektronik": sum(1 for s in satirlar if s["sehir"] == "Izmir" and s["kategori"] == "elektronik"),
        "kategoriler": sorted({s["kategori"] for s in satirlar}),
    }


def gizli_csv(yol, tohum):
    rng = random.Random(tohum)
    sehirler = rng.sample([s for s in SEHIR_HAVUZU if s != "Izmir"], 4) + ["Izmir"]
    kats = rng.sample([k for k in KAT_HAVUZU if k != "elektronik"], 3) + ["elektronik"]
    adetler = rng.sample(range(6, 45), len(sehirler))  # hepsi farklı → tek bir "en çok"
    satirlar = []
    for sehir, n in zip(sehirler, adetler):
        for _ in range(n):
            kat = rng.choice(kats)
            adet = rng.randint(1, 9)
            fiyat = rng.randint(20, 900)
            satirlar.append([f"2027-01-{rng.randint(10, 28)}", f"T{rng.randint(1, 9)}", sehir, kat, f"urun{rng.randint(1, 30)}", adet, f"{fiyat}.00", f"{adet * fiyat}.00"])
    rng.shuffle(satirlar)
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["tarih", "magaza", "sehir", "kategori", "urun", "adet", "birim_fiyat", "tutar"])
        w.writerows(satirlar)


def analiz_dene(r, betik, csv_yolu, etiket):
    p = calistir(["bash", str(betik), str(csv_yolu)])
    if p.returncode != 0:
        r.hata(f"analiz.sh ({etiket}) hata koduyla bitti: {p.returncode}", "Betiği elle dene: bash calisma/h02/analiz.sh veri/magaza_satis.csv", p.stderr)
        return False
    b = bloklari_ayir(p.stdout)
    beklenen = csv_beklenen(csv_yolu)
    hepsi = True
    for ad in ["satir", "sehir_sayisi", "izmir_elektronik"]:
        if ad not in b:
            r.hata(f"({etiket}) '== {ad}' bölümü çıktıda yok", "Her cevaptan önce echo \"== " + ad + "\" yaz")
            hepsi = False
            continue
        deger = ilk_sayi(b[ad])
        hepsi &= r.kontrol(deger == beklenen[ad], f"({etiket}) {ad} = {deger}", f"({etiket}) {ad}: beklenen {beklenen[ad]}, gelen {deger}",
                           {"satir": "Başlık satırını sayma: tail -n +2", "sehir_sayisi": "cut -d , -f 3 | sort | uniq | wc -l",
                            "izmir_elektronik": "grep ile iki filtre art arda: grep ',Izmir,' | grep ',elektronik,' | wc -l"}[ad])
    if "en_cok_sehir" in b and b["en_cok_sehir"]:
        son = b["en_cok_sehir"][0].split()[-1]
        hepsi &= r.kontrol(son == beklenen["en_cok_sehir"], f"({etiket}) en_cok_sehir = {son}",
                           f"({etiket}) en_cok_sehir: beklenen {beklenen['en_cok_sehir']}, gelen {son}", "sort | uniq -c | sort -n | tail -n 1")
    else:
        r.hata(f"({etiket}) '== en_cok_sehir' bölümü yok ya da boş")
        hepsi = False
    if "kategoriler" in b:
        hepsi &= r.kontrol(b["kategoriler"] == beklenen["kategoriler"], f"({etiket}) kategoriler: {' '.join(b['kategoriler'])}",
                           f"({etiket}) kategoriler: beklenen {beklenen['kategoriler']}, gelen {b['kategoriler']}", "cut | sort | uniq (her biri ayrı satırda)")
    else:
        r.hata(f"({etiket}) '== kategoriler' bölümü yok")
        hepsi = False
    return hepsi


def toplu_dene(r, betik, dosyalar, etiket):
    p = calistir(["bash", str(betik), *[str(d) for d in dosyalar]])
    if p.returncode != 0:
        r.hata(f"toplu.sh ({etiket}) hata koduyla bitti: {p.returncode}", None, p.stderr)
        return False
    satirlar = [s.strip() for s in p.stdout.splitlines() if s.strip()]
    hepsi = True
    for d in dosyalar:
        ad = Path(d).name
        beklenen = sum(1 for _ in open(d, encoding="utf-8")) - 1
        bulundu = None
        for i, s in enumerate(satirlar):
            if ad in s:
                kalan = s.split(ad, 1)[1]
                m = re.search(r"(\d+)", kalan)
                if not m:
                    m = re.match(r"^\s*(\d+)\s+\S*" + re.escape(ad), s)
                if not m and i + 1 < len(satirlar):
                    m = re.match(r"^\s*(\d+)\s*$", satirlar[i + 1])
                bulundu = int(m.group(1)) if m else None
                break
        hepsi &= r.kontrol(bulundu == beklenen, f"({etiket}) {ad}: {bulundu} satır", f"({etiket}) {ad}: beklenen {beklenen}, gelen {bulundu}",
                           "Her dosya için: dosya adı ve başlıksız satır sayısı (tail -n +2 $f | wc -l)")
    return hepsi


def hafta2(r):
    if not shutil.which("bash"):
        r.hata("bash bulunamadı")
        return
    analiz = CAL / "h02" / "analiz.sh"
    toplu = CAL / "h02" / "toplu.sh"
    if not analiz.exists():
        r.hata("calisma/h02/analiz.sh yok")
    else:
        r.baslik("  analiz.sh · gerçek veri")
        analiz_dene(r, analiz, VERI / "magaza_satis.csv", "magaza_satis")
        r.baslik("  analiz.sh · gizli test verisi (ezber cevap yakalayıcı)")
        with tempfile.TemporaryDirectory() as tmp:
            gizli = Path(tmp) / "gizli.csv"
            gizli_csv(gizli, random.randint(1, 10_000))
            analiz_dene(r, analiz, gizli, "gizli")
    if not toplu.exists():
        r.hata("calisma/h02/toplu.sh yok")
        return
    r.baslik("  toplu.sh")
    r.kontrol(re.search(r"\bfor\b", oku(toplu)), "toplu.sh bir for döngüsü kullanıyor", "toplu.sh'de for döngüsü yok", 'for f in "$@"; do ...; done')
    aylik = sorted((VERI / "aylik").glob("*.csv"))
    toplu_dene(r, toplu, aylik, "aylik")
    with tempfile.TemporaryDirectory() as tmp:
        ds = []
        for i in range(3):
            d = Path(tmp) / f"gizli_{i}.csv"
            gizli_csv(d, random.randint(1, 10_000))
            ds.append(d)
        toplu_dene(r, toplu, ds, "gizli")
    commit_hatirlat(r, "h02")


# ================================================================ HAFTA 3
def df_esit(a, b):
    import pandas as pd
    try:
        pd.testing.assert_frame_equal(a, b, check_dtype=False)
        return True
    except AssertionError:
        return False


def hafta3(r):
    if not paketleri_iste(r, "pandas"):
        return
    import pandas as pd
    m = modul_yukle(r, CAL / "h03" / "isinma.py")
    if not m:
        return
    ulke = ["Turkiye", "Japonya", "Brezilya"]
    baskent = ["Ankara", "Tokyo", "Brasilia"]
    nufus = [85, 125, 203]
    beklenen = pd.DataFrame({"ulke": ulke, "baskent": baskent, "nufus": nufus})
    if f := fonk(r, m, "df_olustur"):
        ok, df = dene(r, "df_olustur", f, ulke, baskent, nufus)
        if ok:
            r.kontrol(isinstance(df, pd.DataFrame) and df_esit(df.reset_index(drop=True), beklenen), "df_olustur doğru",
                      "df_olustur: sütunlar ['ulke','baskent','nufus'] sırasıyla olmalı", "pd.DataFrame({'ulke': ulkeler, ...})")
    with tempfile.TemporaryDirectory() as tmp:
        yol = Path(tmp) / "ulkeler.csv"
        beklenen_idx = beklenen.copy()
        beklenen_idx.index = pd.Index(["TR", "JP", "BR"], name="kod")
        beklenen_idx.to_csv(yol)
        df_idx = beklenen_idx
        if f := fonk(r, m, "csv_oku"):
            ok, df = dene(r, "csv_oku", f, str(yol))
            if ok:
                r.kontrol(isinstance(df, pd.DataFrame) and list(df.index) == ["TR", "JP", "BR"] and list(df.columns) == ["ulke", "baskent", "nufus"],
                          "csv_oku ilk sütunu index yapıyor", "csv_oku: ilk sütun index olmalı", "pd.read_csv(yol, index_col=0)")
    if f := fonk(r, m, "kolon_serisi"):
        ok, s = dene(r, "kolon_serisi", f, df_idx, "ulke")
        if ok:
            r.kontrol(isinstance(s, pd.Series) and list(s) == ulke, "kolon_serisi Series döndürüyor", "kolon_serisi: tek köşeli parantezle Series dönmeli", "df[kolon]")
    if f := fonk(r, m, "kolon_df"):
        ok, d = dene(r, "kolon_df", f, df_idx, ["ulke", "nufus"])
        if ok:
            r.kontrol(isinstance(d, pd.DataFrame) and df_esit(d, df_idx[["ulke", "nufus"]]), "kolon_df DataFrame döndürüyor",
                      "kolon_df: çift köşeli parantezle DataFrame dönmeli", "df[kolonlar]  (kolonlar zaten bir liste)")
    if f := fonk(r, m, "loc_sec"):
        ok, d = dene(r, "loc_sec", f, df_idx, ["TR", "BR"], ["baskent"])
        if ok:
            r.kontrol(isinstance(d, pd.DataFrame) and df_esit(d, df_idx.loc[["TR", "BR"], ["baskent"]]), "loc_sec etiketle seçiyor",
                      "loc_sec: df.loc[satirlar, kolonlar] sonucu beklenmiyordu")
    if f := fonk(r, m, "iloc_sec"):
        ok, d = dene(r, "iloc_sec", f, df_idx, [0, 2], [0, 1])
        if ok:
            r.kontrol(isinstance(d, pd.DataFrame) and df_esit(d, df_idx.iloc[[0, 2], [0, 1]]), "iloc_sec konumla seçiyor",
                      "iloc_sec: df.iloc[satirlar, kolonlar] sonucu beklenmiyordu")
    commit_hatirlat(r, "h03")


# ================================================================ HAFTA 4
def hafta4(r):
    if not paketleri_iste(r, "pandas", "numpy"):
        return
    import numpy as np
    import pandas as pd
    m = modul_yukle(r, CAL / "h04" / "filtrele.py")
    if not m:
        return
    df = pd.read_csv(VERI / "magaza_satis.csv")
    if f := fonk(r, m, "aralikta"):
        ok, s = dene(r, "aralikta", f, np.array([1, 5, 10, 15, 20]), 5, 20)
        if ok:
            r.kontrol(isinstance(s, np.ndarray) and list(s) == [10, 15], "aralikta: uçlar hariç doğru filtre",
                      f"aralikta([1,5,10,15,20], 5, 20) → [10 15] bekleniyordu, gelen {s!r}", "dizi[np.logical_and(dizi > alt, dizi < ust)]")
        ok, s = dene(r, "aralikta", f, [3.5, 7.2, 9.9], 3, 8)
        if ok:
            r.kontrol(isinstance(s, np.ndarray) and list(s) == [3.5, 7.2], "aralikta: liste girdisini de kabul ediyor",
                      "aralikta liste ile de çalışmalı", "Önce np.array(dizi)")
    if f := fonk(r, m, "sehir_filtre"):
        ok, s = dene(r, "sehir_filtre", f, df, "Ankara")
        if ok:
            beklenen = df[df["sehir"] == "Ankara"]
            r.kontrol(isinstance(s, pd.DataFrame) and df_esit(s, beklenen), f"sehir_filtre: {len(beklenen)} Ankara satırı",
                      "sehir_filtre sonucu yanlış", "df[df['sehir'] == sehir]")
    if f := fonk(r, m, "cok_satanlar"):
        ok, s = dene(r, "cok_satanlar", f, df, 5)
        if ok:
            beklenen = df[(df["adet"] > 5) & (df["kategori"] != "gida")]
            r.kontrol(isinstance(s, pd.DataFrame) and df_esit(s, beklenen), f"cok_satanlar: {len(beklenen)} satır",
                      "cok_satanlar: adet > esik VE kategori != 'gida' olmalı", "np.logical_and(...) ya da (koşul1) & (koşul2)")
    if f := fonk(r, m, "etiket"):
        vakalar = [(1500, "yuksek"), (1000, "yuksek"), (999.99, "orta"), (250, "orta"), (249.5, "dusuk"), (0, "dusuk")]
        hatali = [(t, b) for t, b in vakalar if dene(r, "etiket", f, t)[1] != b]
        r.kontrol(not hatali, "etiket: sınır değerleri doğru", f"etiket yanlış: {hatali[:3]}", ">= 1000 → 'yuksek', >= 250 → 'orta', yoksa 'dusuk' (if/elif/else)")
    commit_hatirlat(r, "h04")


# ================================================================ HAFTA 5
def hafta5(r):
    if not paketleri_iste(r, "pandas"):
        return
    import pandas as pd
    yol = CAL / "h05" / "donguler.py"
    m = modul_yukle(r, yol)
    if not m:
        return
    if f := fonk(r, m, "sozluk_satirlari"):
        ok, s = dene(r, "sozluk_satirlari", f, {"elma": 3, "armut": 5})
        if ok:
            r.kontrol(s == ["elma: 3", "armut: 5"], "sozluk_satirlari doğru", f"Beklenen ['elma: 3', 'armut: 5'], gelen {s!r}", "for k, v in sozluk.items()")
    if f := fonk(r, m, "numaralandir"):
        ok, s = dene(r, "numaralandir", f, ["kahve", "cay"])
        if ok:
            r.kontrol(s == ["1. kahve", "2. cay"], "numaralandir doğru", f"Beklenen ['1. kahve', '2. cay'], gelen {s!r}", "enumerate(liste, start=1)")
    if f := fonk(r, m, "kac_adim"):
        vakalar = [(0, 0), (1, 1), (7, 1), (8, 2), (20, 3), (21, 3), (100, 15)]
        hatali = [(h, b, dene(r, "kac_adim", f, h)[1]) for h, b in vakalar if dene(r, "kac_adim", f, h)[1] != b]
        r.kontrol(not hatali, "kac_adim (while) doğru", f"kac_adim yanlış (hedef, beklenen, gelen): {hatali[:3]}", "while konum < hedef: konum += adim; sayac += 1")
        ok, s = dene(r, "kac_adim", f, 10, 3)
        if ok:
            r.kontrol(s == 4, "kac_adim adim parametresini kullanıyor", f"kac_adim(10, 3) → 4 olmalı, gelen {s}")
    df = pd.read_csv(VERI / "magaza_satis.csv")
    if f := fonk(r, m, "sehir_toplamlari"):
        ok, s = dene(r, "sehir_toplamlari", f, df.head(300))
        if ok:
            bek = {k: round(v, 2) for k, v in df.head(300).groupby("sehir")["tutar"].sum().items()}
            dogru = isinstance(s, dict) and set(s) == set(bek) and all(abs(float(s[k]) - bek[k]) < 0.02 for k in bek)
            r.kontrol(dogru, "sehir_toplamlari doğru", "sehir_toplamlari yanlış", "for _, satir in df.iterrows(): toplam[satir['sehir']] = toplam.get(...) + satir['tutar']")
    if f := fonk(r, m, "uzunluk_ekle"):
        ok, s = dene(r, "uzunluk_ekle", f, df.head(50).copy())
        if ok:
            dogru = isinstance(s, pd.DataFrame) and "urun_uzunluk" in s and list(s["urun_uzunluk"]) == [len(u) for u in df.head(50)["urun"]]
            r.kontrol(dogru, "uzunluk_ekle sütunu doğru ekliyor", "uzunluk_ekle: 'urun_uzunluk' sütunu len(urun) olmalı", "df['urun_uzunluk'] = df['urun'].apply(len)")
            if dogru and ".apply(" not in oku(yol):
                r.uyari("Geçti, ama apply ile yazmayı da dene (iterrows'tan çok daha hızlı)")
    commit_hatirlat(r, "h05")


# ================================================================ HAFTA 6
def hafta6(r):
    if not paketleri_iste(r, "numpy", "matplotlib"):
        return
    import numpy as np
    os.environ.setdefault("MPLBACKEND", "Agg")
    r.baslik("  zar.py · kule tırmanışı")
    m = modul_yukle(r, CAL / "h06" / "zar.py")
    if m:
        if f := fonk(r, m, "tirmanis"):
            ok1, a = dene(r, "tirmanis", f, 100, 7)
            ok2, b = dene(r, "tirmanis", f, 100, 7)
            if ok1 and ok2:
                a, b = list(a), list(b)
                r.kontrol(a == b, "Aynı tohum → aynı yürüyüş (tekrarlanabilir)", "Aynı tohumla iki çağrı farklı sonuç verdi", "tohum'u np.random.seed(tohum) ya da default_rng(tohum) ile kullan")
                r.kontrol(len(a) == 101 and a[0] == 0, "Uzunluk 101, başlangıç 0", f"Liste 0 ile başlamalı ve adim+1 uzunlukta olmalı (gelen uzunluk {len(a)})")
                gecersiz = [(x, y) for x, y in zip(a, a[1:]) if not (y == 0 or (y - x) in (-2, 1, 2, 3, 4, 5, 6))]
                r.kontrol(not gecersiz and min(a) >= 0, "Tüm adımlar kurala uygun", f"Kurala uymayan adımlar: {gecersiz[:3]}",
                          "1→-2 (en az 0), 2-4→+1, 5→+2, 6→+yeni zar; %0.5 düşme → 0")
                ok3, c = dene(r, "tirmanis", f, 100, 8)
                if ok3:
                    r.kontrol(list(c) != a, "Farklı tohum → farklı yürüyüş", "Farklı tohumlar aynı sonucu verdi", "Tohumu gerçekten kullanıyor musun?")
        if f := fonk(r, m, "simulasyon"):
            ok1, s1 = dene(r, "simulasyon", f, 300, 100, 42)
            ok2, s2 = dene(r, "simulasyon", f, 300, 100, 42)
            if ok1 and ok2:
                s1, s2 = np.asarray(s1), np.asarray(s2)
                r.kontrol(s1.shape == (300,) and np.array_equal(s1, s2), "simulasyon: 300 sonuç, tekrarlanabilir", f"simulasyon şekli {s1.shape} ya da tekrarlanamıyor")
                r.kontrol(s1.min() >= 0 and s1.std() > 1, "Sonuçların dağılımı mantıklı", "Sonuçlar hep aynı ya da negatif değer var")
                if g := fonk(r, m, "olasilik"):
                    ok, p = dene(r, "olasilik", g, s1, 60)
                    if ok:
                        r.kontrol(abs(float(p) - float(np.mean(s1 >= 60))) < 1e-9, f"olasilik = {float(p):.3f}", "olasilik: np.mean(sonlar >= esik) olmalı")
                if g := fonk(r, m, "grafik_kaydet"):
                    with tempfile.TemporaryDirectory() as tmp:
                        yol = Path(tmp) / "dagilim.png"
                        ok, _ = dene(r, "grafik_kaydet", g, s1, str(yol))
                        if ok:
                            r.kontrol(png_mi(yol), "grafik_kaydet PNG üretiyor", "grafik_kaydet PNG dosyası oluşturmadı", "plt.hist(sonlar, bins=20); plt.savefig(yol); plt.close()")
    r.baslik("  fonksiyonlar.py")
    yol = CAL / "h06" / "fonksiyonlar.py"
    m = modul_yukle(r, yol)
    if not m:
        return
    if f := fonk(r, m, "selamla"):
        r.kontrol(dene(r, "selamla", f, "Ali")[1] == "Merhaba, Ali!" and dene(r, "selamla", f, "Ali", selam="Selam")[1] == "Selam, Ali!",
                  "selamla: varsayılan argüman doğru", "selamla('Ali') → 'Merhaba, Ali!' ve selam='Selam' çalışmalı", "def selamla(isim, selam=\"Merhaba\")")
    if f := fonk(r, m, "topla"):
        r.kontrol(dene(r, "topla", f)[1] == 0 and dene(r, "topla", f, 1, 2, 3)[1] == 6 and dene(r, "topla", f, 2.5, 2.5)[1] == 5.0,
                  "topla(*sayilar) doğru", "topla() → 0, topla(1,2,3) → 6 olmalı", "def topla(*sayilar)")
    if f := fonk(r, m, "etiketle"):
        r.kontrol(dene(r, "etiketle", f, ad="Ali", yas=22)[1] == "ad=Ali, yas=22" and dene(r, "etiketle", f)[1] == "",
                  "etiketle(**bilgiler) doğru", "etiketle(ad='Ali', yas=22) → 'ad=Ali, yas=22' olmalı", "', '.join(f'{k}={v}' for k, v in bilgiler.items())")
    if f := fonk(r, m, "kareler"):
        ok, s = dene(r, "kareler", f, [1, 2, 3])
        r.kontrol(ok and s == [1, 4, 9], "kareler doğru", f"kareler([1,2,3]) → [1, 4, 9] olmalı (gelen {s!r})", "list(map(lambda x: x ** 2, sayilar))")
        if ok and s == [1, 4, 9] and "lambda" not in oku(yol):
            r.uyari("kareler geçti ama lambda kullanmadın — map + lambda ile dene")
    if f := fonk(r, m, "bol"):
        r.kontrol(dene(r, "bol", f, 6, 3)[1] == 2.0, "bol(6, 3) = 2.0", "bol(6, 3) 2.0 dönmeli")
        for argumanlar, hata_turu in [((1, 0), ValueError), (("6", 3), TypeError)]:
            try:
                f(*argumanlar)
                r.hata(f"bol{argumanlar} {hata_turu.__name__} fırlatmalıydı", f"raise {hata_turu.__name__}('...')")
            except hata_turu as e:
                r.kontrol(str(e).strip(), f"bol{argumanlar} → {hata_turu.__name__}", f"bol{argumanlar} hata mesajı boş", "Hatanın içine açıklama yaz")
            except Exception as e:  # noqa: BLE001
                r.hata(f"bol{argumanlar} {hata_turu.__name__} yerine {type(e).__name__} fırlattı")
    if f := fonk(r, m, "sayac"):
        ok, s = dene(r, "sayac", f)
        if ok and callable(s):
            ok2, t = dene(r, "sayac", f)
            try:
                seri = [s(), s()] + [t()] + [s()]
            except Exception as e:  # noqa: BLE001
                seri = f"hata: {type(e).__name__}: {e}"
            r.kontrol(seri == [1, 2, 1, 3], "sayac: closure + nonlocal doğru", f"sayac sırası [1, 2, 1, 3] olmalı, gelen {seri}",
                      "İç fonksiyonda nonlocal sayi; sayi += 1; return sayi")
        else:
            r.hata("sayac() bir fonksiyon döndürmeli")
    commit_hatirlat(r, "h06")


# ================================================================ HAFTA 7
def hafta7(r):
    k = CAL / "h07"
    sonuc = k / "sonuc.json"
    if not sonuc.exists():
        r.hata("calisma/h07/sonuc.json yok", "Model eğitiminden sonra GOREVLER.md'deki alanlarla kaydet")
        return
    try:
        s = json.loads(oku(sonuc))
    except json.JSONDecodeError as e:
        r.hata(f"sonuc.json okunamadı: {e}")
        return
    r.ok("sonuc.json okundu")
    acc = s.get("test_accuracy")
    r.kontrol(isinstance(acc, (int, float)) and acc >= 0.93, f"Test doğruluğu {acc:.3f} (≥ 0.93)" if isinstance(acc, (int, float)) else "",
              f"test_accuracy ≥ 0.93 olmalı (gelen {acc})", "Daha fazla nöron/katman, Dropout ya da daha uzun sabır (patience) dene")
    ep, mx = s.get("epochs_run"), s.get("max_epochs")
    r.kontrol(isinstance(ep, int) and isinstance(mx, int) and ep < mx and s.get("early_stopping") is True,
              f"EarlyStopping çalışmış ({ep}/{mx} epoch)", "Eğitim erken durmamış ya da early_stopping/epochs_run/max_epochs alanları eksik",
              "EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True) ve epochs=100")
    h = s.get("history", {})
    uzunluk_ok = isinstance(h, dict) and all(isinstance(h.get(a), list) and len(h[a]) == ep for a in ("loss", "val_loss"))
    r.kontrol(uzunluk_ok, "history: loss ve val_loss epoch sayısıyla uyumlu", "history'de loss/val_loss listeleri yok ya da uzunlukları epochs_run'a eşit değil",
              "history = model.fit(...); json için history.history kullan")
    if uzunluk_ok:
        vl = h["val_loss"]
        en_iyi = vl.index(min(vl))
        r.kontrol(en_iyi < len(vl) - 1, f"En iyi val_loss {en_iyi + 1}. epoch'ta — sonrasında sabır doldu", "En iyi val_loss son epoch'ta: erken durdurma gerçekte devreye girmemiş görünüyor")
    modeller = [p for p in list(k.glob("*.keras")) + list(k.glob("*.h5")) if p.stat().st_size > 10_000]
    r.kontrol(modeller, f"Kaydedilmiş model: {modeller[0].name}" if modeller else "", "En iyi model dosyası yok (calisma/h07/en_iyi_model.keras)",
              "ModelCheckpoint('calisma/h07/en_iyi_model.keras', save_best_only=True)")
    r.kontrol(png_mi(k / "ogrenme_egrisi.png"), "Öğrenme eğrisi kaydedilmiş", "calisma/h07/ogrenme_egrisi.png yok", "loss ve val_loss'u aynı grafikte çiz, savefig")
    # opsiyonel: modeli yerelde yükleyip yeniden değerlendir
    if "KERAS_BACKEND" not in os.environ and not paket_var("tensorflow"):
        for arka in ("torch", "jax"):
            if paket_var(arka):
                os.environ["KERAS_BACKEND"] = arka
                break
    if modeller and paket_var("sklearn") and (paket_var("keras") or paket_var("tensorflow")):
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    import keras  # noqa
                except ImportError:
                    from tensorflow import keras  # type: ignore
                import numpy as np
                from sklearn.datasets import load_digits
                from sklearn.model_selection import train_test_split
                X, y = load_digits(return_X_y=True)
                X = X / 16.0
                _, X_te, _, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
                model = keras.models.load_model(str(modeller[0]))
                tahmin = np.argmax(model.predict(X_te, verbose=0), axis=1)
                yeniden = float(np.mean(tahmin == y_te))
            r.kontrol(abs(yeniden - float(acc)) <= 0.03, f"Model yerelde yeniden değerlendirildi: {yeniden:.3f}",
                      f"Kaydedilen model {yeniden:.3f} veriyor, sonuc.json {acc} diyor", "Aynı bölmeyi kullan: test_size=0.2, random_state=42, stratify=y")
        except Exception as e:  # noqa: BLE001
            r.uyari(f"Model yerelde yüklenemedi, yeniden değerlendirme atlandı ({type(e).__name__})")
    else:
        r.uyari("Yerelde keras/scikit-learn yok: modelin yeniden değerlendirilmesi atlandı (sorun değil)")
    commit_hatirlat(r, "h07")


# ================================================================ HAFTA 8
def hafta8(r):
    if not paketleri_iste(r, "pandas", "numpy", "sklearn"):
        return
    import numpy as np
    import pandas as pd
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import Pipeline
    m = modul_yukle(r, CAL / "h08" / "tahmin.py")
    if not m:
        return
    df = pd.read_csv(VERI / "kampanya_satis.csv")
    f = fonk(r, m, "hazirla")
    if not f:
        return
    ok, xy = dene(r, "hazirla", f, df.copy())
    if not ok or not isinstance(xy, tuple) or len(xy) != 2:
        r.hata("hazirla(df) (X, y) ikilisi döndürmeli")
        return
    X, y = xy
    r.kontrol("adet" not in getattr(X, "columns", []), "Hedef sütun (adet) X'te yok", "X içinde 'adet' var: hedef sızıntısı!", "X = df.drop(columns='adet')")
    sayisal = isinstance(X, pd.DataFrame) and all(pd.api.types.is_numeric_dtype(t) or pd.api.types.is_bool_dtype(t) for t in X.dtypes)
    r.kontrol(sayisal and len(X) == len(df), f"X sayısal ({X.shape[1]} sütun)", "X'te metin sütunu kalmış", "pd.get_dummies(X, drop_first=True)")
    r.kontrol(len(y) == len(df) and np.allclose(np.asarray(y, dtype=float), df["adet"].to_numpy(dtype=float)), "y = adet", "y, df['adet'] olmalı")
    g = fonk(r, m, "pipeline_olustur")
    if not g or not sayisal:
        return
    ok, pipe = dene(r, "pipeline_olustur", g)
    if not ok:
        return
    tanim = repr(pipe)
    r.kontrol(isinstance(pipe, Pipeline) and len(pipe.steps) >= 3, f"Pipeline: {' → '.join(a for a, _ in pipe.steps)}" if isinstance(pipe, Pipeline) else "",
              "pipeline_olustur bir Pipeline (en az 3 adım) döndürmeli", "Pipeline([('imputer', SimpleImputer()), ('scaler', StandardScaler()), ('model', Ridge())])")
    r.kontrol("SimpleImputer" in tanim and "StandardScaler" in tanim, "Eksik veri ve ölçekleme pipeline'ın içinde", "Pipeline içinde SimpleImputer ve StandardScaler olmalı",
              "Ölçekleme pipeline dışında yapılırsa test verisi eğitime sızar")
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=7)
    ok, _ = dene(r, "pipe.fit", pipe.fit, X_tr, y_tr)
    if ok:
        tahmin = pipe.predict(X_te)
        rmse = float(np.sqrt(np.mean((np.asarray(y_te) - tahmin) ** 2)))
        taban = float(np.sqrt(np.mean((np.asarray(y_te) - np.mean(y_tr)) ** 2)))
        r.kontrol(rmse < 0.75 * taban, f"Test RMSE {rmse:.2f} · ortalama tahmincisi {taban:.2f} (%{100 * (1 - rmse / taban):.0f} daha iyi)",
                  f"Test RMSE {rmse:.2f}, ortalama tahmincisinin (%75'i = {0.75 * taban:.2f}) altına inmeli", "Kategorik sütunları dummy'le, eksikleri doldur")
    if h := fonk(r, m, "degerlendir"):
        ok, d = dene(r, "degerlendir", h, df.copy())
        if ok:
            v = d.get("rmse_cv") if isinstance(d, dict) else None
            r.kontrol(isinstance(v, (int, float)) and 0 < v < df["adet"].std(), f"Çapraz doğrulama RMSE: {v:.2f}" if isinstance(v, (int, float)) else "",
                      f"degerlendir {{'rmse_cv': ...}} döndürmeli, gelen {d!r}", "KFold(5, shuffle=True, random_state=42) + cross_val_score(..., scoring='neg_root_mean_squared_error')")
    if h := fonk(r, m, "en_iyi_alpha"):
        ok, a = dene(r, "en_iyi_alpha", h, df.copy())
        if ok:
            r.kontrol(a in (0.01, 0.1, 1, 10, 100), f"GridSearchCV en iyi alpha: {a}", f"en_iyi_alpha ızgaradan bir değer döndürmeli, gelen {a!r}",
                      "param_grid = {'model__alpha': [0.01, 0.1, 1, 10, 100]}; .best_params_")
    commit_hatirlat(r, "h08")


# ================================================================ HAFTA 9
def hafta9(r):
    if not paketleri_iste(r, "pandas"):
        return
    import pandas as pd
    yol = CAL / "h09" / "okuyucu.py"
    m = modul_yukle(r, yol)
    if not m:
        return
    csv_yol = VERI / "magaza_satis.csv"
    if f := fonk(r, m, "satirlar"):
        r.kontrol(inspect.isgeneratorfunction(f), "satirlar bir generator fonksiyon (yield)", "satirlar return değil yield kullanmalı", "for satir in dosya: yield satir.strip()")
        ok, g = dene(r, "satirlar", f, str(csv_yol))
        if ok and inspect.isgenerator(g):
            ilk = next(g)
            r.kontrol(ilk == "tarih,magaza,sehir,kategori,urun,adet,birim_fiyat,tutar", "İlk next() başlık satırını veriyor", f"İlk satır beklenmiyordu: {ilk!r}", "satir.strip() ile sondaki \\n'i at")
            kalan = sum(1 for _ in g)
            r.kontrol(kalan == 1168, "Tüm satırlar üretiliyor", f"1168 veri satırı bekleniyordu, gelen {kalan}")
    if f := fonk(r, m, "parca_topla"):
        ok, t = dene(r, "parca_topla", f, str(csv_yol), "tutar", 200)
        if ok:
            gercek = pd.read_csv(csv_yol)["tutar"].sum()
            r.kontrol(isinstance(t, (int, float)) and abs(float(t) - gercek) < 0.05, f"parca_topla = {float(t):,.2f}", f"parca_topla yanlış: beklenen {gercek:,.2f}")
            if "chunksize" not in oku(yol):
                r.uyari("parca_topla geçti ama chunksize kullanmamışsın — asıl amaç parça parça okumak")
    if f := fonk(r, m, "sozluge_cevir"):
        r.kontrol(dene(r, "sozluge_cevir", f, ["a", "b"], [1, 2])[1] == {"a": 1, "b": 2}, "sozluge_cevir (zip) doğru", "sozluge_cevir(['a','b'], [1,2]) → {'a': 1, 'b': 2}", "dict(zip(anahtarlar, degerler))")
    if f := fonk(r, m, "cift_kareler"):
        r.kontrol(dene(r, "cift_kareler", f, 7)[1] == [0, 4, 16, 36], "cift_kareler doğru", "cift_kareler(7) → [0, 4, 16, 36]", "[x ** 2 for x in range(n) if x % 2 == 0]")
    if f := fonk(r, m, "tek_cift"):
        r.kontrol(dene(r, "tek_cift", f, [1, 2, 3])[1] == ["tek", "cift", "tek"], "tek_cift doğru", "tek_cift([1,2,3]) → ['tek','cift','tek']", "['cift' if x % 2 == 0 else 'tek' for x in sayilar]")
    if f := fonk(r, m, "ilk_n"):
        ok, s = dene(r, "ilk_n", f, itertools.count(), 5)
        r.kontrol(ok and s == [0, 1, 2, 3, 4], "ilk_n sonsuz üreteçte bile çalışıyor (tembel)", "ilk_n(itertools.count(), 5) → [0, 1, 2, 3, 4]", "it = iter(x); next(it) ile n kez al")
        r.kontrol(dene(r, "ilk_n", f, [1, 2], 5)[1] == [1, 2], "ilk_n kısa girdide durabiliyor", "ilk_n([1, 2], 5) → [1, 2] olmalı", "StopIteration'ı yakala")
    commit_hatirlat(r, "h09")


# ================================================================ HAFTA 10
HESAP_ORIJINAL = '''"""Mart Kampı · 10. hafta · test edilecek modül (değiştirme!)"""


def indirim_uygula(fiyat, oran):
    """fiyat: >= 0, oran: 0..1 arası. İndirimli fiyatı 2 basamağa yuvarlar."""
    if fiyat < 0:
        raise ValueError("fiyat negatif olamaz")
    if not 0 <= oran <= 1:
        raise ValueError("oran 0 ile 1 arasında olmalı")
    return round(fiyat * (1 - oran), 2)


def kdv_ekle(fiyat, kdv=0.20):
    """Varsayılan KDV %20."""
    return round(fiyat * (1 + kdv), 2)


def taksit_tutari(toplam, ay):
    """Sadece 1, 3, 6, 9, 12 ay taksit yapılabilir."""
    if ay not in (1, 3, 6, 9, 12):
        raise ValueError("geçersiz taksit sayısı")
    return round(toplam / ay, 2)


def ortalama(sayilar):
    if not sayilar:
        raise ValueError("boş liste")
    return sum(sayilar) / len(sayilar)


def sepet_toplami(sepet):
    """sepet: [(urun, adet, birim_fiyat), ...]"""
    return round(sum(adet * fiyat for _, adet, fiyat in sepet), 2)
'''

MUTANTLAR = [
    ("indirim yerine indirim tutarını döndürüyor", "return round(fiyat * (1 - oran), 2)", "return round(fiyat * oran, 2)"),
    ("oran > 1 kontrolü kaldırılmış", "if not 0 <= oran <= 1:", "if oran < 0:"),
    ("varsayılan KDV %18 olmuş", "def kdv_ekle(fiyat, kdv=0.20):", "def kdv_ekle(fiyat, kdv=0.18):"),
    ("geçersiz taksit artık hata vermiyor", 'raise ValueError("geçersiz taksit sayısı")', "pass"),
    ("boş liste için hata yerine 0 dönüyor", 'raise ValueError("boş liste")', "return 0"),
    ("sepet adetleri yok sayıyor", "return round(sum(adet * fiyat for _, adet, fiyat in sepet), 2)", "return round(sum(fiyat for _, adet, fiyat in sepet), 2)"),
]


def hafta10(r):
    if not paketleri_iste(r, "pytest"):
        return
    testler = CAL / "h10" / "test_hesap.py"
    kaynak = oku(testler)
    if not kaynak:
        r.hata("calisma/h10/test_hesap.py yok")
        return
    try:
        agac = ast.parse(kaynak)
    except SyntaxError as e:
        r.hata(f"test_hesap.py sözdizimi hatası: {e}")
        return
    test_fonk = [n for n in ast.walk(agac) if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    fixture = any("fixture" in ast.unparse(d) for n in ast.walk(agac) if isinstance(n, ast.FunctionDef) for d in n.decorator_list)
    r.kontrol(len(test_fonk) >= 6, f"{len(test_fonk)} test fonksiyonu", f"En az 6 test fonksiyonu olmalı (şu an {len(test_fonk)})")
    r.kontrol(fixture, "En az bir @pytest.fixture var", "Hiç fixture kullanılmamış", "Örn: örnek sepeti döndüren bir fixture")
    r.kontrol("pytest.raises" in kaynak, "pytest.raises ile hata durumu test ediliyor", "Hata fırlatan durumlar test edilmemiş", "with pytest.raises(ValueError): ...")
    if oku(CAL / "h10" / "hesap.py").strip() != HESAP_ORIJINAL.strip():
        r.uyari("hesap.py değiştirilmiş görünüyor — kontrol yine de orijinal sürümü kullanır")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copy(testler, tmp / "test_hesap.py")
        (tmp / "hesap.py").write_text(HESAP_ORIJINAL, encoding="utf-8")
        p = pytest_calistir(tmp, "test_hesap.py")
        if not r.kontrol(p.returncode == 0, "Testlerin doğru kodda geçiyor", "Testlerin doğru (orijinal) kodda bile kırılıyor", "Önce yerelde: pytest calisma/h10 -q", p.stdout[-800:]):
            return
        r.baslik("  Mutant avı: testlerin bozuk sürümleri yakalıyor mu?")
        yakalanan = 0
        for aciklama, eski, yeni in MUTANTLAR:
            assert eski in HESAP_ORIJINAL, eski
            (tmp / "hesap.py").write_text(HESAP_ORIJINAL.replace(eski, yeni, 1), encoding="utf-8")
            p = pytest_calistir(tmp, "test_hesap.py")
            if p.returncode != 0:
                yakalanan += 1
                r.ok(f"Yakalandı: {aciklama}")
            else:
                r.uyari(f"Kaçtı: {aciklama}")
        r.kontrol(yakalanan >= 5, f"{yakalanan}/6 mutant yakalandı", f"{yakalanan}/6 mutant yakalandı — en az 5 gerekli",
                  "Kaçanlar için sınır değerleri ve varsayılan argümanları test et")
    commit_hatirlat(r, "h10")


# ================================================================ HAFTA 11
def hafta11(r):
    if not shutil.which("bash"):
        r.hata("bash bulunamadı")
        return
    betik = CAL / "h11" / "yedekle.sh"
    kaynak = oku(betik)
    if not kaynak:
        r.hata("calisma/h11/yedekle.sh yok")
        return
    r.kontrol(re.search(r"(?m)^\s*(function\s+\w+|\w+\s*\(\)\s*\{?)", kaynak), "Betikte bir fonksiyon tanımı var", "Fonksiyon tanımı yok", "kopyala() { ... }")
    r.kontrol(re.search(r"\bcase\b", kaynak) and re.search(r"\besac\b", kaynak), "case ... esac kullanılmış", "case ifadesi yok", 'case "$uzanti" in csv|txt|log) ;; *) ... ;; esac')
    r.kontrol(re.search(r"\b(for|while)\b", kaynak), "Döngü kullanılmış", "for/while döngüsü yok")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        kay = tmp / "kaynak"
        kay.mkdir()
        for ad in ["a.csv", "b.csv", "c.csv", "d.txt", "e.log", "notlar.md"]:
            (kay / ad).write_text(f"{ad}\n", encoding="utf-8")

        def kos(*args):
            return calistir(["bash", str(betik), *args], cwd=tmp, zaman=20)

        p = kos()
        r.kontrol(p.returncode == 1 and re.search(r"(?i)kullan[ıi]m", p.stdout + p.stderr), "Argümansız: 'Kullanım' + exit 1",
                  f"Argümansız çalışınca kullanım mesajı + exit 1 bekleniyordu (gelen exit {p.returncode})", 'if [ $# -lt 2 ]; then echo "Kullanım: ..." >&2; exit 1; fi')
        p = kos("yok_boyle_klasor", "hedef")
        r.kontrol(p.returncode == 2, "Olmayan kaynak klasör: exit 2", f"Olmayan kaynak klasörde exit 2 bekleniyordu (gelen {p.returncode})", 'if [ ! -d "$1" ]; then ...; exit 2; fi')
        p = kos("kaynak", "hedef")
        hedef = tmp / "hedef"
        kopyalar = sorted(x.name for x in hedef.iterdir()) if hedef.exists() else []
        r.kontrol(p.returncode == 0 and kopyalar == ["a.csv", "b.csv", "c.csv"], "Varsayılan uzantı csv: 3 dosya kopyalandı",
                  f"Varsayılan (csv) çalıştırmada beklenen [a.csv, b.csv, c.csv], gelen {kopyalar} (exit {p.returncode})", "uzanti=${3:-csv}  ve  mkdir -p \"$2\"", p.stderr)
        r.kontrol(re.search(r"Kopyalanan:\s*3\b", p.stdout), "Özet: 'Kopyalanan: 3'", f"Çıktıda 'Kopyalanan: 3' yok. Gelen: {p.stdout.strip()[:120]!r}")
        p = kos("kaynak", "hedef2", "txt")
        kopyalar = sorted(x.name for x in (tmp / "hedef2").iterdir()) if (tmp / "hedef2").exists() else []
        r.kontrol(p.returncode == 0 and kopyalar == ["d.txt"] and re.search(r"Kopyalanan:\s*1\b", p.stdout), "txt uzantısı: 1 dosya",
                  f"txt ile beklenen [d.txt] ve 'Kopyalanan: 1', gelen {kopyalar}")
        p = kos("kaynak", "hedef3", "exe")
        r.kontrol(p.returncode == 3, "Desteklenmeyen uzantı: exit 3", f"exe gibi desteklenmeyen uzantıda exit 3 bekleniyordu (gelen {p.returncode})")
    cron = [s for s in oku(CAL / "h11" / "cron.txt").splitlines() if s.strip() and not s.strip().startswith("#")]
    r.kontrol(any(re.match(r"^\s*30\s+9\s+\*\s+\*\s+1-5\s+.*yedekle\.sh", s) for s in cron), "cron: hafta içi 09:30'da yedekle.sh",
              "calisma/h11/cron.txt içinde hafta içi 09:30 satırı yok", "dakika saat gün ay haftanın_günü → 30 9 * * 1-5 bash /tam/yol/yedekle.sh ...")
    commit_hatirlat(r, "h11")


# ================================================================ HAFTA 12
def hafta12(r):
    if not paketleri_iste(r, "pandas", "pytest"):
        return
    import pandas as pd
    k = CAL / "h12"
    betik = k / "birlestir.sh"
    aylik = sorted((VERI / "aylik").glob("*.csv"))
    birlesik = None
    with tempfile.TemporaryDirectory() as tmp:
        cikti = Path(tmp) / "birlesik.csv"
        if not betik.exists():
            r.hata("calisma/h12/birlestir.sh yok")
        else:
            p = calistir(["bash", str(betik), str(cikti), *[str(a) for a in aylik]])
            satirlar = oku(cikti).splitlines()
            beklenen = sum(len(oku(a).splitlines()) - 1 for a in aylik)
            baslik_sayisi = sum(1 for s in satirlar if s.startswith("tarih,"))
            r.kontrol(p.returncode == 0 and baslik_sayisi == 1 and len(satirlar) == beklenen + 1,
                      f"birlestir.sh: 1 başlık + {beklenen} satır", f"birlestir.sh: 1 başlık + {beklenen} satır bekleniyordu (gelen {len(satirlar)} satır, {baslik_sayisi} başlık)",
                      'head -n 1 "$2" > "$1"; for f in "${@:2}"; do tail -n +2 "$f" >> "$1"; done', p.stderr)
            if cikti.exists():
                birlesik = pd.read_csv(cikti)
        m = modul_yukle(r, k / "analiz.py")
        if m:
            src = oku(k / "analiz.py")
            r.kontrol('if __name__ == "__main__"' in src or "if __name__ == '__main__'" in src, "analiz.py komut satırından çalışabiliyor (main bloğu)",
                      "analiz.py'de if __name__ == \"__main__\": bloğu yok")
            if not any(inspect.isgeneratorfunction(v) for v in vars(m).values() if inspect.isfunction(v)):
                r.uyari("analiz.py'de generator fonksiyon yok — bir yerde yield kullanmayı dene")
            if f := fonk(r, m, "ozet"):
                veri = birlesik if birlesik is not None else pd.concat([pd.read_csv(a) for a in aylik], ignore_index=True)
                ok, oz = dene(r, "ozet", f, veri)
                if ok:
                    bek_top = round(veri["tutar"].sum(), 2)
                    bek_kat = veri.groupby("kategori")["adet"].sum().idxmax()
                    dogru = isinstance(oz, dict) and abs(float(oz.get("toplam_tutar", -1)) - bek_top) < 0.05 and oz.get("en_cok_satan_kategori") == bek_kat \
                        and oz.get("sehir_sayisi") == veri["sehir"].nunique()
                    r.kontrol(dogru, "ozet(df) doğru: toplam, en çok satan kategori, şehir sayısı", f"ozet yanlış ya da eksik anahtar: {oz!r}",
                              "En çok satan kategori: toplam ADET'e göre")
    testler = k / "test_analiz.py"
    if testler.exists():
        sayi = len(re.findall(r"(?m)^def test_", oku(testler)))
        r.kontrol(sayi >= 3, f"test_analiz.py: {sayi} test", "En az 3 test yaz")
        p = pytest_calistir(k, "test_analiz.py")
        r.kontrol(p.returncode == 0, "Kapanış testleri geçiyor", "test_analiz.py başarısız", None, p.stdout[-800:])
    else:
        r.hata("calisma/h12/test_analiz.py yok")
    readme = oku(KOK / "README.md")
    r.kontrol(re.search(r"(?i)kapan[ıi]ş", readme), "README'de Kapanış Projesi bölümü var", "README.md'de 'Kapanış' başlıklı bölüm yok", "## Kapanış Projesi: ne yapıyor, nasıl çalıştırılır")
    commit_hatirlat(r, "h12")


KONTROLLER = {0: hafta0, 1: hafta1, 2: hafta2, 3: hafta3, 4: hafta4, 5: hafta5, 6: hafta6,
              7: hafta7, 8: hafta8, 9: hafta9, 10: hafta10, 11: hafta11, 12: hafta12}


# ---------------------------------------------------------------- ilerleme
def ilerleme_oku():
    try:
        return json.loads(ILERLEME.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def ilerleme_yaz(hafta):
    d = ilerleme_oku()
    d[str(hafta)] = {"baslik": HAFTALAR[hafta][0], "tarih": datetime.now().strftime("%Y-%m-%d %H:%M")}
    ILERLEME.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def durum():
    d = ilerleme_oku()
    print(kalin("\n  MART KAMPI · mini projeler") + soluk("   (python3 kontrol.py <hafta>)\n"))
    siradaki = None
    for h, (baslik, tarih) in HAFTALAR.items():
        if str(h) in d:
            isaret, not_ = yesil("✓"), soluk(d[str(h)]["tarih"][:10])
        else:
            isaret, not_ = soluk("·"), ""
            if siradaki is None:
                siradaki = h
        print(f"  {isaret} {h:>2}  {baslik:<38} {soluk(tarih):<22} {not_}")
    tamam = len([h for h in HAFTALAR if str(h) in d])
    dolu = round(24 * tamam / len(HAFTALAR))
    print(f"\n  [{yesil('█' * dolu)}{soluk('░' * (24 - dolu))}] {tamam}/{len(HAFTALAR)} rozet")
    if siradaki is not None:
        print(f"  Sıradaki: {kalin(f'python3 kontrol.py {siradaki}')}  ·  {HAFTALAR[siradaki][0]}  (GOREVLER.md)\n")
    else:
        print(kalin("  Hepsi tamam. Proje dönemine hoş geldin!\n"))


def rozet(hafta):
    baslik = HAFTALAR[hafta][0]
    genislik = max(34, len(baslik) + 8)
    print()
    print(yesil("  ┌" + "─" * genislik + "┐"))
    print(yesil("  │") + kalin(f"  HAFTA {hafta} TAMAM".ljust(genislik)) + yesil("│"))
    print(yesil("  │") + f"  {baslik}".ljust(genislik) + yesil("│"))
    print(yesil("  └" + "─" * genislik + "┘"))
    print(soluk(f"  Kaydet: git add -A && git commit -m \"Hafta {hafta}: {baslik} ✓\" && git push\n"))


def main(argv):
    global AYRINTI
    AYRINTI = "-v" in argv
    argv = [a for a in argv if a != "-v"]
    if not argv:
        durum()
        return 0
    try:
        hafta = int(argv[0])
        kontrol = KONTROLLER[hafta]
    except (ValueError, KeyError):
        print("Kullanım: python3 kontrol.py [0-12] [-v]")
        return 2
    print(kalin(f"\n  Hafta {hafta} · {HAFTALAR[hafta][0]}") + soluk(f"  ({HAFTALAR[hafta][1]})"))
    r = Rapor()
    try:
        kontrol(r)
    except Exception:  # noqa: BLE001 — kontrolün kendisi çökerse bile anlaşılır mesaj
        r.hata("Kontrol beklenmedik şekilde durdu", "Bu mesajı ve -v çıktısını not et", traceback.format_exc(limit=4))
    print()
    if r.hata_sayisi == 0 and r.ok_sayisi > 0:
        ilerleme_yaz(hafta)
        rozet(hafta)
        return 0
    print(f"  {kirmizi(str(r.hata_sayisi) + ' eksik')} · {yesil(str(r.ok_sayisi) + ' tamam')}" + (f" · {sari(str(r.uyari_sayisi) + ' uyarı')}" if r.uyari_sayisi else ""))
    print(soluk("  Düzelt, tekrar çalıştır. Takıldığın yer için GOREVLER.md'deki ipuçlarına bak.\n"))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
