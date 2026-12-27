import serial
import csv
import time
import os
import math
from datetime import datetime

# UART baglanti ayarlari
PORT = "/dev/serial0"
BAUD_RATE = 115200

# Veri toplama ayarlari
SURE = 30

# Yeni veri klasoru
KLASOR = "veriler_son"

# Gecerli hareket siniflari
SINIFLAR = ["idle", "walking", "shake", "hand_wave"]

# Sensor sutunlari
SUTUNLAR = [
    "timestamp", "ax", "ay", "az",
    "gx", "gy", "gz"
]

os.makedirs(KLASOR, exist_ok=True)


def veri_kaydet():

    print("\n================================")
    print(" YENI HAREKET VERISI TOPLAMA")
    print("================================")

    print("\nHareket siniflari:")

    for i, sinif in enumerate(SINIFLAR, start=1):
        print(f"{i}. {sinif}")

    secim = input(
        "\nKaydedilecek hareketi secin (1-4): "
    ).strip()

    if secim not in ["1", "2", "3", "4"]:
        print("Gecersiz secim!")
        return

    etiket = SINIFLAR[int(secim) - 1]

    onay = input(
        f"\n'{etiket}' hareketi icin "
        f"30 saniyelik kayit baslatilsin mi? (e/h): "
    ).strip().lower()

    if onay != "e":
        print("Kayit iptal edildi.")
        return

    dosya_adi = os.path.join(
        KLASOR,
        f"{etiket}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    )

    try:

        with serial.Serial(
            PORT,
            BAUD_RATE,
            timeout=1
        ) as ser:

            print("\nESP32 baglantisi kuruldu.")

            time.sleep(2)
            ser.reset_input_buffer()

            kayit_sayisi = 0
            hatali_satir = 0

            baslangic = time.monotonic()

            with open(
                dosya_adi,
                "w",
                newline=""
            ) as dosya:

                writer = csv.writer(dosya)

                writer.writerow(SUTUNLAR)

                print("\nKayit basladi!")
                print("Hareket:", etiket)
                print("Sure:", SURE, "saniye")
                print("Durdurmak icin CTRL+C\n")

                while time.monotonic() - baslangic < SURE:

                    satir = ser.readline().decode(
                        "utf-8",
                        errors="ignore"
                    ).strip()

                    if not satir:
                        continue

                    parcalar = satir.split(",")

                    # Tam olarak 7 sutun bekleniyor
                    if len(parcalar) != 7:
                        continue

                    try:

                        degerler = [
                            float(x) for x in parcalar
                        ]

                        # NaN ve sonsuz degerleri kontrol et
                        if not all(
                            math.isfinite(x)
                            for x in degerler
                        ):
                            hatali_satir += 1
                            continue

                        writer.writerow(degerler)
                        kayit_sayisi += 1

                    except ValueError:

                        hatali_satir += 1
                        continue

                dosya.flush()
                os.fsync(dosya.fileno())

        print("\n================================")
        print(" KAYIT TAMAMLANDI")
        print("================================")

        print("Etiket:", etiket)
        print("Toplam ornek:", kayit_sayisi)
        print("Hatali satir:", hatali_satir)
        print("Dosya:", dosya_adi)

        if kayit_sayisi < 1000:

            print("\nUYARI: Ornek sayisi beklenenden az!")
            print("Bu kaydi kullanmadan once kontrol et.")

        else:

            print("\nKayit ornek sayisi uygun gorunuyor.")

    except KeyboardInterrupt:

        print("\nKayit kullanici tarafindan durduruldu.")

    except serial.SerialException as hata:

        print("\nSeri port hatasi:", hata)

    except OSError as hata:

        print("\nDosya hatasi:", hata)


if __name__ == "__main__":
    veri_kaydet()

