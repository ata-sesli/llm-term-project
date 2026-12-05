# TurkishQL evaluation - 20261205-195000-final-gemini-flash-lite

- Model: `gemini-flash-lite-latest` @ `https://generativelanguage.googleapis.com/v1beta/openai/`
- Test set: 60 questions, reference date 2026-11-30
- Note: turkishql/q18 hit the free tier's rate limit (HTTP 429) and was re-run once (`results/20261205-195744-retry-q18-gemini`); its record replaces the failed one.
- Price assumption: $0.0/1M input, $0.0/1M output tokens

## Overall

| Method | EX strict % | EX relaxed % | Executable % | Avg corrections | p50 latency (ms) | p95 latency (ms) | LLM calls/q | Tokens in/out per q | Cost/q (USD) |
|---|---|---|---|---|---|---|---|---|---|
| turkishql | 73.3 | 88.3 | 100.0 | 0.02 | 4039 | 6051 | 1.02 | 1349/96 | 0.000000 |
| few_shot | 63.3 | 75.0 | 98.3 | 0.0 | 1838 | 6247 | 1.0 | 815/88 | 0.000000 |

## Execution accuracy (strict) by difficulty

| Method | easy | medium | hard |
|---|---|---|---|
| turkishql | 86.7 (n=15) | 85.2 (n=27) | 44.4 (n=18) |
| few_shot | 80.0 (n=15) | 77.8 (n=27) | 27.8 (n=18) |

## Execution accuracy (strict) by category

| Category | turkishql | few_shot |
|---|---|---|
| aggregation | 71.4 | 71.4 |
| basit | 66.7 | 66.7 |
| değer bağlama | 83.3 | 50.0 |
| filtre | 77.8 | 88.9 |
| group by | 100.0 | 80.0 |
| göreli tarih | 75.0 | 50.0 |
| iç içe sorgu | 33.3 | 0.0 |
| join | 50.0 | 50.0 |
| karşılaştırma | 0.0 | 0.0 |
| superlative | 33.3 | 33.3 |
| sözlük | 83.3 | 66.7 |
| türkçe karakter yok | 100.0 | 75.0 |
| yazım hatası | 100.0 | 100.0 |
| zaman serisi | 75.0 | 75.0 |

## Failures of `turkishql` (16)

- **q05** (basit) En pahalı ürün hangisi?
  - predicted: `SELECT name AS urun, unit_price AS fiyat FROM products ORDER BY unit_price DESC LIMIT 1`
  - predicted rows: [['Termos Bardak', 450.0]] | gold rows: [['Termos Bardak']]
- **q10** (filtre) Stok adedi 300'ün üzerinde olan ürünler hangileri?
  - predicted: `SELECT name AS urun, stock_quantity AS stok FROM products WHERE stock_quantity > 300 ORDER BY stock_quantity DESC`
  - predicted rows: [['Latte', 379], ['Limonata', 379], ['Sıcak Çikolata', 377], ['Börek', 366], ['Karışık Tost', 359]] | gold rows: [['Türk Kahvesi'], ['Latte'], ['Sıcak Çikolata'], ['Cold Brew'], ['Limonata']]
- **q26** (göreli tarih) Bu ay en çok sipariş alan şube hangisi?
  - predicted: `SELECT      b.name AS sube_adi,      COUNT(o.order_id) AS siparis_sayisi  FROM orders o  JOIN branches b ON b.branch_id = o.branch_id  WHERE o.status = 'Tamamlandı'    AND o.order_date >= '2026-11-01'    AND o.order_date < '2026-12-01'  GROUP BY b.branch_id, b.name  ORDER BY siparis_sayisi DESC  LIMIT 1`
  - predicted rows: [['Kadıköy Şubesi', 168]] | gold rows: [['Kadıköy Şubesi']]
- **q27** (join) Çankaya şubesindeki çalışanların adları ve görevleri
  - predicted: `SELECT e.first_name || ' ' || e.last_name AS calisan, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`
  - predicted rows: [['Fatma Yıldız', 'Müdür'], ['Barış Şimşek', 'Barista'], ['Yusuf Yılmaz', 'Barista'], ['Ali Polat', 'Kasiyer'], ['İrem Aydın', 'Kasiyer']] | gold rows: [['Fatma', 'Yıldız', 'Müdür'], ['Barış', 'Şimşek', 'Barista'], ['Yusuf', 'Yılmaz', 'Barista'], ['Ali', 'Polat', 'Kasiyer'], ['İrem', 'Aydın', 'Kasiyer']]
- **q35** (filtre) 2024 yılı ve sonrasında açılan şubeler hangileri?
  - predicted: `SELECT name AS sube_adi, city AS il, district AS ilce, opened_date AS acilis_tarihi FROM branches WHERE opened_date >= '2024-01-01' ORDER BY opened_date ASC`
  - predicted rows: [['Muratpaşa Şubesi', 'Antalya', 'Muratpaşa', '2024-05-18'], ['Tepebaşı Şubesi', 'Eskişehir', 'Tepebaşı', '2025-09-01']] | gold rows: [['Muratpaşa Şubesi'], ['Tepebaşı Şubesi']]
- **q42** (aggregation) Paket serviste en çok kullanılan ödeme yöntemi
  - predicted: `SELECT payment_method AS odeme_yontemi, COUNT(*) AS siparis_sayisi FROM orders WHERE channel = 'Paket Servis' AND status = 'Tamamlandı' GROUP BY payment_method ORDER BY siparis_sayisi DESC LIMIT 1`
  - predicted rows: [['Kredi Kartı', 1338]] | gold rows: [['Kredi Kartı']]
- **q43** (sözlük) 2026'da en kârlı kategori hangisi?
  - predicted: `SELECT c.name AS kategori, ROUND(SUM(oi.quantity * (oi.unit_price * (1 - oi.discount_rate) - p.unit_cost)), 2) AS kar FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id JOIN categories c ON c.category_id = p.category_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY c.name ORDER BY kar DESC LIMIT 1`
  - predicted rows: [['Sıcak İçecekler', 571635.0]] | gold rows: [['Sıcak İçecekler']]
- **q45** (karşılaştırma) 2026 Ekim ile 2025 Ekim cirosunu karşılaştır
  - predicted: `SELECT    CASE      WHEN o.order_date >= '2026-10-01' AND o.order_date < '2026-11-01' THEN '2026 Ekim'     WHEN o.order_date >= '2025-10-01' AND o.order_date < '2025-11-01' THEN '2025 Ekim'   END AS donem,    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro  FROM orders o  JOIN order_items oi ON oi.order_id = o.order_id  WHERE o.status = 'Tamamlandı'    AND ((o.order_date >= '2026-10-01' AND o.order_date < '2026-11-01')         OR (o.order_date >= '2025-10-01' AND o.order_date < '2025-11-01')) GROUP BY donem ORDER BY o.order_date DESC`
  - predicted rows: [['2026 Ekim', 334839.5], ['2025 Ekim', 268148.4]] | gold rows: [['2025', 268148.4], ['2026', 334839.5]]
- **q46** (iç içe sorgu) Ortalama sepet tutarı genel ortalamanın üzerinde olan şubeler
  - predicted: `SELECT      b.name AS sube_adi,     ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) / COUNT(DISTINCT o.order_id), 2) AS ortalama_sepet_tutari FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' GROUP BY b.branch_id, b.name HAVING ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) / COUNT(DISTINCT o.order_id), 2) > (     SELECT ROUND(SUM(oi2.quantity * oi2.unit_price * (1 - oi2.discount_rate)) / COUNT(DISTINCT o2.order_id), 2)     FROM orders o2     JOIN order_items oi2 ON oi2.order_id = o2.order_id     WHERE o2.status = 'Tamamlandı' ) ORDER BY ortalama_sepet_tutari DESC`
  - predicted rows: [['Tepebaşı Şubesi', 327.52], ['Alsancak Şubesi', 304.04]] | gold rows: [['Alsancak Şubesi'], ['Tepebaşı Şubesi']]
- **q47** (superlative) En çok harcama yapan Altın üye kim ve ne kadar harcamış?
  - predicted: `SELECT      c.first_name || ' ' || c.last_name AS ad_soyad,      ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama  FROM customers c  JOIN orders o ON o.customer_id = c.customer_id  JOIN order_items oi ON oi.order_id = o.order_id  WHERE c.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı'  GROUP BY c.customer_id, c.first_name, c.last_name  ORDER BY toplam_harcama DESC  LIMIT 1`
  - predicted rows: [['Ayşe Özkan', 11591.44]] | gold rows: [['Ayşe', 'Özkan', 11591.44]]
- **q51** (zaman serisi) Kadıköy ve Beşiktaş şubelerinin 2026 aylık sipariş sayıları
  - predicted: `SELECT      b.name AS sube_adi,      strftime('%Y-%m', o.order_date) AS ay,      COUNT(DISTINCT o.order_id) AS siparis_sayisi  FROM orders o  JOIN branches b ON b.branch_id = o.branch_id  WHERE o.status = 'Tamamlandı'    AND b.district IN ('Kadıköy', 'Beşiktaş')    AND o.order_date >= '2026-01-01'    AND o.order_date < '2027-01-01'  GROUP BY b.name, ay  ORDER BY sube_adi, ay`
  - predicted rows: [['Beşiktaş Şubesi', '2026-01', 154], ['Beşiktaş Şubesi', '2026-02', 132], ['Beşiktaş Şubesi', '2026-03', 147], ['Beşiktaş Şubesi', '2026-04', 149], ['Beşiktaş Şubesi', '2026-05', 158]] | gold rows: [['2026-01', 'Beşiktaş Şubesi', 154], ['2026-01', 'Kadıköy Şubesi', 176], ['2026-02', 'Beşiktaş Şubesi', 132], ['2026-02', 'Kadıköy Şubesi', 165], ['2026-03', 'Beşiktaş Şubesi', 147]]
- **q52** (iç içe sorgu) Liste fiyatı kendi kategorisinin ortalamasından yüksek olan ürünler
  - predicted: `SELECT      p.name AS urun,      p.unit_price AS fiyat,      c.name AS kategori,     ROUND(cat_avg.ortalama_fiyat, 2) AS kategori_ortalama_fiyati FROM products p JOIN categories c ON c.category_id = p.category_id JOIN (     SELECT category_id, AVG(unit_price) AS ortalama_fiyat     FROM products     GROUP BY category_id ) cat_avg ON cat_avg.category_id = p.category_id WHERE p.unit_price > cat_avg.ortalama_fiyat ORDER BY p.unit_price DESC`
  - predicted rows: [['Termos Bardak', 450.0, 'Paketli Ürünler', 293.33], ['Filtre Kahve Çekirdeği 250g', 320.0, 'Paketli Ürünler', 293.33], ['Waffle', 170.0, 'Tatlılar', 140.0], ['Ton Balıklı Sandviç', 165.0, 'Sandviçler', 147.0], ['Baklava', 160.0, 'Tatlılar', 140.0]] | gold rows: [['Americano'], ['Latte'], ['Cappuccino'], ['Mocha'], ['Sahlep']]
- **q53** (superlative) Her şubede en çok satılan ürün hangisi?
  - predicted: `WITH sube_urun_satis AS (     SELECT          b.branch_id,         b.name AS sube_adi,         p.name AS urun_adi,         SUM(oi.quantity) AS toplam_satis_adedi,         ROW_NUMBER() OVER(PARTITION BY b.branch_id ORDER BY SUM(oi.quantity) DESC) AS rn     FROM orders o     JOIN order_items oi ON o.order_id = oi.order_id     JOIN branches b ON o.branch_id = b.branch_id     JOIN products p ON oi.product_id = p.product_id     WHERE o.status = 'Tamamlandı'     GROUP BY b.branch_id, b.name, p.product_id, p.name ) SELECT      sube_adi,     urun_adi,     toplam_satis_adedi AS satis_adedi FROM sube_urun_satis WHERE rn = 1 ORDER BY sube_adi`
  - predicted rows: [['Alsancak Şubesi', 'Ice Latte', 275], ['Beşiktaş Şubesi', 'Ice Latte', 344], ['Kadıköy Şubesi', 'Frappe', 406], ['Muratpaşa Şubesi', 'Meyveli Soda', 239], ['Nilüfer Şubesi', 'Americano', 200]] | gold rows: [['Kadıköy Şubesi', 'Frappe'], ['Beşiktaş Şubesi', 'Ice Latte'], ['Şişli Şubesi', 'Ice Latte'], ['Çankaya Şubesi', 'Americano'], ['Alsancak Şubesi', 'Ice Latte']]
- **q55** (join) En çok sipariş alan çalışan kim ve hangi şubede çalışıyor?
  - predicted: `SELECT    e.first_name || ' ' || e.last_name AS calisan,    b.name AS sube,    COUNT(o.order_id) AS siparis_sayisi  FROM orders o  JOIN employees e ON e.employee_id = o.employee_id  JOIN branches b ON b.branch_id = e.branch_id  WHERE o.status = 'Tamamlandı'  GROUP BY e.employee_id, e.first_name, e.last_name, b.name  ORDER BY siparis_sayisi DESC  LIMIT 1`
  - predicted rows: [['İrem Demir', 'Kadıköy Şubesi', 1085]] | gold rows: [['İrem', 'Demir', 'Kadıköy Şubesi']]
- **q56** (aggregation) Menüden kaldırılan ürünlerin 1 Haziran 2026 ve sonrasındaki satış adetleri
  - predicted: `SELECT p.name AS urun, SUM(oi.quantity) AS satis_adedi FROM products p JOIN order_items oi ON oi.product_id = p.product_id JOIN orders o ON o.order_id = oi.order_id WHERE p.is_active = 0 AND o.status = 'Tamamlandı' AND o.order_date >= '2026-06-01' GROUP BY p.product_id, p.name ORDER BY satis_adedi DESC`
  - predicted rows: [] | gold rows: [['Vegan Wrap', 0], ['Waffle', 0]]
- **q58** (değer bağlama) Bursa'da yaşayan müşterilerin en çok tercih ettiği ödeme yöntemi
  - predicted: `SELECT o.payment_method AS odeme_yontemi, COUNT(*) AS siparis_sayisi  FROM customers cu  JOIN orders o ON cu.customer_id = o.customer_id  WHERE cu.city = 'Bursa' AND o.status = 'Tamamlandı'  GROUP BY o.payment_method  ORDER BY siparis_sayisi DESC  LIMIT 1`
  - predicted rows: [['Kredi Kartı', 515]] | gold rows: [['Kredi Kartı']]
