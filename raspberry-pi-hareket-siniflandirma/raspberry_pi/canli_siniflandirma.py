

import time
import serial
import joblib
import numpy as np
import pandas as pd
from collections import deque

# Seri haberlesme ayarlari
PORT = "/dev/serial0"
BAUD_RATE = 115200

# Egitim ile ayni pencereleme ayarlari
PENCERE_BOYUTU = 91
ADIM = 45

SENSOR_SUTUNLARI = ["ax", "ay", "az", "gx", "gy", "gz"]

# Egitilmis modeli yukle
kayit = joblib.load("hareket_modeli.pkl")

model = kayit["model"]
ozellik_isimleri = kayit["features"]
siniflar = kayit["classes"]

print("Hareket siniflandirma sistemi baslatiliyor...")
print("Siniflar:", siniflar)
print("Ozellik sayisi:", len(ozellik_isimleri))

# Son 91 sensor olcumunu tut
tampon = deque(maxlen=PENCERE_BOYUTU)


def ozellik_cikar(pencere):
    """Egitimdeki 42 ozelligi ayni sirayla hesaplar."""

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


def main():
    try:
        with serial.Serial(PORT, BAUD_RATE, timeout=2) as ser:

            time.sleep(2)
            ser.reset_input_buffer()

            print("\nSeri baglanti kuruldu.")
            print("Sensor hareketlerini bekliyorum...\n")
            print("Durdurmak icin CTRL+C\n")

            sayac = 0

            while True:

                satir = ser.readline().decode(
                    "utf-8",
                    errors="replace"
                ).strip()

                if not satir:
                    continue

                parcalar = satir.split(",")

                if len(parcalar) != 7:
                    continue

                try:
                    olcum = [float(x) for x in parcalar]
                except ValueError:
                    continue

                # Timestamp degeri ayri tutulur
                sensor_verisi = olcum[1:]

                tampon.append(sensor_verisi)

                if len(tampon) < PENCERE_BOYUTU:
                    continue

                sayac += 1

                if sayac < ADIM:
                    continue

                sayac = 0

                # Son 91 sensor olcumunden pencere olustur
                pencere = pd.DataFrame(
                    list(tampon),
                    columns=SENSOR_SUTUNLARI
                )

                # Egitimdeki 42 ozelligi hesapla
                ozellikler = ozellik_cikar(pencere)

                # Tum canli sensor ozelliklerini goster
                print("\n--- CANLI SENSOR OZELLIKLERI ---")

                for sutun in SENSOR_SUTUNLARI:
                    print(
                        f"{sutun}: "
                        f"mean={ozellikler[f'{sutun}_mean']:.3f}, "
                        f"std={ozellikler[f'{sutun}_std']:.3f}, "
                        f"min={ozellikler[f'{sutun}_min']:.3f}, "
                        f"max={ozellikler[f'{sutun}_max']:.3f}, "
                        f"range={ozellikler[f'{sutun}_range']:.3f}, "
                        f"median={ozellikler[f'{sutun}_median']:.3f}, "
                        f"energy={ozellikler[f'{sutun}_energy']:.3f}"
                    )

                # Modelin bekledigi ozellik sirasini kullan
                X = pd.DataFrame(
                    [ozellikler],
                    columns=ozellik_isimleri
                )

                # Hareket tahmini
                tahmin = model.predict(X)[0]

                # Tahmin olasiliklari
                olasiliklar = model.predict_proba(X)[0]

                print("\nAlgilanan hareket:", tahmin)
                print("\nSiniflandirma olasiliklari:")

                for sinif, olasilik in zip(siniflar, olasiliklar):
                    print(f"{sinif}: %{olasilik * 100:.2f}")

                print("-" * 45)

    except KeyboardInterrupt:
        print("\nSiniflandirma durduruldu.")

    except serial.SerialException as hata:
        print("Seri port hatasi:", hata)


if __name__ == "__main__":
    main()

