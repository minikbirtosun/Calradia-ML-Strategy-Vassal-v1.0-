# Warband ML Derebeyi Modu – Yol Haritası (Roadmap)

Bu proje, **Mount & Blade: Warband** için Makine Öğrenmesi (Reinforcement Learning) ile eğitilmiş, oyuncuya bağlı çalışan akıllı bir strateji derebeyi (vassal) modu geliştirmeyi ve **ModDB** üzerinde sıfır ek kurulum gerektiren (Seçenek A: gömülü sabit noktalı ağırlıklar) bir mod olarak yayınlamayı hedefler.

---

## Faz 1: Çekirdek Strateji Yapay Zekası (Aktif)
- [ ] **Strateji Haritası Simülasyonu:** Warband kampanya haritasının hafif ve hızlı Python simülasyonu (kaleler, köyler, şehirler, düşman orduları, oyuncunun ordusu, derebeyinin ordu gücü, yaralı oranı, yiyecek, altın, moral).
- [ ] **RL Ajanı ve Eğitim:** Küçük bir sinir ağı (MLP) ile derebeyinin stratejik kararlar (oyuncuyu takip, kale kuşatma, kale/köy savunma, düşman kovalama, asker toplama, şehirde dinlenme/ikmal) öğrenmesi.
- [ ] **Değerlendirme ve Görselleştirme:** Eğitim ödül grafikleri ve kural tabanlı/rastgele ajanla karşılaştırma.
- [ ] **Warband Module System Exporter:** Eğitilmiş ağırlıkları sabit noktalı (`fixed-point`, ölçek `1000`) tamsayı matris çarpımına çevirip doğrudan Warband `module_scripts.py` kodunu üretme ve birebir doğruluk testi.

---

## Faz 2: Özel Derebeyi Mekaniği ve Kişiselleştirme (Tamamlandı)
- [x] **Oyuncu Gibi Envanter ve Eşya Sistemi:** Derebeylerinin `change_screen_equip_other` ile doğrudan oyuncu gibi ekipman/envanter yönetimi.
- [x] **Kişisel Ekonomi ve Ticaret Yapay Zekası:** Derebeylerinin kendi parasıyla şehirler arası ticaret yapması (`ml_vassal_run_trade_ai`), Trade becerisine göre kâr etmesi ve parasıyla asker alması (`ml_vassal_perform_recruitment`).
- [x] **Uzmanlaşma Alanları ve Özerk Gelişim:**
  - 4 ana uzmanlaşma dalı: **Savaş**, **Strateji**, **Ticaret**, **Savunma**.
  - Oyuncu derebeyine sadece **öneri (tavsiye)** sunar; derebeyi her 24 saatte mevcut Warband skill puanları + öneri ağırlığıyla hangi alanda uzmanlaşacağına **kendi karar verir** ve o daldaki yeteneğini geliştirir.
  - Test için Praven çevresinde 3 farklı kişilikte AI derebeyi: **Lord Kaelen**, **Lord Varek**, **Lord Orin**.

---

## Faz 3: Warband Mod Entegrasyonu ve ModDB Yayını
- [x] Native tabanlı Module System kurulumu ve özel derebeyleri + diyalog eklenmesi.
- [x] **İnteraktif Öneri İsteme Sistemi:** Oyuncunun krallığındaki derebeyleri uzmanlaşma kararı vermeden önce oyuncudan tavsiye istiyor ve öneri gelince kendi puanlarıyla kararını veriyor; diğer ~115 Calradia lordu özerk devam ediyor.
- [x] **Resmi Çift Dil (EN + TR) ve İki Seçenekli Başlangıç:** İngilizce varsayılan + `languages/tr/*.csv` Türkçe çeviriler; Hızlı Praven Başlangıcı veya Normal Native + Tüm Calradia ML Başlangıcı.
- [ ] Oyun içi canlı test ve dengeleme.
- [ ] ModDB paketi, kurulum kılavuzu, ekran görüntüleri ve yayın.
