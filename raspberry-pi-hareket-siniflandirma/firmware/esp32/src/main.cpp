
#include <Arduino.h>
#include <Wire.h>

#define SDA_PIN 21
#define SCL_PIN 22
#define MPU_ADDR 0x68

// UART2 pinleri
#define UART_RX_PIN 16
#define UART_TX_PIN 17

// MPU-6050 register adresleri
#define PWR_MGMT_1   0x6B
#define ACCEL_CONFIG 0x1C
#define GYRO_CONFIG  0x1B
#define ACCEL_XOUT_H 0x3B

// Register'a bir byte yazma
bool writeRegister(byte reg, byte value) {
    Wire.beginTransmission(MPU_ADDR);
    Wire.write(reg);
    Wire.write(value);

    return Wire.endTransmission() == 0;
}

// Register'dan bir byte okuma
bool readRegister(byte reg, byte &value) {
    Wire.beginTransmission(MPU_ADDR);
    Wire.write(reg);

    if (Wire.endTransmission(false) != 0) {
        return false;
    }

    if (Wire.requestFrom(MPU_ADDR, (uint8_t)1) != 1) {
        return false;
    }

    value = Wire.read();
    return true;
}

// 16 bit sensör verisi okuma
int16_t read16() {
    uint16_t value = ((uint16_t)Wire.read() << 8);
    value |= Wire.read();

    return (int16_t)value;
}

// Sensör yapılandırmasını doğrulama
bool verifyConfiguration() {
    byte accelConfig;
    byte gyroConfig;

    if (!readRegister(ACCEL_CONFIG, accelConfig)) {
        Serial.println("HATA: ACCEL_CONFIG okunamadi!");
        return false;
    }

    if (!readRegister(GYRO_CONFIG, gyroConfig)) {
        Serial.println("HATA: GYRO_CONFIG okunamadi!");
        return false;
    }

    Serial.print("ACCEL_CONFIG: 0x");
    Serial.println(accelConfig, HEX);

    Serial.print("GYRO_CONFIG: 0x");
    Serial.println(gyroConfig, HEX);

    // Ivmeolcer +/-4g
    bool accelOK = (accelConfig & 0x18) == 0x08;

    // Jiroskop +/-500 derece/s
    bool gyroOK = (gyroConfig & 0x18) == 0x08;

    if (accelOK && gyroOK) {
        Serial.println(
            "BASARILI: +/-4g ve +/-500 deg/s ayarlari dogrulandi."
        );
        return true;
    }

    Serial.println("HATA: Sensor olcum araligi dogrulanamadi!");
    return false;
}

void setup() {

    // Bilgisayar USB seri haberlesmesi
    Serial.begin(115200);

    // Raspberry Pi UART haberlesmesi
    Serial2.begin(
        115200,
        SERIAL_8N1,
        UART_RX_PIN,
        UART_TX_PIN
    );

    delay(1000);

    Wire.begin(SDA_PIN, SCL_PIN);
    Wire.setClock(400000);

    Serial.println("\nMPU-6050 baslatiliyor...");

    // Sensoru uyku modundan cikar
    if (!writeRegister(PWR_MGMT_1, 0x00)) {
        Serial.println("HATA: MPU-6050 baslatilamadi!");
        while (true) delay(1000);
    }

    delay(100);

    // Ivmeolcer araligi: +/-4g
    if (!writeRegister(ACCEL_CONFIG, 0x08)) {
        Serial.println("HATA: Ivmeolcer ayarlanamadi!");
        while (true) delay(1000);
    }

    // Jiroskop araligi: +/-500 derece/s
    if (!writeRegister(GYRO_CONFIG, 0x08)) {
        Serial.println("HATA: Jiroskop ayarlanamadi!");
        while (true) delay(1000);
    }

    // Sensor yapilandirmasini dogrula
    if (!verifyConfiguration()) {
        while (true) delay(1000);
    }

    Serial.println("MPU-6050 basariyla baslatildi.");
    Serial.println("Olcum araligi: Accel +/-4g, Gyro +/-500 deg/s");
    Serial.println("UART2: Raspberry Pi baglantisi hazir.");
    Serial.println("Zaman,AX,AY,AZ,GX,GY,GZ");

    // Raspberry Pi'ye CSV basligi gonder
    Serial2.println("timestamp,ax,ay,az,gx,gy,gz");
}

void loop() {

    // Sensorun baslangic register adresini sec
    Wire.beginTransmission(MPU_ADDR);
    Wire.write(ACCEL_XOUT_H);

    if (Wire.endTransmission(false) != 0) {
        Serial.println("HATA: Register okunamadi!");
        delay(100);
        return;
    }

    // 6 eksen + sicaklik = 14 byte
    byte received = Wire.requestFrom(MPU_ADDR, (uint8_t)14);

    if (received != 14) {
        Serial.println("HATA: Sensor verisi alinamadi!");
        delay(100);
        return;
    }

    int16_t axRaw = read16();
    int16_t ayRaw = read16();
    int16_t azRaw = read16();

    read16(); // Sicaklik verisi

    int16_t gxRaw = read16();
    int16_t gyRaw = read16();
    int16_t gzRaw = read16();

    // +/-4g hassasiyeti: 8192 LSB/g
    float ax = axRaw / 8192.0;
    float ay = ayRaw / 8192.0;
    float az = azRaw / 8192.0;

    // +/-500 derece/s hassasiyeti: 65.5 LSB/(derece/s)
    float gx = gxRaw / 65.5;
    float gy = gyRaw / 65.5;
    float gz = gzRaw / 65.5;

    // USB seri monitore veri gonder
    Serial.print(millis());
    Serial.print(",");
    Serial.print(ax, 3);
    Serial.print(",");
    Serial.print(ay, 3);
    Serial.print(",");
    Serial.print(az, 3);
    Serial.print(",");
    Serial.print(gx, 2);
    Serial.print(",");
    Serial.print(gy, 2);
    Serial.print(",");
    Serial.println(gz, 2);

    // Raspberry Pi'ye UART2 uzerinden veri gonder
    Serial2.print(millis());
    Serial2.print(",");
    Serial2.print(ax, 3);
    Serial2.print(",");
    Serial2.print(ay, 3);
    Serial2.print(",");
    Serial2.print(az, 3);
    Serial2.print(",");
    Serial2.print(gx, 2);
    Serial2.print(",");
    Serial2.print(gy, 2);
    Serial2.print(",");
    Serial2.println(gz, 2);

    // Yaklasik 50 Hz ornekleme
    delay(20);
}
