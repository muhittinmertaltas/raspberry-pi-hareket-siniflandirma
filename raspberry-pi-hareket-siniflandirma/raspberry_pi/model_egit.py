
import pandas as pd
import numpy as np
from sklearn.model_selection import GroupKFold, cross_val_score
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# Eğitim ve test verilerini yükle
egitim = pd.read_csv("hazir_veri/egitim_verisi.csv")
test = pd.read_csv("hazir_veri/test_verisi.csv")

# Hedef değişken
y_train = egitim["label"]
y_test = test["label"]

# Modelde kullanılacak sayısal özellikler
X_train = egitim.drop(columns=["label", "dosya"], errors="ignore")
X_test = test.drop(columns=["label", "dosya"], errors="ignore")

# Yalnızca sayısal sütunları kullan
X_train = X_train.select_dtypes(include=[np.number])
X_test = X_test[X_train.columns]

# Eksik ve sonsuz değer kontrolü
X_train = X_train.replace([np.inf, -np.inf], np.nan)
X_test = X_test.replace([np.inf, -np.inf], np.nan)

if X_train.isnull().any().any() or X_test.isnull().any().any():
    raise ValueError("Veri setinde eksik veya sonsuz değer var!")

print("Egitim kayit sayisi:", len(X_train))
print("Test kayit sayisi:", len(X_test))
print("Ozellik sayisi:", X_train.shape[1])

# Random Forest modeli
model = RandomForestClassifier(
    n_estimators=200,
    random_state=42,
    class_weight="balanced"
)
# Dosya bazli 5 katli capraz dogrulama
gruplar = egitim["dosya"]

group_kfold = GroupKFold(n_splits=5)

cv_sonuclari = cross_val_score(
    model,
    X_train,
    y_train,
    groups=gruplar,
    cv=group_kfold,
    scoring="accuracy"
)

print("\nGROUP K-FOLD CAPRAZ DOGRULAMA")
print("Kat dogruluklari:", cv_sonuclari)
print("Ortalama dogruluk:", round(cv_sonuclari.mean(), 4))
print("Standart sapma:", round(cv_sonuclari.std(), 4))

# Model eğitimi
print("\nModel egitimi basliyor...")
model.fit(X_train, y_train)

# Test tahminleri
tahmin = model.predict(X_test)

# Performans değerlendirmesi
print("\nMODEL DEGERLENDIRME SONUCLARI")
print("--------------------------------")

accuracy = accuracy_score(y_test, tahmin)
print("Accuracy:", round(accuracy, 4))

print("\nSiniflandirma Raporu:")
print(classification_report(y_test, tahmin, zero_division=0))

siniflar = sorted(y_train.unique())

print("Confusion Matrix:")
print(confusion_matrix(y_test, tahmin, labels=siniflar))
print("Sinif sirasi:", siniflar)

# Modeli ve özellik isimlerini kaydet
joblib.dump(
    {
        "model": model,
        "features": list(X_train.columns),
        "classes": siniflar
    },
    "hareket_modeli.pkl"
)

print("\nModel hareket_modeli.pkl olarak kaydedildi.")


