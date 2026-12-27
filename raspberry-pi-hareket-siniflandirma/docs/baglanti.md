# Donanım bağlantıları

## MPU-6050 → ESP32-WROOM-32

| MPU-6050 | ESP32 |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO21 |
| SCL | GPIO22 |
| XDA, XCL, AD0, INT | Bağlanmayacak (bu firmware için) |

Sensör I²C adresi varsayılan olarak `0x68` kabul edilir.

## ESP32 → Raspberry Pi 4 UART

| ESP32 | Raspberry Pi 4 | Fiziksel pin |
|---|---|---|
| GPIO17 (UART2 TX) | GPIO15 (UART RXD) | Pin 10 |
| GPIO16 (UART2 RX) | GPIO14 (UART TXD) | Pin 8 |
| GND | GND | Örn. Pin 6 |

UART hatları çapraz bağlanır. GND ortak olmalıdır. Her iki kartın UART lojik seviyesi 3.3 V'tur; 5 V sinyal bağlamayın.

Bu uygulamada ESP32 sensör verisini Raspberry Pi'ye gönderir. Pi'den ESP32'ye komut gönderme kullanılmıyorsa ESP32 RX (GPIO16) ile Pi TX (GPIO14) hattı veri akışı için zorunlu değildir; ancak iki yönlü UART bağlantısı için tabloda gösterildiği şekilde bağlanabilir.

## Seri haberleşme

- Baud rate: 115200
- Format: 8 data bit, no parity, 1 stop bit (8N1)
- ESP32 UART2: RX=GPIO16, TX=GPIO17
- Raspberry Pi portu: `/dev/serial0`
