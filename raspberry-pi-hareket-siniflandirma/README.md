# ESP32 ve Raspberry Pi Tabanlı Hareket Sınıflandırma Sistemi

MPU-6050 ivmeölçer/j​​iroskop verilerini ESP32 ile okuyup UART üzerinden Raspberry Pi 4'e aktaran ve Raspberry Pi üzerinde Python tabanlı makine öğrenmesiyle dört hareket sınıfını tanıyan gömülü sistem projesi.

## Hareket sınıfları

- `idle` — Hareketsiz
- `walking` — Yürüme
- `shake` — Sallama
- `hand_wave` — El sallama

## Donanım

- Raspberry Pi 4
- ESP32-WROOM-32 DevKit
- MPU-6050

## Yazılım mimarisi

```text
MPU-6050
   │ I²C (SDA=GPIO21, SCL=GPIO22)
   ▼
ESP32-WROOM-32
   │ UART2, 115200 baud (TX2=GPIO17, RX2=GPIO16)
   ▼
Raspberry Pi 4
   │ Python: veri kaydı → ön işleme → özellik çıkarımı
   ▼
Random Forest sınıflandırıcısı
   ▼
Canlı hareket tahmini
```

ESP32, sensör verilerini hem USB seri bağlantısına (`Serial`) hem de UART2 üzerinden Raspberry Pi'ye (`Serial2`) gönderir. Raspberry Pi tarafındaki canlı sınıflandırma kodu `/dev/serial0` portunu kullanır.

## Depo yapısı

```text
.
├── firmware/
│   └── esp32/
│       ├── platformio.ini
│       └── src/
│           └── main.cpp
├── raspberry_pi/
│   ├── canli_siniflandirma.py
│   ├── model_egit.py
│   ├── veri_hazirla.py
│   ├── veri_kaydet.py
│   └── requirements.txt
├── docs/
│   └── baglanti.md
├── .gitignore
└── README.md
```

Ham sensör kayıtları, oluşturulan veri kümeleri, sanal ortamlar, derleme çıktıları ve eğitilmiş model dosyaları depoya eklenmez. Model, Raspberry Pi üzerinde veri hazırlama ve eğitim adımları tamamlandıktan sonra yerel olarak oluşturulur.

## 1. Donanım bağlantıları

Ayrıntılı bağlantı tablosu için [`docs/baglanti.md`](docs/baglanti.md) dosyasına bakın.

Önemli: ESP32 ve Raspberry Pi UART hatları çapraz bağlanmalıdır (ESP32 TX → Pi RX, ESP32 RX → Pi TX). GND ortak olmalıdır. GPIO pinlerine 5 V uygulamayın.

## 2. ESP32 firmware kurulumu

1. VS Code ve PlatformIO eklentisini kurun.
2. `firmware/esp32` klasörünü PlatformIO projesi olarak açın.
3. ESP32 kartını USB ile bilgisayara bağlayın.
4. PlatformIO üzerinden **Build** ve ardından **Upload** işlemlerini çalıştırın.
5. İsteğe bağlı olarak Serial Monitor'ü 115200 baud ile açıp sensör çıktısını kontrol edin.

PlatformIO yapılandırmasında bilgisayara özgü COM portu sabitlenmemiştir; PlatformIO portu otomatik algılayabilir. Gerekirse kendi sisteminizde upload/monitor portunu PlatformIO ayarlarından seçin.

### Sensör ayarları

Firmware, MPU-6050'yi uyandırır ve register değerlerini geri okuyarak yapılandırmayı doğrular:

- İvmeölçer: ±4 g (`ACCEL_CONFIG = 0x08`)
- Jiroskop: ±500 °/s (`GYRO_CONFIG = 0x08`)
- İvmeölçer ölçeği: 8192 LSB/g
- Jiroskop ölçeği: 65.5 LSB/(°/s)
- Örnekleme döngüsü: yaklaşık 50 Hz

## 3. Raspberry Pi UART ayarı

Raspberry Pi'de seri portu etkinleştirin:

```bash
sudo raspi-config
```

`Interface Options` → `Serial Port` menüsünde:

- Login shell over serial: **No**
- Serial port hardware: **Yes**

Ayarları kaydedip çıkın. Gerekirse Raspberry Pi'yi yeniden başlatın. Seri portun varlığını kontrol edin:

```bash
ls -l /dev/serial0
```

## 4. Python ortamını hazırlama

Raspberry Pi üzerinde depo içindeki Python klasörüne geçin:

```bash
cd raspberry_pi
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 5. Veri toplama

ESP32 firmware'i çalışır ve UART kablosu bağlı olmalıdır. `raspberry_pi` klasöründeyken:

```bash
python veri_kaydet.py
```

Program hareket sınıfını seçtirir ve 30 saniyelik kayıt alır. Kayıtlar `raspberry_pi/veriler_son/` klasörüne yazılır. Bu klasör Git tarafından yok sayılır.

## 6. Veri hazırlama ve model eğitimi

`veri_hazirla.py`, `veriler/` ve `veriler_son/` klasörlerindeki kayıtları tarar. Eğitim için kullanılan kayıtlar ve kalite nedeniyle hariç tutulan dosyalar betik içinde tanımlıdır.

Veri hazırlama:

```bash
python veri_hazirla.py
```

Bu adım `hazir_veri/` klasöründe özellik pencerelerini ve eğitim/test ayrımlarını üretir. Pencereler dosya bazında gruplandırılır; aynı kayıt dosyasından gelen pencerelerin hem eğitim hem test tarafına dağılmasını önlemek için `StratifiedGroupKFold` kullanılır.

Model eğitimi:

```bash
python model_egit.py
```

Eğitim betiği Random Forest modelini eğitir, test metriklerini yazdırır ve `hareket_modeli.pkl` dosyasını oluşturur.

## 7. Canlı sınıflandırma

Eğitilmiş model oluşturulduktan ve ESP32–Raspberry Pi UART bağlantısı kurulduktan sonra:

```bash
python canli_siniflandirma.py
```

Program 91 örnekli kayan pencere kullanır ve altı sensör ekseninden (ax, ay, az, gx, gy, gz) yedi istatistiksel özellik çıkarır. Her tahmin için sınıf ve model olasılıkları terminale yazdırılır. Program `Ctrl+C` ile durdurulur.

Varsayılan seri port `/dev/serial0`, baud hızı 115200'dür. Farklı bir port kullanıyorsanız `canli_siniflandirma.py` ve `veri_kaydet.py` içindeki `PORT` değişkenini güncelleyin.

## Veri ve model notları

- Bu GitHub sürümünde ham sensör CSV dosyaları ve eğitilmiş `.pkl` modelleri bulunmaz.
- Kendi veri kayıtlarınızı `raspberry_pi/veriler/` veya `raspberry_pi/veriler_son/` klasörlerine koyun.
- `veri_hazirla.py` içindeki dosya listeleri, ölçüm aralıkları ve dışlama listesi kendi veri kayıtlarınıza göre kontrol edilmelidir.
- Model performansı veri kalitesine, kayıt sayısına ve kullanılan eğitim/test ayrımına bağlıdır. Farklı bir veri kümesinde önceki deney metriklerinin aynısı beklenmemelidir.
- Firmware ve Python tarafındaki seri veri formatı birbiriyle uyumlu olmalıdır: `timestamp,ax,ay,az,gx,gy,gz`.

## Güvenlik ve gizlilik

GitHub'a yüklemeden önce dosyalarda Wi-Fi parolası, erişim anahtarı, kişisel veri, cihaz IP adresi veya özel seri port bilgisi bulunmadığını kontrol edin. `.gitignore`, veri ve model çıktılarının yanlışlıkla eklenmesini önlemek için hazırlanmıştır; Git'e daha önce eklenmiş dosyaları otomatik olarak depodan kaldırmaz.

## Lisans

Bu depoya henüz bir açık kaynak lisansı eklenmemiştir. Bir lisans seçmeden önce ders/proje gerekliliklerini ve kullanılan kütüphanelerin lisanslarını kontrol edin.
