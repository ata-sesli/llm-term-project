# Run comparison: `base7b` vs `ft7b`

- **laptop_q4**: run `20261128-174219-qwen7b-v2`, model `qwen2.5-coder:7b`, 60 questions
- **base7b**: run `20261202-225350-base7b`, model `base`, 60 questions
- **ft7b**: run `20261202-225015-ft7b`, model `turkishql-ft`, 60 questions

## Overall (execution accuracy %, latency p50 in ms)

| Method | laptop_q4 strict | laptop_q4 relaxed | laptop_q4 exec | laptop_q4 p50 | base7b strict | base7b relaxed | base7b exec | base7b p50 | ft7b strict | ft7b relaxed | ft7b exec | ft7b p50 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turkishql | 66.7 | 78.3 | 100.0 | 3049 | 66.7 | 78.3 | 100.0 | 788 | 68.3 | 83.3 | 98.3 | 880 |
| turkishql_no_correction | 63.3 | 73.3 | 95.0 | 2905 | 65.0 | 76.7 | 98.3 | 741 | 68.3 | 83.3 | 95.0 | 826 |
| turkishql_no_linking | 66.7 | 78.3 | 100.0 | 2958 | - | - | - | - | - | - | - | - |
| few_shot | 41.7 | 53.3 | 81.7 | 2230 | - | - | - | - | - | - | - | - |
| translate_en | 31.7 | 41.7 | 68.3 | 2664 | - | - | - | - | - | - | - | - |
| zero_shot | 26.7 | 31.7 | 66.7 | 2155 | 23.3 | 31.7 | 65.0 | 536 | 26.7 | 33.3 | 55.0 | 598 |

## Strict accuracy by difficulty (`base7b` → `ft7b`)

| Method | easy | medium | hard |
|---|---|---|---|
| turkishql | 80.0 → 86.7 (n=15) | 77.8 → 74.1 (n=27) | 38.9 → 44.4 (n=18) |
| turkishql_no_correction | 80.0 → 86.7 (n=15) | 77.8 → 74.1 (n=27) | 33.3 → 44.4 (n=18) |
| zero_shot | 53.3 → 60.0 (n=15) | 18.5 → 22.2 (n=27) | 5.6 → 5.6 (n=18) |

## Strict accuracy by category (`base7b` → `ft7b`)

| Method | aggregation | basit | değer bağlama | filtre | group by | göreli tarih | iç içe sorgu | join | karşılaştırma | superlative | sözlük | türkçe karakter yok | yazım hatası | zaman serisi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turkishql | 71.4 → 57.1 (n=7) | 66.7 → 66.7 (n=3) | 66.7 → 83.3 (n=6) | 77.8 → 77.8 (n=9) | 100.0 → 80.0 (n=5) | 50.0 → 75.0 (n=4) | 33.3 → 0.0 (n=3) | 50.0 → 75.0 (n=4) | 0.0 → 0.0 (n=1) | 33.3 → 66.7 (n=3) | 83.3 → 66.7 (n=6) | 75.0 → 75.0 (n=4) | 100.0 → 100.0 (n=1) | 50.0 → 75.0 (n=4) |
| turkishql_no_correction | 57.1 → 57.1 (n=7) | 66.7 → 66.7 (n=3) | 66.7 → 83.3 (n=6) | 77.8 → 77.8 (n=9) | 100.0 → 80.0 (n=5) | 50.0 → 75.0 (n=4) | 33.3 → 0.0 (n=3) | 50.0 → 75.0 (n=4) | 0.0 → 0.0 (n=1) | 33.3 → 66.7 (n=3) | 83.3 → 66.7 (n=6) | 75.0 → 75.0 (n=4) | 100.0 → 100.0 (n=1) | 50.0 → 75.0 (n=4) |
| zero_shot | 28.6 → 28.6 (n=7) | 100.0 → 100.0 (n=3) | 16.7 → 0.0 (n=6) | 33.3 → 44.4 (n=9) | 40.0 → 60.0 (n=5) | 25.0 → 25.0 (n=4) | 0.0 → 0.0 (n=3) | 25.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 0.0 → 0.0 (n=3) | 0.0 → 0.0 (n=6) | 25.0 → 25.0 (n=4) | 0.0 → 0.0 (n=1) | 0.0 → 0.0 (n=4) |

## Question-level flips (strict) and McNemar test

| Method | both right | only `ft7b` right | only `base7b` right | both wrong | McNemar p |
|---|---|---|---|---|---|
| turkishql | 35 | 6 | 5 | 14 | 1.000 |
| turkishql_no_correction | 35 | 6 | 4 | 15 | 0.754 |
| zero_shot | 13 | 3 | 1 | 43 | 0.625 |

### turkishql: 6 question(s) fixed by `ft7b`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- base7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- ft7b: `SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price > 150 ORDER BY fiyat`

**q27** (medium, join): Çankaya şubesindeki çalışanların adları ve görevleri

- gold: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.district = 'Çankaya'`
- base7b: `SELECT e.first_name || ' ' || e.last_name AS isim, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`
- ft7b: `SELECT e.first_name AS ad, e.last_name AS soyad, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`

**q34** (medium, değer bağlama): Mobil ödeme ile yapılan online siparişler kaç tane?

- gold: `SELECT COUNT(*) FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`
- base7b: `SELECT COUNT(*) AS mobil_odeme_ile_online_siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online'`
- ft7b: `SELECT COUNT(*) AS siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`

**q47** (hard, superlative): En çok harcama yapan Altın üye kim ve ne kadar harcamış?

- gold: `SELECT cu.first_name, cu.last_name, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY harcama DESC LIMIT 1`
- base7b: `SELECT cu.first_name || ' ' || cu.last_name AS musterinin_adi, 
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama
FROM customers cu
JOIN orders o ON o.customer_id = cu.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı'
GROUP BY cu.customer_id
ORDER BY toplam_harcama DESC
LIMIT 1`
- ft7b: `SELECT cu.first_name AS ad, cu.last_name AS soyad, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY toplam_harcama DESC LIMIT 1`

**q51** (hard, zaman serisi): Kadıköy ve Beşiktaş şubelerinin 2026 aylık sipariş sayıları

- gold: `SELECT strftime('%Y-%m', o.order_date) AS ay, b.name, COUNT(*) FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE b.district IN ('Kadıköy', 'Beşiktaş') AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY ay, b.name ORDER BY ay, b.name`
- base7b: `SELECT 
  b.district AS sube,
  strftime('%Y-%m', o.order_date) AS ay,
  COUNT(DISTINCT o.order_id) AS siparis_sayisi
FROM 
  orders o
JOIN 
  branches b ON b.branch_id = o.branch_id
WHERE 
  b.district IN ('Kadıköy', 'Beşiktaş') 
  AND o.status = 'Tamamlandı' 
  AND o.order_date >= '2026-01-01' 
  AND o.order_date < '2027-01-01'
GROUP BY 
  b.district, ay
ORDER BY 
  b.district, ay`
- ft7b: `SELECT strftime('%Y-%m', o.order_date) AS ay, b.name AS sube, COUNT(*) AS siparis_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE b.name IN ('Kadıköy Şubesi', 'Beşiktaş Şubesi') AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY ay, b.name ORDER BY ay, sube`

**q54** (hard, göreli tarih): Geçen yıla göre bu yıl ciro yüzde kaç arttı? (yılın aynı dönemi, 1 Ocak - 30 Kasım)

- gold: `SELECT ROUND(100.0 * (SUM(CASE WHEN o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) / SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - 1), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- base7b: `SELECT 
    ROUND(
        ((SUM(CASE WHEN strftime('%Y', o.order_date) = '2026' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) -
         SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) /
         SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) * 100,
        2
    ) AS ciro_yuzde_artisi
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-12-01'`
- ft7b: `SELECT ROUND(100.0 * (SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) / SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END), 2) AS artis FROM orders o JOIN order_items oi ON oi.order_id = o.order_id`


### turkishql: 5 question(s) broken by `ft7b`

**q18** (medium, group by): Kategori başına ürün sayısı

- gold: `SELECT c.name, COUNT(p.product_id) FROM categories c LEFT JOIN products p ON p.category_id = c.category_id GROUP BY c.name`
- base7b: `SELECT c.name AS kategori, COUNT(p.product_id) AS urun_sayisi FROM products p JOIN categories c ON c.category_id = p.category_id GROUP BY c.name ORDER BY urun_sayisi DESC`
- ft7b: `SELECT c.name AS kategori, COUNT(*) AS urun_sayisi FROM products p JOIN categories c ON c.category_id = p.category_id WHERE p.is_active = 1 GROUP BY c.name ORDER BY urun_sayisi DESC`

**q20** (medium, sözlük): 2026 yılında şehirlere göre ciro

- gold: `SELECT b.city, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city`
- base7b: `SELECT b.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro 
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
JOIN branches b ON b.branch_id = o.branch_id 
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' 
GROUP BY b.city 
ORDER BY ciro DESC`
- ft7b: `SELECT cu.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN customers cu ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY cu.city ORDER BY ciro DESC`

**q35** (medium, filtre): 2024 yılı ve sonrasında açılan şubeler hangileri?

- gold: `SELECT name FROM branches WHERE opened_date >= '2024-01-01'`
- base7b: `SELECT name AS sube_adı FROM branches WHERE opened_date >= '2024-01-01'`
- ft7b: `SELECT name AS sube_adi, city AS sehir, district AS ilce, strftime('%Y-%m-%d', opened_date) AS acilis_tarihi FROM branches WHERE opened_date >= '2024-01-01' ORDER BY acilis_tarihi`

**q48** (hard, iç içe sorgu): 2026 yılında hiç sipariş vermemiş kayıtlı müşteri sayısı

- gold: `SELECT COUNT(*) FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- base7b: `SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- ft7b: `SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND status = 'Tamamlandı' AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`

**q56** (hard, aggregation): Menüden kaldırılan ürünlerin 1 Haziran 2026 ve sonrasındaki satış adetleri

- gold: `SELECT p.name, COALESCE(SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2026-06-01' THEN oi.quantity END), 0) FROM products p LEFT JOIN order_items oi ON oi.product_id = p.product_id LEFT JOIN orders o ON o.order_id = oi.order_id WHERE p.is_active = 0 GROUP BY p.name`
- base7b: `SELECT p.name AS urun, SUM(CASE WHEN o.order_date >= '2026-06-01' THEN oi.quantity ELSE 0 END) AS satis_adedi 
FROM order_items oi 
JOIN orders o ON o.order_id = oi.order_id 
JOIN products p ON p.product_id = oi.product_id 
WHERE p.is_active = 0 AND o.status = 'Tamamlandı' 
GROUP BY p.name 
ORDER BY satis_adedi DESC`
- ft7b: `SELECT o.order_date AS tarih, SUM(oi.quantity) AS adet FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id WHERE p.is_active = 0 AND o.status = 'Tamamlandı' AND o.order_date >= '2026-06-01' GROUP BY o.order_date ORDER BY tarih`


### turkishql_no_correction: 6 question(s) fixed by `ft7b`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- base7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- ft7b: `SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price > 150 ORDER BY fiyat`

**q27** (medium, join): Çankaya şubesindeki çalışanların adları ve görevleri

- gold: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.district = 'Çankaya'`
- base7b: `SELECT e.first_name || ' ' || e.last_name AS isim, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`
- ft7b: `SELECT e.first_name AS ad, e.last_name AS soyad, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`

**q34** (medium, değer bağlama): Mobil ödeme ile yapılan online siparişler kaç tane?

- gold: `SELECT COUNT(*) FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`
- base7b: `SELECT COUNT(*) AS mobil_odeme_ile_online_siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online'`
- ft7b: `SELECT COUNT(*) AS siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`

**q47** (hard, superlative): En çok harcama yapan Altın üye kim ve ne kadar harcamış?

- gold: `SELECT cu.first_name, cu.last_name, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY harcama DESC LIMIT 1`
- base7b: `SELECT cu.first_name || ' ' || cu.last_name AS musterinin_adi, 
       ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama
FROM customers cu
JOIN orders o ON o.customer_id = cu.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı'
GROUP BY cu.customer_id
ORDER BY toplam_harcama DESC
LIMIT 1`
- ft7b: `SELECT cu.first_name AS ad, cu.last_name AS soyad, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY toplam_harcama DESC LIMIT 1`

**q51** (hard, zaman serisi): Kadıköy ve Beşiktaş şubelerinin 2026 aylık sipariş sayıları

- gold: `SELECT strftime('%Y-%m', o.order_date) AS ay, b.name, COUNT(*) FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE b.district IN ('Kadıköy', 'Beşiktaş') AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY ay, b.name ORDER BY ay, b.name`
- base7b: `SELECT 
  b.district AS sube,
  strftime('%Y-%m', o.order_date) AS ay,
  COUNT(DISTINCT o.order_id) AS siparis_sayisi
FROM 
  orders o
JOIN 
  branches b ON b.branch_id = o.branch_id
WHERE 
  b.district IN ('Kadıköy', 'Beşiktaş') 
  AND o.status = 'Tamamlandı' 
  AND o.order_date >= '2026-01-01' 
  AND o.order_date < '2027-01-01'
GROUP BY 
  b.district, ay
ORDER BY 
  b.district, ay`
- ft7b: `SELECT strftime('%Y-%m', o.order_date) AS ay, b.name AS sube, COUNT(*) AS siparis_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE b.name IN ('Kadıköy Şubesi', 'Beşiktaş Şubesi') AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY ay, b.name ORDER BY ay, sube`

**q54** (hard, göreli tarih): Geçen yıla göre bu yıl ciro yüzde kaç arttı? (yılın aynı dönemi, 1 Ocak - 30 Kasım)

- gold: `SELECT ROUND(100.0 * (SUM(CASE WHEN o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) / SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - 1), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- base7b: `SELECT 
    ROUND(
        ((SUM(CASE WHEN strftime('%Y', o.order_date) = '2026' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) -
         SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) /
         SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) * 100,
        2
    ) AS ciro_yuzde_artisi
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-12-01'`
- ft7b: `SELECT ROUND(100.0 * (SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) / SUM(CASE WHEN o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END), 2) AS artis FROM orders o JOIN order_items oi ON oi.order_id = o.order_id`


### turkishql_no_correction: 4 question(s) broken by `ft7b`

**q18** (medium, group by): Kategori başına ürün sayısı

- gold: `SELECT c.name, COUNT(p.product_id) FROM categories c LEFT JOIN products p ON p.category_id = c.category_id GROUP BY c.name`
- base7b: `SELECT c.name AS kategori, COUNT(p.product_id) AS urun_sayisi FROM products p JOIN categories c ON c.category_id = p.category_id GROUP BY c.name ORDER BY urun_sayisi DESC`
- ft7b: `SELECT c.name AS kategori, COUNT(*) AS urun_sayisi FROM products p JOIN categories c ON c.category_id = p.category_id WHERE p.is_active = 1 GROUP BY c.name ORDER BY urun_sayisi DESC`

**q20** (medium, sözlük): 2026 yılında şehirlere göre ciro

- gold: `SELECT b.city, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city`
- base7b: `SELECT b.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro 
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
JOIN branches b ON b.branch_id = o.branch_id 
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' 
GROUP BY b.city 
ORDER BY ciro DESC`
- ft7b: `SELECT cu.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN customers cu ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY cu.city ORDER BY ciro DESC`

**q35** (medium, filtre): 2024 yılı ve sonrasında açılan şubeler hangileri?

- gold: `SELECT name FROM branches WHERE opened_date >= '2024-01-01'`
- base7b: `SELECT name AS sube_adı FROM branches WHERE opened_date >= '2024-01-01'`
- ft7b: `SELECT name AS sube_adi, city AS sehir, district AS ilce, strftime('%Y-%m-%d', opened_date) AS acilis_tarihi FROM branches WHERE opened_date >= '2024-01-01' ORDER BY acilis_tarihi`

**q48** (hard, iç içe sorgu): 2026 yılında hiç sipariş vermemiş kayıtlı müşteri sayısı

- gold: `SELECT COUNT(*) FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- base7b: `SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- ft7b: `SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND status = 'Tamamlandı' AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`


### zero_shot: 3 question(s) fixed by `ft7b`

**q12** (easy, filtre): En son açılan şube hangisi?

- gold: `SELECT name FROM branches ORDER BY opened_date DESC LIMIT 1`
- base7b: `SELECT name FROM branches WHERE opened_date = '2026-11-30'`
- ft7b: `SELECT name FROM branches ORDER BY opened_date DESC LIMIT 1`

**q37** (medium, group by): Görevlere göre ortalama maaş

- gold: `SELECT role, ROUND(AVG(monthly_salary), 2) FROM employees GROUP BY role`
- base7b: `SELECT AVG(monthly_salary) AS average_salary FROM employees`
- ft7b: `SELECT role, AVG(monthly_salary) AS average_salary FROM employees GROUP BY role`

**q55** (hard, join): En çok sipariş alan çalışan kim ve hangi şubede çalışıyor?

- gold: `SELECT e.first_name, e.last_name, b.name FROM orders o JOIN employees e ON e.employee_id = o.employee_id JOIN branches b ON b.branch_id = e.branch_id WHERE o.status = 'Tamamlandı' GROUP BY e.employee_id ORDER BY COUNT(*) DESC LIMIT 1`
- base7b: `SELECT e.employee_id, e.first_name, e.last_name, b.branch_id, b.name AS branch_name
FROM employees e
JOIN orders o ON e.employee_id = o.employee_id
JOIN branches b ON o.branch_id = b.branch_id
GROUP BY e.employee_id, e.first_name, e.last_name, b.branch_id, b.name
ORDER BY COUNT(o.order_id) DESC
LIMIT 1`
- ft7b: `SELECT e.first_name, e.last_name, b.name AS branch_name FROM employees e JOIN orders o ON e.employee_id = o.employee_id JOIN branches b ON o.branch_id = b.branch_id GROUP BY e.employee_id ORDER BY COUNT(o.order_id) DESC LIMIT 1`


### zero_shot: 1 question(s) broken by `ft7b`

**q58** (hard, değer bağlama): Bursa'da yaşayan müşterilerin en çok tercih ettiği ödeme yöntemi

- gold: `SELECT o.payment_method FROM orders o JOIN customers cu ON cu.customer_id = o.customer_id WHERE cu.city = 'Bursa' AND o.status = 'Tamamlandı' GROUP BY o.payment_method ORDER BY COUNT(*) DESC LIMIT 1`
- base7b: `SELECT payment_method 
FROM orders 
JOIN customers ON orders.customer_id = customers.customer_id 
WHERE customers.city = 'Bursa' 
GROUP BY payment_method 
ORDER BY COUNT(*) DESC 
LIMIT 1`
- ft7b: `SELECT o.payment_method, COUNT(*) AS count FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE c.city = 'Bursa' GROUP BY o.payment_method ORDER BY count DESC LIMIT 1`

