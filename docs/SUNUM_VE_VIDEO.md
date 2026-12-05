# Sunum ve 2 Dakikalık Video Planı

## Video (yalnızca ilk 2:00 izlenir)

| Süre | İçerik | Ekranda |
|---|---|---|
| 0:00–0:15 | Problem: "İşletme sahipleri SQL bilmeden verilerine Türkçe soru soramıyor." | Başlık slaytı (TurkishQL · SQLinguistics) |
| 0:15–0:30 | Literatür (Spider, BIRD, DIN-SQL, DAIL-SQL) ve alternatifler (zero-shot, few-shot, çeviri+few-shot) | Alternatifler tablosu |
| 0:30–0:50 | Mimari: linking → prompt → LLM → doğrulama → read-only çalıştırma → otomatik düzeltme → grafik | `docs/ARCHITECTURE.md` diyagramı |
| 0:50–1:40 | **Canlı demo, yeni soru yazarak:** (1) "Geçen ay şubelere göre ciro" → SQL + tablo + çubuk grafik; (2) zor durum: "nilufer subesinde gecen ay en cok satilan 3 urun" (Türkçe karakter yok) → Pipeline adımları panelinde değer eşleşmesi ve gerekirse düzeltme denemesi; (3) "Yöntem karşılaştırma" sekmesinde aynı soru: TurkishQL vs few-shot | Streamlit |
| 1:40–2:00 | Kazanç/değer: execution accuracy farkı, soru başına süre ve maliyet (ölçtüğünüz sayılar) | Değerlendirme sekmesi |

## Sunum slaytları (hepsi zorunlu)

Taslak hazır: `docs/slides/TurkishQL_Presentation.pdf` (kaynak `docs/slides/slides.html`). Sayılar değerlendirme
çıktısından okunur. Kendi değerlendirmenizi çalıştırdıktan sonra `docs/team.csv` dosyasını doldurun
(Excel'deki ile aynı) ve şunu çalıştırın:

    python scripts/export_docs.py --price-in <USD/1M> --price-out <USD/1M>

Grup No varsayılan olarak "Group 2"; değiştirmek için `GROUP_NO` ortam değişkenini kullanın.
Gerekiyorsa metni `scripts/export_docs.py` içinde düzenleyin; PDF'i her seferinde yeniden üretin.

1. Başlık, takım, roller özeti
2. Problem ve hedef kullanıcı
3. Literatür (≥5 kaynak, her biri 1 satır)
4. Alternatif yöntemler + ölçüm tablosu
5. Teknik mimari (diyagram + modeller: ad, sağlayıcı, precision, nerede çalışıyor)
6. Canlı demo (uygulamayı aç, yeni soru yaz)
7. Sonuçlar: zorluk ve kategoriye göre doğruluk, ablation, başarısız örnek
8. Kazanç ve değer (hesaplamalarıyla)
9. Takım ve roller
10. **AI Usage slaytı** (raporun 9. bölümündeki tablonun özeti)

## Demo öncesi kontrol listesi

- [ ] `.env` ayarlı, `ollama list` modelde `qwen2.5-coder:7b` var (veya API key geçerli)
- [ ] `python -m pytest -q` geçiyor
- [ ] `streamlit run app.py` açılıyor; ilk soruyu demo öncesi bir kez çalıştırın (model belleğe yüklensin)
- [ ] Değerlendirme en az bir kez tam çalıştırıldı ve "Değerlendirme" sekmesinde görünüyor
- [ ] İnternet kesilirse: yerel Ollama modeli internetsiz çalışır

## Sessiz video: görüntü zamanlaması

Dosya: `TurkishQL_video_silent.mp4` (repoda değil; `scripts/video/` ile üretilir) · 1920×1080 · 30 fps · tam 120 sn · sessiz (boş ses kanalı var, kayıtlar üstüne konur).
Slaytlardaki sayılar final çalıştırmadan: `results/20261205-154140-final`.

| Süre | Konuşan | Ekranda |
|---|---|---|
| 0:00–0:05 | Ata | Slayt 1 – başlık, takım, grup |
| 0:05–0:15 | Ata | Slayt 2 – problem ve hedef kullanıcı |
| 0:15–0:22 | Aleyna | Slayt 3 – literatür |
| 0:22–0:30 | Aleyna | Slayt 4 – alternatif yöntemler (TurkishQL 68.3 vs few-shot 43.3) |
| 0:30–0:50 | Berke | Slayt 5 – mimari akış ve güvenlik katmanları |
| 0:50–1:40 | Büşra | Canlı demo (gerçek uygulama kaydı) |
| 1:40–2:00 | Mert Can | Slayt 8 – kazanç ve değer |

### Demo içi (0:50–1:40)

Modelin cevap beklediği kısımlar 8× hızlandırıldı; o sırada sağ üstte "waiting for the model (8x)" yazıyor.

| Süre (yaklaşık) | Ekranda |
|---|---|
| 0:50–0:56 | Yeni soru 1 yazılıyor: "Geçen ay şubelere göre ciro" → bekleme (8×) |
| 0:56–1:05 | Türkçe özet, üretilen SQL, sonuç tablosu ve çubuk grafik |
| 1:05–1:11 | Zor soru (Türkçe karakter yok) yazılıyor: "kadikoy subesinde gecen ay en cok satilan 3 urun" → bekleme (8×) |
| 1:11–1:23 | Doğru cevap (Hindi Füme Sandviç, Türk Kahvesi, Sıcak Çikolata) + "Pipeline adımları": "kadikoy" → `Kadıköy Şubesi` değer eşleşmesi |
| 1:23–1:30 | "Yöntem karşılaştırma" sekmesinde aynı zor soru → bekleme (8×) |
| 1:30–1:40 | Yan yana sonuç: TurkishQL doğru; few-shot "'Kadıköy' değeri name kolonunda yok" hatası verir; zero-shot yanlış ayı (Kasım) alır |

Anlatım ipucu (Büşra): ödev "en az iki yeni girdi, biri zor durum" istiyor; ikisi de test setinde ve örnek sorularda olmayan yeni sorular, zor durum Türkçe karaktersiz yazım.

## Anlatım metinleri (İngilizce)

### 0:30–0:50 · Architecture — Berke

Ekranda: mimari diyagram (`docs/assets/architecture.png`), anlatılan adım vurgulanır. ~50 kelime; 20 sn'ye sığması için bir kez sesli prova yap.

> "Schema linking first finds the right tables and the exact database values, even with typos or without Turkish
> characters. The local Qwen model then writes the SQL. Before it runs, a validator and a read-only sandbox block
> every write. If the query fails or returns nothing, the error goes back to the model to fix it."
