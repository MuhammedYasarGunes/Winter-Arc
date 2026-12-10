"""Mart Kampı · 10. hafta · test edilecek modül (değiştirme!)"""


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
