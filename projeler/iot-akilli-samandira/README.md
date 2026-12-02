# IoT Tabanlı Akıllı Şamandıra

**Salih Balta · Büyük Karadeniz Forumu**

Balık çiftliklerinde ve kıyı sularında sıcaklık, pH ve bulanıklık değişimlerini izlemek için tasarlanan şamandıra projesini 10–12 Aralık 2025’te Büyük Karadeniz Forumu’nda Gümüşhane Üniversitesini temsilen üç gün boyunca sundum. Sunum görselleri, sensörlerin gövdedeki yerleşimini ve ölçümlerin izleme ekranına nasıl ulaştığını gösteriyor.

![Sıcaklık, pH ve bulanıklık problarını, yüzer gövdeyi ve örnek izleme ekranını gösteren proje posteri](docs/gorseller/proje-posteri.jpg)

[Sunum görselleri (4 sayfa, PDF)](docs/sunum-gorselleri.pdf) · [Teknik rapor (PDF)](docs/teknik-rapor.pdf) · [Donanım ve kalibrasyon](docs/kurulum.md)

## Projeden yazılıma

Sunumdan kalan çizimler ve malzeme listesi fiziksel tasarımı anlatıyor. Bu depodaki MicroPython yazılımı, bu malzemeler ve teknik rapor esas alınarak portföy için sonradan yazıldı. Posterdeki değerler tasvir amaçlıdır. Aşağıdaki ekran görüntüsü ise çalıştırılabilir simülasyondan alınmıştır.

| Ölçüm | Donanım | Panelde ne görürüm? |
|---|---|---|
| Su sıcaklığı | Su geçirmez kılıflı DS18B20 prob | °C cinsinden sıcaklık veya prob okuma hatası |
| pH | BNC elektrot ve sinyal koşullandırma modülü | Ham mV, tampon çözeltilerle kalibrasyondan sonra pH |
| Bulanıklık | Optik bulanıklık modülü | Ham mV, referans standartlarıyla kalibrasyondan sonra NTU |

Bulanıklık, sudaki asılı parçacıkların ışığı nasıl etkilediğine ilişkin bir göstergedir. Yağmurdan sonra taşınan tortu da bu değeri yükseltebilir. Suyun kütle yoğunluğunu veya belirli bir kirleticinin miktarını belirlemek ayrı ölçümler gerektirir.

## Bilgisayarda çalıştırma

Python 3.9 veya üzeriyle proje klasöründe çalıştırın. Demo yalnızca Python standart kütüphanesini kullanır.

```bash
python demo.py
```

Tarayıcıda [yerel paneli açın](http://127.0.0.1:8080). İlk açılışta örnek geçmiş görünür. Ardından her beş saniyede bir yeni ölçüm eklenir. **Simülasyon · örnek veri** etiketi ve CSV’deki `source` alanı verinin kaynağını gösterir.

![Çalışan simülasyondan sıcaklık, pH, bulanıklık eğrileri ve eşik aşımı geçmişi](docs/gorseller/panel-demo.png)

| Denemek istediğiniz durum | Komut |
|---|---|
| Bulanıklık yükselip tekrar düştüğünde grafiği ve uyarı geçmişini izlemek | `python demo.py` |
| Kalibrasyon girilmeden görülen ham değerleri incelemek | `python demo.py --scenario uncalibrated` |
| Sıcaklık probu okunamazken diğer kanalları izlemek | `python demo.py --scenario probe-offline` |

### Telefonda açık ve koyu görünüm

Panel ilk açılışta telefonun sistem temasını izler. **Açık** veya **Koyu** seçerseniz tercihiniz aynı tarayıcıda ve panel adresinde hatırlanır. **Sistem** seçeneği otomatik geçişi yeniden etkinleştirir. Küçük ekranlarda pH, sıcaklık ve bulanıklık alt alta görünür. Her kart kendi eğrisini ve sensör durumunu gösterir.

![Aynı simülasyon panelinin 390 piksel genişlikte açık ve koyu görünümleri](docs/gorseller/panel-mobil-temalar.png)

## Kartta ve sahada

Referans uygulama, orijinal Deneyap Kart üzerinde üç sensörü okur ve aynı paneli yerel Wi-Fi ağında sunar. Her iki analog kanalda beş örneğin medyanını alır. Kalibrasyon aralığının dışına çıkan ölçümlerde ham sinyali ve hata durumunu saklar. Kullanıcı, sahaya özgü eşikleri ayarlardan tanımlayabilir.

- **Kart kurulumu ve pinler** — [MicroPython yükleme, kablolama, kalibrasyon ve tezgâh kontrolü](docs/kurulum.md)
- **Kayıt** — Kart son 60 ölçümü RAM’de tutar. Panelden CSV indirilebilir. Bilgisayardaki kayıt aracı aynı ağ üzerinden ölçümleri SQLite’a aktarır.
- **Tasarım kapsamı** — Posterlerdeki GPS, güneş enerjisi, MQTT, 4G ve LoRa ile yerleşim çizimindeki su motoru tasarım belgelerinde yer alır. Bu yazılım sürümü sensör okuma ve yerel Wi-Fi ile izlemeyi uygular.

Demo açıkken ikinci bir terminalde arşivlemeyi başlatın. Kartı kullanırken komutta panelin seri ekranda yazan IP adresini kullanın.

```bash
python tools/record.py http://127.0.0.1:8080
```

Bu komut güncel ve eksik kalan kayıtları `samandira.sqlite3` dosyasına yazar. Cihaz ve oturum kimliği ile sıra numarası tekrarları önler. Kartın varsayılan 10 saniyelik periyodunda RAM yaklaşık 10 dakikalık geçmiş tutar. Daha uzun bağlantı kesintilerinde eski kayıtlar üzerine yazılır. Yeniden başlatmada RAM boşalır. UTC kaydı, bilgisayar saati ve örnek yaşıyla hesaplanan bir tahmindir.

## Belgeler ve doğrulama

| Belge | İçerik |
|---|---|
| [Sunum görselleri](docs/sunum-gorselleri.pdf) | İki proje posteri, patlatılmış gövde çizimi, bileşen ve maliyet slaydı. Fiyatlar sunum dönemine aittir. |
| [Gövde ve sensör çizimi](docs/gorseller/govde-ve-sensorler.jpg) | Pilin ve kontrol kartının üst bölümde, probların ve su motorunun alt bölümde yerleşimi |
| [Teknik raporun Word dosyası](docs/teknik-rapor.docx) · [PDF baskısı](docs/teknik-rapor.pdf) | Tasarım hedefleri, kullanım alanları, riskler, önerilen testler ve geliştirme yol haritası |
| [KTÜ etkinlik duyurusu](https://www.ktu.edu.tr/tto/duyuru/buyuk-karadeniz-forumu-10-12-aralik-2025) | Büyük Karadeniz Forumu’nun programı ve proje sergisi hakkında organizatör bilgisi |

```bash
python -m unittest discover -s tests -v
```

Testler kalibrasyonu, sınır dışı okumaları, prob hatalarını, ölçüm geçmişini, HTTP yanıtlarını ve arşive tekrar yazmayı kapsar. Gerçek şamandıradan alınmış bir veri seti ve referans cihazla karşılaştırılmış kalibrasyon sonuçları henüz bu arşivde yer almıyor.
