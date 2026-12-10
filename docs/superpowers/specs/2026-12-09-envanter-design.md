# Kartta WoW envanteri (Envanter sayfası)

## Amaç

Kullanıcı World of Warcraft (WoW Forever sunucusu) oynarken çantasındaki eşyaları ve boş yerleri
oyun ekranında yer kaplamadan görmek istiyor. Çanta oyunda küçük, yatay bir şerit olarak hep açık
durur. Plane Radar Deck bu şeridin eşya ızgarasını ekrandan yakalar ve kartta yeni bir "Envanter"
sayfasında büyük gösterir. Bir eşyayı kullanmak gerekince çanta bir tuşla oyunda normal boyuta gelir,
iş bitince şeride döner.

Kartta bakılan şeyler (kullanıcının sözü): **eşyalar ve boş yerin ne kadar olduğu**.

## Kapsam

- Üç parça: WoW eklentisi (yeni, `WoW_Forever_Addonlarim` deposunda), Deck programı (yakalama ve
  ayar sayfası), kart yazılımı (Envanter sayfası ve aktarım).
- Yalnız Windows. Mac'te Deck'in Envanter ayar sayfası görünmez, program envanter göndermez.
- Yalnız 2. sistem (PC destekli radar + deck).
- Çanta eklentisi: Baganator (kullanıcının bütün karakterlerinde açık, sürüm 872). Başka çanta
  eklentileri kapsam dışı.

## Hedefler, hedef olmayanlar

- Hedef: kartta eşya ikonları ve adetleri okunur olsun; boş kutular görünsün.
- Hedef: oyunda çanta küçük kalsın (deneme: ikon 20 px, 15 sütunla pencere ~470×400 px,
  3440×1440 ekranda).
- Hedef olmayan: kartta eşyaya dokunarak kullanmak. Eşya kullanmak için çanta oyunda büyütülür.
- Hedef olmayan (ilk sürüm): "Boş: 15" gibi sayı. Boş yer ızgarada boş kutu olarak görünür.
  Deck'in boş kutu sayması sonraki bir iyileştirme olabilir.
- Hedef olmayan: Baganator'ün görünüm türünü (Single bag / Category groups) değiştirmek. Baganator
  bu ayarları dışarı açmıyor; iç yapısına girmek güncellemelerde bozulur.
- Başarısızlık sayılır: kart anlamsız görüntü gösterirse (oyun dünyası, başka pencere), envanter
  aktarımı müzik, ses ya da tuş trafiğini yavaşlatırsa, eklenti savaşta Lua hatası (blocked action)
  verirse.

## Deneme sonuçları (09.12)

Kullanıcının ekranından (3440×1440) alınan görüntülerle ölçüldü:

- Baganator'ün varsayılan dikey, kategorili penceresi kartın yatay ekranına sığmıyor; kart her ikon
  boyutunda küçültüyor (ikon 37'de kartta ~23 px, 12'de ~10 px). Başlıklar ikonla küçülmüyor.
- **Single bag + 15 sütun + ikon 20** ve **yalnız eşya ızgarası kesilince** kartta ikon ~43 px
  (×1,8 büyütme), adetler okunuyor. Seçilen yol bu.
- Baganator'de bir ikon boyutu birimi ekranda ~1,2 px (bu ekran ve arayüz ölçeğinde).

## Yaklaşımlar

Yakalanacak bölgenin bulunması:

- **A. Bölgeyi kullanıcı bir kez seçer (seçilen).** Deck ayar sayfasında ekran görüntüsü üstüne
  dikdörtgen çizilir. Basit, yeni kütüphane yok (Pillow `ImageGrab`), yük az. Eksisi: mini çantanın
  yeri ya da sütun sayısı değişirse bölge yeniden seçilir. Mini çantanın yeri eklentiyle sabit olduğu
  için kabul edildi.
- **B. Deck bölgeyi işaretlerden kendisi bulur.** Ayar yok, ama işaret rengi ekranda bire bir
  çıkmayabilir ve 3440×1440 ekranı her saniye taramak gerekir. Sonraki iyileştirme olarak kalabilir.
- Elenen: yalnız WoW penceresini yakalamak (Windows Graphics Capture). Önüne pencere gelse de
  çalışırdı ama Python'da karmaşık; "son görüntü kalsın" kararıyla gereği yok.

Çantanın büyütülmesi:

- **Kolay yol (seçilen):** eklenti Baganator penceresinin ölçeğini ve yerini değiştirir, Baganator
  ayarlarına dokunmaz. Büyük hal de aynı yatay ızgaradır (kullanıcı: "yeter").
- Elenen: büyükken kategorili görünüme dönmek (Baganator iç ayarı gerekir).

## 1. WoW eklentisi

Yeni eklenti, `WoW_Forever_Addonlarim` deposunda Yolbul'un yanında. Adı benim önerim: **Heybe**.
`## Interface: 16001`, `## AllowLoadGameType: camelot` (Yolbul gibi), `## Dependencies: Baganator`.

### Durumlar

| Durum | Çanta | İşaret |
|---|---|---|
| Mini | Küçük ölçek, eklentinin kayıtlı yerinde, hep açık | Var |
| Büyük | Ölçek 1, Baganator'ün kendi kayıtlı yerinde (ya da eklentinin büyük yeri) | Yok |
| Kapalı | Gizli | Yok |
| Eklenti kapalı (ayar) | Baganator eskisi gibi, eklenti hiçbir şey yapmaz | Yok |

### Davranış (kullanıcı kararları)

- Mini halde çanta Esc ya da B ile kapanmaz; kapanırsa hemen mini olarak yeniden açılır.
- **Büyütme tuşu:** Mini → Büyük. Aynı tuşa tekrar basmak, ya da Büyük halde B / Esc, çantayı
  kapatmaz, Mini'ye döndürür.
- **Kapatma tuşu:** Mini ya da Büyük → Kapalı. Kapalıyken aynı tuş Mini olarak açar.
- İki tuş oyunun tuş atama ekranında (Bindings.xml) atanır. Kullanıcı bu tuşları Deck'teki bir tuşa
  "tuş kombinasyonu" olarak koyabilir (Deck'te zaten var, değişiklik gerekmez).
- Savaş: Baganator'ün eşya kutuları korumalı düğmeler olduğu için pencerenin ölçek / yer
  değişikliği ve gösterilmesi savaşta engellenebilir. Savaşta gelen istek saklanır,
  `PLAYER_REGEN_ENABLED` ile uygulanır; savaşta hiç korumalı çağrı yapılmaz (Lua hatası olmaz).
  Savaşta Esc mini çantayı kapatırsa savaş bitince yeniden açılır. Oyunda denenecek.
- Giriş / `/reload` sonrası eklenti son durumu (Mini / Kapalı) geri kurar. Büyük kaydedilmez, Mini
  olarak açılır.
- Kapalı haldeyken B çantayı Mini olarak açar (benim kararım: Kapalı, "kapatılmış mini"dir).
- **Satıcı, banka, posta, ticaret** (kullanıcı kararı): bu pencerelerden biri açılınca Mini çanta
  kendiliğinden Büyük olur, pencere kapanınca Mini'ye döner. Pencere açılmadan önce çanta Büyük ya da
  Kapalı idiyse kapanınca o duruma döner. Olaylar (ör. `MERCHANT_SHOW/CLOSED`, `BANKFRAME_OPENED/CLOSED`,
  `MAIL_SHOW/CLOSED`, `TRADE_SHOW/CLOSED`) Forever istemcisinde doğrulanır. Savaş kuralı burada da
  geçerlidir.

### Ölçek (benim kararım, denemeye dayanarak)

- Okunurluk denemesi Baganator ikon 20, ölçek 1 ile yapıldı (ekranda ~24 px ikon). Mini bunu
  karşılamalı: Baganator'de ikon boyutu kullanıcının eski değeri **37** yapılır, **Mini ölçek
  varsayılanı 0,55** olur (37 × 0,55 ≈ 20). Büyük ölçek 1'dir, yani ikon 37 (yaklaşık iki kat).
- Mini ölçek kaydırıcısı 0,4–1,0. Ayarlar panelinde "kartta okunur kalması için ikon × ölçek ≈ 20
  ve üstü" notu olur.
- Kurulum notu: Baganator'de Single bag, 15–20 sütun, ikon 37.

### Baganator'e bağlanma

- Çanta penceresi: `Baganator_SingleViewBackpackViewFrame<grup>` ya da
  `Baganator_CategoryViewBackpackViewFrame<grup>` (`ViewManagement/Initialize.lua`). Hangisinin
  geçerli olduğu `Baganator.CallbackRegistry` üzerindeki `BackpackFrameChanged` olayıyla izlenir;
  ilk değer için global adlar taranabilir. Kategorili görünümde de çalışmalı ama Deck için önerilen
  ayar Single bag.
- Çantayı açmak: `Baganator.CallbackRegistry:TriggerEvent("BagShow")`. Pencere doğrudan
  `Show()` edilirse Baganator içeriği güncellemeyebilir.
- Esc: Baganator pencereleri `UISpecialFrames` listesinde. Mini halde Esc'nin kapatmaması için iki
  yol var: pencere adını mini haldeyken listeden çıkarmak ya da `OnHide` kancasında yeniden açmak.
  İlki `CloseSpecialWindows` üzerinde taint riski taşır, ikincisi savaşta yeniden açamayabilir.
  Uygulayıcı oyunda deneyip seçer.
- Eklenti Baganator'ün ayar tablosuna (`BAGANATOR_CONFIG`) yazmaz.

### İşaret (Deck için)

- Mini haldeyken pencerenin bir köşesinde (ızgaranın dışında, başlık çubuğu tarafında) iki yan yana
  düz renkli kare: örneğin 4×4 px saf macenta ve saf camgöbeği (oyunda nadir renkler). Ölçekten
  etkilenmemesi için kareler `UIParent`'a bağlı ayrı bir çerçevede, ekran pikseline göre boyutlanır.
- Büyük ya da Kapalı haldeyken işaret gizlenir.
- Renkler ve boyut eklenti ile Deck arasında sabit bir sözleşmedir; ikisinde aynı sabitler.
- **Değişim karesi (09.12 eki):** camgöbeğinin sağında üçüncü bir 4×4 kare. Çantada bir şey değişince
  (`BAG_UPDATE_DELAYED`, yoksa `BAG_UPDATE`; `ITEM_LOCK_CHANGED`; mini'ye dönüş) rengi sıradaki
  renge geçer (macenta ve camgöbeği dışında 8 renklik sabit liste). Deck rengi çözmez, yalnız
  değişip değişmediğine bakar. Amaç: Deck ızgarayı yalnız çanta değişince yakalar.

### Ayarlar paneli

- Aç / kapa.
- Mini ölçek (kaydırıcı, örn. 0,4–1,0) ve mini yer (kilit aç → fareyle sürükle → kilitle).
- Büyük yer: Baganator'ün kendi yeri (varsayılan) ya da eklentinin kayıtlı yeri. Benim önerim:
  ilk sürümde yalnız Baganator'ün kendi yeri.
- Türkçe metin (Yolbul'daki Locale yapısı).

## 2. Deck programı (Windows)

### Ayar sayfası "Envanter"

- Sol menüye yeni düğme (`index.html` `<nav>`), yeni `<section id="page-inv">`.
- "Envanteri karta gönder" onay kutusu (varsayılan kapalı).
- "Bölgeyi seç" düğmesi: Deck bütün ekranların görüntüsünü alır (`ImageGrab.grab(all_screens=True)`),
  sayfada küçültülmüş gösterir. Görüntüde işaret otomatik aranır ve yeri kaydedilir; bulunamazsa
  "Oyunda mini çantayı açın" uyarısı çıkar ve kaydetmeye izin verilmez. Kullanıcı eşya ızgarasının
  üstüne fareyle dikdörtgen çizer. Seçimden sonra kartta nasıl görüneceği 800×440 önizleme olarak
  gösterilir.
- Saklanan ayarlar (`config.py` `DEFAULT_SETTINGS`'e eklenir, tür denetimine uyar): `inv_on` (bool),
  `inv_rect` (liste: x, y, w, h, sanal ekran koordinatında), `inv_mark` (liste: x, y).

### Yakalama döngüsü

- `inv_on` açıkken, kart bağlıyken ve kart `invv` bildiriyorsa saniyede bir:
  1. Yalnız işaretin 12×4 pikseli yakalanır (pywin32 `BitBlt`, yalnız o kutu; Pillow `ImageGrab`
     küçük kutu için de bütün ekranı kopyalıyor). İki rengin toleransla eşleşip eşleşmediğine ve
     değişim karesinin rengine bakılır.
  2. İşaret yoksa (çanta büyük / kapalı, WoW ekranda değil, tam ekran yakalama siyah) hiçbir şey
     gönderilmez.
  3. İşaret varsa ve değişim karesinin rengi değiştiyse, işaret yeniden göründüyse ya da son
     yakalamadan bu yana 60 sn geçtiyse (güvenlik) `inv_rect` yakalanır, 800×440'a sığacak şekilde ölçeklenir (LANCZOS), önceki
     gönderilenle karşılaştırılır (küçültülmüş görüntü farkı). Değiştiyse JPEG (baseline, kapak
     ayarlarına benzer) yapılıp gönderilir.
- Değişiklik ölçütü küçük titreşimleri (Baganator'ün "yeni eşya parlaması", fare üstündeki vurgu)
  saniyede bir aktarıma çevirmemeli: uygulayıcı bir eşik ya da en az aralık koyar (örn. 2 sn).
- Aktarım `core.py` `_pump` sırasında kapaktan sonra gelir, kapak ve sıra küçük resimlerini
  geciktirmez; `busy` iken başlamaz, yarıda keser. VOL / NOW kalp atışı zaten ayrı çalışıyor.
- DPI: `ImageGrab` koordinatlarının ekran pikselleriyle örtüşmesi için Deck sürecinin DPI farkında
  olması gerekir. Uygulayıcı doğrular (ölçekli ekranlarda seçim kaymamalı).

### Canlılık

- Deck, işareti en son gördüğü zamanı karta bildirir (bkz. protokol). Kart buna göre "canlı" ya da
  "N dk önce" gösterir. Görüntü değişmese de işaret görüldükçe canlıdır.

## 3. Kart yazılımı

### Sayfa

- Deck'teki sayfalar bugün `Page { Music, Keys }` (`deck_screen.cpp`). Üçüncü sayfa `Inventory`
  eklenir.
- Üstteki "MÜZİK | TUŞLAR" seçicisi üç parçalı olur: **MÜZİK | TUŞLAR | ENVANTER**. Kaydırma komşu
  sayfaya geçer (sağa: sola doğru sayfa, sola: sağdaki sayfa). Envanter yalnız kart `invv`
  bildirdiğinde değil, her zaman seçicide görünür; görüntü yoksa "Bilgisayardaki programda Envanter
  sayfasından bölge seçin" yazar.
- Sayfayı kullanıcı kendisi açar. Kart WoW'u fark edip geçmez. Müzik başlayınca otomatik Müzik'e
  geçiş bugün yalnız Tuşlar'dan yapılıyor; Envanter açıkken geçiş olmaz (kullanıcı kararıyla uyumlu,
  kod buna dokunmamalı).
- Yerleşim (benim kararım): üst şerit diğer deck sayfalarıyla aynı kalır (y=15–49 seçici ve sağ üstte
  RADAR düğmesi; sayfadan radara dönüş bunu gerektirir). Görüntü alanı **y=56'dan itibaren 800×424**.
  Canlılık yazısı ("canlı" ya da "N dk önce", `Ui13`, soluk renk) seçicinin solunda, üst şeritte.
  Görüntü alanın içinde ortalanır. Deck ölçeklemesi ve önizlemesi de 800×424 kullanır.
- Envanter sayfasında ses düğmesi ve önceki / oynat / sonraki düğmeleri yoktur; onlar için Tuşlar'a
  kaydırılır (benim kararım; kullanıcıya soruldu, itiraz gelmedi).
- `pageName()` `"inv"` döndürür (perf `page` alanı; `docs/PROTOCOL.md` güncellenir).

### Bellek

- Bugün iki tam ekran 16 bit PSRAM tabanı var (`s_keys_base`, `s_music_base`, ~768 KB). Üçüncüsü
  sıra sayfasını PSRAM'sız bıraktı (10b-4). Envanter için üçüncü bir tam ekran taban eklenmemeli.
- Kapak yolu 24 bit geçici sprite kullanıyor (800×440 için ~1,06 MB, en büyük boş blok 1,34–1,41 MB):
  Envanter'de soldurma gerekmediği için JPEG doğrudan 16 bit çizilebilir. Hangi tabanın
  paylaşılacağına (ör. Envanter açıkken `s_music_base`, Müzik'e dönüşte yeniden kurulur) uygulayıcı
  ölçerek karar verir. Ölçüm `perf.log` ile.

### Aktarım ve protokol

- Yeni aktarım `INV`: `_transfer` ile aynı biçim (`PR:INVBEGIN {"len","crc","w","h"}`,
  `PR:INV <seq> <b64>`, `PR:INVEND`, `INVACK` / `INVNAK`). Kapaktan ayrı sahne tamponu; en çok
  ~120 KB. **Pencere 1, 180 B parça** (kapak gibi; `device.py:348`: TinyUSB klavye modunda art arda
  gönderimde takılıyor). 40 KB ≈ 1,5–3 sn. Bu yüzden en az gönderim aralığı **3 sn** (benim kararım).
- Canlılık: `PR:INVSTATE {"seen": <sn>}`. Deck işaret durumunu değişince ve en çok 30 sn'de bir
  gönderir; `seen` = işaretin en son görülmesinden bu yana geçen saniye (0 = şu an görünüyor).
  Kart bunu kendi saatiyle ilerletir.
- `PR:HELLO` cevabına `invv:1` eklenir. Deck, `invv` yoksa envanter göndermez ve ayar sayfasında
  "Kart yazılımını güncelleyin" der.
- Envanter aktarımları klavye modunda da kabul edilir (COVER gibi).

## Aşamalar

Her aşama ayrı denenir (radar projesi kuralları: küçük aşamalar, `ws5` dalı, "Birleştir" ile main).

1. **E1 – Eklenti:** Mini / Büyük / Kapalı, iki tuş, savaş bekletmesi, işaret, ayarlar. Yalnız oyunda
   denenir.
2. **E2 – Deck yakalama:** Envanter ayar sayfası, işaret bulma, bölge seçimi, kartta görünüm
   önizlemesi, yakalama döngüsü (henüz karta göndermeden; Deck sayfasında canlı önizleme). Deck 1.15.0.
3. **E3 – Kart sayfası ve aktarım:** `INV` / `INVSTATE` / `invv`, Envanter sayfası, Deck'in
   göndermesi. Kart 5in-0.53.0, Deck 1.15.x.

## Riskler

- WoW tam ekran (exclusive) çalışıyorsa yakalama siyah gelir; işaret bulunmaz, gönderim olmaz.
  Pencereli tam ekran gerekir. Deck ayar sayfası bunu söyler.
- Çantanın önüne pencere gelirse (harita, ayar penceresi) ve işaret hâlâ görünüyorsa kart onu da
  gösterir. Kabul edildi.
- Baganator güncellemesi pencere adlarını ya da olayları değiştirirse eklenti çalışmaz; eklenti bunu
  sessizce algılayıp kendini kapatmalı (Lua hatası yok).
- Oyunun renk ayarları (gama, renk körlüğü filtresi) işaret rengini kaydırabilir; tolerans gerekir.
  Ölçüldü (9 Aralık 2026, 3440×1440, oyunun varsayılan renk ayarları): iki karenin renk sapması 0.
  Deck yine de ±40 tolerans kullanır. İşaret TOOLTIP katmanında çizilir; çantanın altında kalmaz.
- PSRAM sınırı (bkz. Bellek).

## Uygulayıcıya kalanlar

- Esc davranışının yolu (UISpecialFrames'ten çıkarmak ya da OnHide'da yeniden açmak).
- İşaretin tam rengi, boyutu, toleransı.
- Değişiklik eşiği ve en az gönderim aralığı.
- Kartta hangi tabanın paylaşılacağı ve JPEG'in nasıl çizileceği.
- Eklentinin adı (öneri: Heybe) ve mini ölçek aralığı.

## Ek: çantanın yeri ve boyutu değişince (1.15.1)

- Heybe, çantanın sağ alt köşesine ikinci işareti çizer: 6×6 camgöbeği, sağında 6×6 macenta.
- Ayar `inv_end`: bu işaretin sol üstü. Eski Heybe ile seçilen bölgede `[]`; o zaman bölge yalnız taşınır, boyutu değişmez.
- `Watcher`: 12×4 okuma işareti bulamazsa ve oyun öndeyse 5 sn'de bir `locate()` ile bütün ekranı arar. Bölge, çantanın iki köşesine uzaklığını korur (`move_rect`). Alt köşe örtülüyse beklenir.
- Yeni yer ayara yazılmaz; Deck yeniden açılınca bir kez daha aranır.
