# Deneyap Kart kurulumu ve ölçüm doğrulaması

Bu sürüm için malzeme listesindeki Deneyap Kart ve DS18B20 temel alınmıştır. Tek bir DS18B20 probu beklenir. Hatta hiç prob yoksa veya birden fazla DS18B20 bulunursa sıcaklık kanalı okuma hatası bildirir. Aşağıdaki bağlantılar orijinal **Deneyap Kart / ESP32-WROVER-E (DYDK)** için seçilen örnek pinlerdir. Sunulan prototipin kesin pin bağlantıları belgelerde belirtilmiyor. Kartın modelini ve her modülün çıkış gerilimini bağlantıdan önce kontrol edin. [Deneyap Kart pin tablosu](https://cdn.deneyapkart.org/media/upload/userFormUpload/A2et38khYxQROA6CulWRdga8fpguCqCn.pdf)

| Bağlantı | Kart etiketi | GPIO | Açıklama |
|---|---|---:|---|
| DS18B20 veri hattı | D0 | 23 | Harici beslemeli üç telli prob. DQ ile 3V3 arasına 4,7 kΩ çekme direnci. VDD 3V3, GND ortak. |
| pH modülünün koşullandırılmış analog çıkışı | A0 | 36 | ADC1. Elektrot, BNC modülüne bağlanır. |
| Bulanıklık modülünün analog çıkışı | A1 | 39 | ADC1. Modülün AO ucunu ve maksimum çıkışını üretici şemasından kontrol edin. |

Özellikle 5 V ile beslenen modüllerde analog çıkış, kart girişinin desteklediği gerilimi aşabilir. Üreticinin çıkış aralığına uygun gerilim bölücü veya sinyal koşullandırma kullanın. Bu yazılım, 11 dB zayıflatmada yaklaşık **150–2450 mV** doğrusal ölçüm aralığını kullanır. Aralık dışındaki sinyal için durum kodu üretir. Kalibrasyon noktalarını, kullanılacak kablo ve gerilim bölücü takılıyken kart pininde ölçün. [ESP32 ADC ve Wi-Fi kullanım notları](https://docs.micropython.org/en/v1.25.0/esp32/quickref.html#adc-analog-to-digital-conversion) · [DS18B20 veri sayfası](https://www.analog.com/en/products/ds18b20.html)

## Yazılımı yükleme

1. Orijinal ESP32-WROVER-E kartında MicroPython 1.25 hedeflenmiştir. Kartta farklı bir yazılım varsa mevcut programı ve dosyaları yedekleyin. WROVER için SPIRAM seçeneği ile seri bağlantı ve ilk yükleme adımları üreticinin indirme sayfasındadır. [ESP32_GENERIC indirmeleri ve yükleme yönergesi](https://micropython.org/download/ESP32_GENERIC/)
2. Bilgisayarda `python -m pip install mpremote` ile seri aktarım aracını kurun. Yalnızca demoyu çalıştırmak için bu araç gerekmez. [mpremote kullanım kılavuzu](https://docs.micropython.org/en/v1.25.0/reference/mpremote.html)
3. `firmware/wifi.example.py` dosyasını `firmware/wifi.py` adıyla kopyalayın. Bu yerel kopyaya ağ adınızı ve parolanızı girin. `firmware/settings.py` içinde isteğe göre cihaz kimliğini, örnekleme aralığını ve kalibrasyon noktalarını düzenleyin.
4. Aşağıdaki komutları **projenin kök klasöründe** çalıştırın. `COM5` yerine kartın seri bağlantı noktasını kullanın. Linux ve macOS’ta bağlantı noktası genellikle `/dev/` ile başlar.

```bash
mpremote connect list
mpremote connect COM5 fs cp firmware/settings.py firmware/sensors.py firmware/measurements.py firmware/service.py firmware/panel.html firmware/wifi.py firmware/main.py :/.
mpremote connect COM5 reset
mpremote connect COM5 repl
```

5. Önce kartın USB seri çıktısını izleyin. Ağ erişimi beklenirken kart RAM’e örnek toplar. Kart ve telefon/bilgisayar aynı yerel ağdayken seri ekrandaki panel adresini tarayıcıda açın. Ağ bağlandığında IP yazdırılır. Satırı kaçırırsanız seri ekran açıkken kartın reset düğmesine basın. Kart sıcaklığı ve analog kanalları varsayılan olarak 10 saniyede bir okur. Erişim noktası istemcileri birbirinden yalıtıyorsa cihazlar birbirine ulaşamaz.

Panel yerel ağ için salt okunur HTTP sunar. Kartta oturum açma, TLS veya bulut hizmeti bulunmaz. Wi-Fi kesildiğinde ölçüm döngüsü RAM’e yazmayı sürdürür. Kartın gücü açık kaldığı ve kayıtlar bellekte durduğu sürece bilgisayardaki arşivleyici bağlantı döndüğünde bu kayıtları alabilir.

Varsayılan ayarlar `PERIOD_S = 10` ve `CAPACITY = 60` değerleridir. Örnekleme aralığı en az bir saniyelik sonlu bir sayı, kapasite pozitif bir tam sayı olmalıdır. Kapasiteyi artırmak kartın RAM tüketimini de artırır. Wi-Fi tekrar bağlanıp kart farklı IP alırsa yeni panel adresi seri ekrana yazılır. Tarayıcıyı ve gerekiyorsa arşivleyiciyi yeni adrese yönlendirin.

## Kalibrasyon

1. Probu sabitleyin. pH için sertifikalı tamponlar, bulanıklık için bilinen referans standartları kullanın. Referansın birimini, sıcaklığı, tarihi ve kullanılan modülü kaydedin.
2. Her referansta sinyal kararlı hâle gelince panelde gösterilen ADC değerini mV olarak kaydedin. pH ve bulanıklık için ayrı listeler oluşturun. Her listede en az iki ayrı mV ve referans değeri bulunmalıdır.
3. `PH_CURVE` ve `TURBIDITY_CURVE` alanlarına `((mV_1, referans_1), (mV_2, referans_2), ...)` biçiminde kendi sayı çiftlerinizi girin. Sıralama mV’ye göre artan olmalıdır. Referans değerleri sensör tepkisine göre düzenli biçimde artabilir veya azalabilir.
4. Ayarları karta tekrar gönderip cihazı yeniden başlatın. Yazılım komşu iki nokta arasında doğrusal ara değer hesaplar. Kalibrasyona dahil edilmemiş ayrı bir referansta cihaz ve referans değerini karşılaştırarak sapmayı kaydedin. Gerekirse ek ara noktalar ölçün.

Eğriler boşken panel mV gösterir. Ölçülen sinyal kalibrasyon aralığının dışındaysa dönüştürülmüş pH/NTU alanı boş kalır. Sıcaklık kanalı ayrıca kaydedilir. Bu sürümde pH için otomatik sıcaklık telafisi uygulanmıyor. Analog girişi boşta bırakmak değişken bir sinyal üretebilir, bu nedenle kopuk analog probu yalnızca mV’den güvenilir biçimde tanımak mümkün değildir.

## Tezgâh kontrolü

| Deneme | İzlenecek sonuç |
|---|---|
| DS18B20’yi bilinen sıcaklıkta bir referansla karşılaştırın | °C değerini ve referansa göre farkı kaydedin. Probu çıkarınca panel sıcaklık okuma hatası göstermeli, analog kanallar sürmeli. |
| Kalibrasyon öncesi ve sonrasında aynı standardı okutun | Ham mV korunmalı. Dönüştürülmüş değer yalnızca geçerli aralıkta görünmeli. |
| Örneğe uygun bir alt veya üst izleme eşiği tanımlayın | `LIMITS` içinde `temp_c`, `ph` veya `turbidity_ntu` alanına `(alt, üst)` çifti verin. Tek taraf için diğer sınırı `None` bırakın. Aşım ilgili ölçüm satırında işaretlenmeli. |
| Arşivleyici çalışırken kısa süreli Wi-Fi kesintisi oluşturun | Bellekte kalan sıra numaraları yeniden bağlanınca SQLite’a birer kez yazılmalı. |
| Kartı yeniden başlatın | Yeni oturum kimliğiyle sıra 1’den başlamalı. Daha önce bilgisayara kaydedilen satırlar korunmalı. |

Pompa, GPS, güneş şarjı ve açık denizde haberleşme için ayrı donanım doğrulaması gerekir. Bu sürümde ilgili çıkışlar sürülmez.
