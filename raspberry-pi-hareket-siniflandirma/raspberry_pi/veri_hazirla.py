
import os
import glob
import numpy as np
import pandas as pd

from sklearn.model_selection import StratifiedGroupKFold


# =====================================================
# GENEL AYARLAR
# =====================================================

VERI_KLASORLERI = ["veriler", "veriler_son"]
CIKTI_KLASORU = "hazir_veri"

SENSOR_SUTUNLARI = ["ax", "ay", "az", "gx", "gy", "gz"]

SINIFLAR = ["idle", "walking", "shake", "hand_wave"]

# MPU-6050 olcum araliklari
ACC_LIMIT = 4.0
GYRO_LIMIT = 1000.0

# Yaklasik 2 saniyelik pencere
PENCERE_BOYUTU = 91

# Yaklasik %50 ortusme
ADIM = 45

SEED = 42

# Kalite kontrolu nedeniyle kullanilmayacak kayitlar
HARIC_TUT = [
    "hand_wave_20261226_112510.csv",
    "hand_wave_20261226_113701.csv",
    "walking_20261226_110515.csv"
]


# =====================================================
# DOSYA ADINDAN SINIF BELIRLEME
# =====================================================

def etiket_bul(dosya_adi):
    """Dosya adindan hareket sinifini belirler."""

    if dosya_adi.startswith("hand_wave_"):
        return "hand_wave"

    etiket = dosya_adi.split("_")[0]

    if etiket in SINIFLAR:
        return etiket

    return None


# =====================================================
# VERI TEMIZLEME
# =====================================================

def veri_temizle(df, dosya_adi):
    """Eksik ve fiziksel olcum araligi disindaki degerleri temizler."""

    gerekli = ["timestamp"] + SENSOR_SUTUNLARI

    if not all(kolon in df.columns for kolon in gerekli):
        print("Sutun hatasi:", dosya_adi)
        return None

    df = df[gerekli].copy()

    for kolon in gerekli:
        df[kolon] = pd.to_numeric(
            df[kolon],
            errors="coerce"
        )

    df = df.replace([np.inf, -np.inf], np.nan)

    df = df.dropna(
        subset=["timestamp"]
    ).reset_index(drop=True)

    if df.empty:
        return None

    ivme_sutunlari = ["ax", "ay", "az"]
    gyro_sutunlari = ["gx", "gy", "gz"]

    # Fiziksel olcum araligi kontrolleri
    hatali_ivme = df[ivme_sutunlari].abs() > ACC_LIMIT
    hatali_gyro = df[gyro_sutunlari].abs() > GYRO_LIMIT

    hatali_olcum = hatali_ivme | hatali_gyro

    hatali_sayisi = int(hatali_olcum.sum().sum())

    if hatali_sayisi > 0:
        print(
            f"  {dosya_adi}: {hatali_sayisi} "
            "sinir disi sensor degeri duzeltiliyor."
        )

        for kolon in SENSOR_SUTUNLARI:
            df.loc[hatali_olcum[kolon], kolon] = np.nan

    # Eksik sensor degerlerini interpolasyonla duzelt
    df[SENSOR_SUTUNLARI] = df[SENSOR_SUTUNLARI].interpolate(
        method="linear",
        limit_direction="both"
    )

    df = df.dropna(
        subset=SENSOR_SUTUNLARI
    ).reset_index(drop=True)

    return df


# =====================================================
# OZELLIK CIKARIMI
# =====================================================

def ozellik_cikar(pencere):
    """Sensor eksenlerinden istatistiksel ozellikler cikarir."""

    ozellikler = {}

    for sutun in SENSOR_SUTUNLARI:

        veri = pencere[sutun].to_numpy(dtype=float)

        ozellikler[f"{sutun}_mean"] = np.mean(veri)
        ozellikler[f"{sutun}_std"] = np.std(veri)
        ozellikler[f"{sutun}_min"] = np.min(veri)
        ozellikler[f"{sutun}_max"] = np.max(veri)
        ozellikler[f"{sutun}_range"] = np.ptp(veri)
        ozellikler[f"{sutun}_median"] = np.median(veri)
        ozellikler[f"{sutun}_energy"] = np.mean(veri ** 2)

    return ozellikler


# =====================================================
# VERI HAZIRLAMA
# =====================================================

def veri_hazirla():

    tum_pencereler = []

    dosyalar = []

    # Birden fazla veri klasorunu tara
    for klasor in VERI_KLASORLERI:

        if not os.path.isdir(klasor):
            print("UYARI: Klasor bulunamadi:", klasor)
            continue

        dosyalar.extend(
            glob.glob(
                os.path.join(klasor, "*.csv")
            )
        )

    dosyalar = sorted(dosyalar)

    print("Bulunan CSV dosyasi:", len(dosyalar))

    kullanilan_dosyalar = set()

    for dosya in dosyalar:

        dosya_adi = os.path.basename(dosya)

        # Kalite nedeniyle haric tutulan dosyalar
        if dosya_adi in HARIC_TUT:
            print("Kalite nedeniyle dislandi:", dosya_adi)
            continue

        etiket = etiket_bul(dosya_adi)

        if etiket is None:
            print("Taninmayan sinif, atlandi:", dosya_adi)
            continue

        try:

            df = pd.read_csv(dosya)

            df = veri_temizle(df, dosya_adi)

            if df is None or len(df) < PENCERE_BOYUTU:
                print("Yetersiz veri:", dosya_adi)
                continue

            pencere_sayisi = 0

            for baslangic in range(
                0,
                len(df) - PENCERE_BOYUTU + 1,
                ADIM
            ):

                bitis = baslangic + PENCERE_BOYUTU

                pencere = df.iloc[baslangic:bitis]

                ozellikler = ozellik_cikar(pencere)

                ozellikler["label"] = etiket
                ozellikler["dosya"] = dosya_adi

                tum_pencereler.append(ozellikler)

                pencere_sayisi += 1

            if pencere_sayisi > 0:
                kullanilan_dosyalar.add(dosya_adi)

            print(
                f"{dosya_adi}: {pencere_sayisi} pencere"
            )

        except Exception as hata:

            print(
                "Dosya hatasi:",
                dosya_adi,
                hata
            )

    return pd.DataFrame(tum_pencereler), kullanilan_dosyalar


# =====================================================
# ANA PROGRAM
# =====================================================

if __name__ == "__main__":

    print("\nPencereleme ve ozellik cikarimi basliyor...\n")

    veri, kullanilan_dosyalar = veri_hazirla()

    if veri.empty:
        print("HATA: Kullanilabilir veri bulunamadi.")
        raise SystemExit

    os.makedirs(
        CIKTI_KLASORU,
        exist_ok=True
    )

    # Tum ozellikleri kaydet
    veri.to_csv(
        os.path.join(
            CIKTI_KLASORU,
            "tum_ozellikler.csv"
        ),
        index=False
    )

    print("\nToplam pencere:", len(veri))

    print("\nSinif dagilimi:")
    print(veri["label"].value_counts())

    # Sinif basina farkli dosya sayisi
    dosya_dagilimi = veri.groupby("label")["dosya"].nunique()

    print("\nSinif basina dosya sayisi:")
    print(dosya_dagilimi)

    # Her sinifta en az 4 farkli dosya bulunmali
    if len(dosya_dagilimi) != len(SINIFLAR):
        print("\nHATA: Beklenen dort sinifin tamami bulunamadi.")
        raise SystemExit

    if dosya_dagilimi.min() < 4:
        print(
            "\nHATA: En az bir sinifta 4 farkli dosya bulunmuyor."
        )
        raise SystemExit

    X = veri.drop(
        columns=["label", "dosya"]
    )

    y = veri["label"]

    gruplar = veri["dosya"]

    # Dosya bazli stratified veri bolme
    bolucu = StratifiedGroupKFold(
        n_splits=4,
        shuffle=True,
        random_state=SEED
    )

    egitim_indeksleri, test_indeksleri = next(
        bolucu.split(
            X,
            y,
            groups=gruplar
        )
    )

    egitim = veri.iloc[egitim_indeksleri].copy()

    test = veri.iloc[test_indeksleri].copy()

    # Egitim ve test verilerini kaydet
    egitim.to_csv(
        os.path.join(
            CIKTI_KLASORU,
            "egitim_verisi.csv"
        ),
        index=False
    )

    test.to_csv(
        os.path.join(
            CIKTI_KLASORU,
            "test_verisi.csv"
        ),
        index=False
    )

    print("\nVeri bolme tamamlandi.")

    print("Egitim penceresi:", len(egitim))
    print("Test penceresi:", len(test))

    print(
        "Egitim orani: %",
        round(len(egitim) / len(veri) * 100, 2)
    )

    print(
        "Test orani: %",
        round(len(test) / len(veri) * 100, 2)
    )

    print("\nEgitim sinif dagilimi:")
    print(egitim["label"].value_counts())

    print("\nTest sinif dagilimi:")
    print(test["label"].value_counts())

    # Dosya bazli veri sizintisi kontrolu
    ortak = set(egitim["dosya"]) & set(test["dosya"])

    print("\nDosya bazli veri sizintisi kontrolu:")
    print("Ortak dosya sayisi:", len(ortak))

    if len(ortak) != 0:

        print("HATA: Veri sizintisi tespit edildi!")

    else:

        print("BASARILI: Dosya bazli veri sizintisi yok.")

    print("\nKullanilan farkli CSV dosyasi:", len(kullanilan_dosyalar))

    print(
        "\nDosyalar",
        CIKTI_KLASORU,
        "klasorune kaydedildi."
    )

