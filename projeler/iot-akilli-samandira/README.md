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

Demo, Python 3.9 veya üzeriyle çalışır ve ek paket gerektirmez. Proje, GitHub profil deposunun bir alt klasöründedir. İlk kurulumda terminalde şu komutları çalıştırın.

```bash
git clone https://github.com/Salih438/Salih438.git
cd Salih438/projeler/iot-akilli-samandira
python demo.py
```

Daha önce indirdiyseniz aynı klasörde yalnızca son komutu çalıştırmanız yeterlidir. Windows’ta Python başlatıcısını kullanıyorsanız `python` yerine `py` yazabilirsiniz.

Tarayıcıda [yerel paneli açın](http://127.0.0.1:8080). İlk açılışta örnek geçmiş görünür. Ardından her beş saniyede bir yeni ölçüm eklenir. **Simülasyon · örnek veri** etiketi ve CSV’deki `source` alanı verinin kaynağını gösterir.

![Çalışan simülasyondan sıcaklık, pH, bulanıklık eğrileri ve eşik aşımı geçmişi](docs/gorseller/panel-demo.png)

| Denemek istediğiniz durum | Komut |
|---|---|
| Bulanıklık yükselip tekrar düştüğünde grafiği ve uyarı geçmişini izlemek | `python demo.py` |
| Kalibrasyon girilmeden görülen ham değerleri incelemek | `python demo.py --scenario uncalibrated` |
| Sıcaklık probu okunamazken diğer kanalları izlemek | `python demo.py --scenario probe-offline` |

### Telefonda açık ve koyu görünüm

**Telefonla demoyu açma.** Önce bilgisayardaki demoyu `Ctrl+C` ile kapatın. Windows’ta `ipconfig` ile Wi-Fi bağdaştırıcısının IPv4 adresini bulun. Örneğin adres `192.168.1.25` ise bilgisayarda `python demo.py --host 192.168.1.25` çalıştırıp aynı Wi-Fi ağına bağlı telefonda `http://192.168.1.25:8080` adresini açın. Kendi bilgisayarınızın adresini kullanın. Varsayılan `127.0.0.1` yalnızca demoyu çalıştıran bilgisayarda açılır. Bu seçenek paneli yerel ağdaki diğer cihazlara da açar.

Panel ilk açılışta telefonun sistem temasını izler. **Açık** veya **Koyu** seçerseniz tercihiniz aynı tarayıcıda ve panel adresinde hatırlanır. **Sistem** seçeneği otomatik geçişi yeniden etkinleştirir. Küçük ekranlarda pH, sıcaklık ve bulanıklık alt alta görünür. Her kart kendi eğrisini ve sensör durumunu gösterir. Bağlantı kesildiğinde son alınan ölçümler ekranda kalır. Panel API’ye erişebildiği hâlde yeni ölçüm iki örnekleme aralığından uzun süre gecikirse başlıkta uyarı görünür.

![Aynı simülasyon panelinin 390 piksel genişlikte açık ve koyu görünümleri](docs/gorseller/panel-mobil-temalar.png)

## Kartta ve sahada

Cihaz yazılımının hedefi orijinal Deneyap Kart üzerinde üç sensörü okumak ve aynı paneli yerel Wi-Fi ağında sunmaktır. Sensör döngüsü ile Wi-Fi bağlantısı ayrı görevler olarak çalışır. Yazılım her analog kanalda beş örneğin medyanını alır. Kalibrasyon aralığının dışına çıkan ölçümlerde ham sinyali ve hata durumunu saklar. Kullanıcı, sahaya özgü eşikleri ayarlardan tanımlayabilir.

- **Kart kurulumu ve pinler** — [MicroPython yükleme, kablolama, kalibrasyon ve tezgâh kontrolü](docs/kurulum.md)
- **Kayıt** — Kart son 60 ölçümü RAM’de tutar. Panelden CSV indirilebilir. Bilgisayardaki kayıt aracı aynı ağ üzerinden ölçümleri SQLite’a aktarır.
- **Tasarım kapsamı** — Posterlerdeki GPS, güneş enerjisi, MQTT, 4G ve LoRa ile yerleşim çizimindeki su motoru tasarım belgelerinde yer alır. Bu yazılım sürümü sensör okuma ve yerel Wi-Fi ile izlemeyi uygular.

Demo açıkken ikinci bir terminalde arşivlemeyi başlatın. Kartı kullanırken komutta panelin seri ekranda yazan IP adresini kullanın.

```bash
python tools/record.py http://127.0.0.1:8080
```

Bu komut beş saniyede bir cihazın belleğinde bulunan kayıtları `samandira.sqlite3` dosyasına yazar. Cihaz ve oturum kimliği ile sıra numarası tekrarları önler. Kartın varsayılan 10 saniyelik periyodunda RAM yaklaşık 10 dakikalık geçmiş tutar. Daha uzun bağlantı kesintilerinde eski kayıtlar üzerine yazılır. Yeniden başlatmada RAM boşalır. Aynı cihaz oturumunda arşivleyici atlanan sıra numaralarını terminalde bildirir. Bir kesinti sırasında kart yeniden başladıysa önceki oturumun sonunda kaç örneğin kaybolduğu belirlenemez. UTC kaydı, bilgisayar saati ve örnek yaşıyla hesaplanan bir tahmindir.

Tek seferlik kayıt almak için ikinci terminalde `python tools/record.py http://127.0.0.1:8080 --once` çalıştırın. `--db` ile farklı bir SQLite dosyası seçebilirsiniz.

### Ölçüm verisine erişim

Panel ve arşivleyici aynı salt okunur uç noktayı kullanır. Demo çalışırken tarayıcınızda [örnek JSON yanıtını](http://127.0.0.1:8080/api/readings) açabilirsiniz.

| Alan | Anlamı |
|---|---|
| `source`, `device`, `session` | Veri kaynağı (`simulation` veya `device`), cihaz kimliği ve her açılışta değişen oturum kimliği |
| `sample_period_s`, `uptime_ms` | Ayarlanan örnekleme aralığı ve yanıt hazırlanırken cihaz oturumunda geçen süre |
| `readings[].seq`, `readings[].uptime_ms` | Oturum içindeki sıra numarası ve örneğin alındığı andaki süre |
| `temp_c`, `ph`, `turbidity_ntu` | Sıcaklık ve kalibre edilmiş değerler. Geçersiz veya eksik değer JSON’da `null` olur. |
| `ph_mv`, `turbidity_mv` | Kart girişindeki ham sinyal. Kalibrasyon beklerken panel ve geçmiş tablosu bu değerleri mV olarak gösterir. |
| `temp_state`, `ph_state`, `turbidity_state`, `alerts` | Kanalın okuma durumu ve varsa o örnekte saha eşiğini aşan kanallar |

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

Otomatik testler kalibrasyonu, sayısal ayarları, prob kopması ve CRC hatasını, HTTP yanıtlarını, arşivdeki boşlukları ve aynı örneğin yeniden gönderimini kapsar. Wi-Fi kesintisi ve IP değişimi yazılım testinde taklit edilir. Mobil panel ayrıca tarayıcıda denenmiştir.

**Saha doğrulaması** için yazılımın fiziksel karta yüklenmesi, her sensörün referans cihazla karşılaştırılması ve gerçek bir Wi-Fi kesintisinden sonra veri aktarımının ölçülmesi gerekiyor. Paylaşılan dosyalarda bu deneylere ait ölçüm serisi bulunmuyor. [Tezgâh kontrol tablosu](docs/kurulum.md#tezgâh-kontrolü)
