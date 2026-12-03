# Run comparison: `q7b` vs `gemini`

- **q7b**: run `20261203-193538-local7b-rtx4060`, model `qwen2.5-coder:7b`, 60 questions
- **gemini**: run `20261203-185049-gemini-flash-lite`, model `gemini-flash-lite-latest`, 60 questions

## Overall (execution accuracy %, latency p50 in ms)

| Method | q7b strict | q7b relaxed | q7b exec | q7b p50 | gemini strict | gemini relaxed | gemini exec | gemini p50 |
|---|---|---|---|---|---|---|---|---|
| turkishql | 65.0 | 76.7 | 100.0 | 1431 | 71.7 | 86.7 | 100.0 | 3212 |
| few_shot | 43.3 | 51.7 | 80.0 | 931 | 65.0 | 76.7 | 98.3 | 3509 |

## Strict accuracy by difficulty (`q7b` → `gemini`)

| Method | easy | medium | hard |
|---|---|---|---|
| turkishql | 80.0 → 86.7 (n=15) | 77.8 → 85.2 (n=27) | 33.3 → 38.9 (n=18) |
| few_shot | 73.3 → 93.3 (n=15) | 44.4 → 77.8 (n=27) | 16.7 → 22.2 (n=18) |

## Strict accuracy by category (`q7b` → `gemini`)

| Method | aggregation | basit | değer bağlama | filtre | group by | göreli tarih | iç içe sorgu | join | karşılaştırma | superlative | sözlük | türkçe karakter yok | yazım hatası | zaman serisi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turkishql | 42.9 → 57.1 (n=7) | 66.7 → 66.7 (n=3) | 66.7 → 83.3 (n=6) | 77.8 → 77.8 (n=9) | 100.0 → 100.0 (n=5) | 50.0 → 75.0 (n=4) | 33.3 → 33.3 (n=3) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 66.7 → 66.7 (n=3) | 83.3 → 83.3 (n=6) | 75.0 → 100.0 (n=4) | 100.0 → 100.0 (n=1) | 50.0 → 50.0 (n=4) |
| few_shot | 42.9 → 71.4 (n=7) | 66.7 → 66.7 (n=3) | 16.7 → 50.0 (n=6) | 66.7 → 100.0 (n=9) | 100.0 → 80.0 (n=5) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=3) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 33.3 → 66.7 (n=3) | 16.7 → 66.7 (n=6) | 50.0 → 75.0 (n=4) | 0.0 → 100.0 (n=1) | 25.0 → 50.0 (n=4) |

## Question-level flips (strict) and McNemar test

| Method | both right | only `gemini` right | only `q7b` right | both wrong | McNemar p |
|---|---|---|---|---|---|
| turkishql | 38 | 5 | 1 | 16 | 0.219 |
| few_shot | 23 | 16 | 3 | 18 | 0.004 |

### turkishql: 5 question(s) fixed by `gemini`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- q7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- gemini: `SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price > 150 ORDER BY unit_price DESC`

**q31** (medium, türkçe karakter yok): Eskisehir subesi ne zaman acildi?

- gold: `SELECT opened_date FROM branches WHERE city = 'Eskişehir'`
- q7b: `SELECT opened_date AS acilis_tarihi FROM branches WHERE city = 'Eskişehir' AND name = 'Kadıköy Şubesi'`
- gemini: `SELECT opened_date AS acilis_tarihi FROM branches WHERE city = 'Eskişehir'`

**q34** (medium, değer bağlama): Mobil ödeme ile yapılan online siparişler kaç tane?

- gold: `SELECT COUNT(*) FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`
- q7b: `SELECT COUNT(*) AS mobil_odeme_siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online'`
- gemini: `SELECT COUNT(*) AS siparis_sayisi 
FROM orders 
WHERE payment_method = 'Mobil Ödeme' 
  AND channel = 'Online' 
  AND status = 'Tamamlandı'`

**q36** (medium, aggregation): Siparişlerde ortalama kaç kalem ürün var?

- gold: `SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT order_id), 2) FROM order_items`
- q7b: `SELECT AVG(oi.quantity) AS ortalama_kalem FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'Tamamlandı'`
- gemini: `SELECT ROUND(CAST(SUM(item_count) AS REAL) / COUNT(order_id), 2) AS ortalama_kalem_sayisi
FROM (
  SELECT o.order_id, COUNT(oi.order_item_id) AS item_count
  FROM orders o
  JOIN order_items oi ON o.order_id = oi.order_id
  WHERE o.status = 'Tamamlandı'
  GROUP BY o.order_id
)`

**q54** (hard, göreli tarih): Geçen yıla göre bu yıl ciro yüzde kaç arttı? (yılın aynı dönemi, 1 Ocak - 30 Kasım)

- gold: `SELECT ROUND(100.0 * (SUM(CASE WHEN o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) / SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - 1), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- q7b: `SELECT 
  ROUND(
    (SUM(CASE WHEN strftime('%Y', o.order_date) = '2026' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) -
     SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) /
    SUM(CASE WHEN strftime('%Y', o.order_date) = '2025' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) * 100, 2
  ) AS yuzde_artis
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-12-01'`
- gemini: `SELECT 
    ROUND(
        (
            SUM(CASE WHEN o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - 
            SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)
        ) * 100.0 / 
        NULLIF(SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END), 0)
    , 2) AS ciro_artis_yuzdesi
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
WHERE o.status = 'Tamamlandı' 
  AND ((o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01') OR (o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01'))`


### turkishql: 1 question(s) broken by `gemini`

**q35** (medium, filtre): 2024 yılı ve sonrasında açılan şubeler hangileri?

- gold: `SELECT name FROM branches WHERE opened_date >= '2024-01-01'`
- q7b: `SELECT name AS sube_adı FROM branches WHERE opened_date >= '2024-01-01'`
- gemini: `SELECT name AS sube_adi, city AS il, district AS ilce, opened_date AS acilis_tarihi FROM branches WHERE opened_date >= '2024-01-01' ORDER BY opened_date`


### few_shot: 16 question(s) fixed by `gemini`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- q7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- gemini: `SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price > 150 ORDER BY unit_price DESC`

**q09** (easy, filtre): Kadın müşteri sayısı kaç?

- gold: `SELECT COUNT(*) FROM customers WHERE gender = 'K'`
- q7b: `SELECT COUNT(*) AS kadın_musteri_sayisi FROM customers WHERE gender = 'Kadın'`
- gemini: `SELECT COUNT(*) AS kadin_musteri_sayisi FROM customers WHERE gender = 'K'`

**q14** (easy, filtre): Toplam kaç sipariş iptal edildi?

- gold: `SELECT COUNT(*) FROM orders WHERE status = 'İptal'`
- q7b: `SELECT COUNT(order_id) AS iptal_edilen_siparis_sayisi FROM orders WHERE status = 'İptal Edildi'`
- gemini: `SELECT COUNT(*) AS iptal_edilen_siparis_sayisi FROM orders WHERE status = 'İptal'`

**q16** (medium, sözlük): Toplam ciromuz ne kadar?

- gold: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- q7b: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`
- gemini: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`

**q21** (medium, superlative): En çok satılan 5 ürün ve satış adetleri

- gold: `SELECT p.name, SUM(oi.quantity) AS adet FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'Tamamlandı' GROUP BY p.name ORDER BY adet DESC LIMIT 5`
- q7b: `SELECT p.name AS urun, SUM(oi.quantity) AS satılan_adet FROM order_items oi JOIN products p ON p.product_id = oi.product_id GROUP BY p.name ORDER BY satılan_adet DESC LIMIT 5`
- gemini: `SELECT p.name AS urun, SUM(oi.quantity) AS toplam_satis_adeti FROM order_items oi JOIN products p ON p.product_id = oi.product_id JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'Tamamlandı' GROUP BY p.product_id, p.name ORDER BY toplam_satis_adeti DESC LIMIT 5`

**q22** (medium, değer bağlama): Kadıköy şubesinin 2025 cirosu ne kadar?

- gold: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = 'Kadıköy Şubesi' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'`
- q7b: `SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = 'Kadıköy' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'`
- gemini: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE b.district = 'Kadıköy' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'`

**q25** (medium, değer bağlama): Baklava toplamda kaç adet satıldı?

- gold: `SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Baklava' AND o.status = 'Tamamlandı'`
- q7b: `SELECT SUM(oi.quantity) AS toplam_adet FROM order_items oi JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Baklava'`
- gemini: `SELECT SUM(oi.quantity) AS toplam_satis_adeti FROM order_items oi JOIN products p ON p.product_id = oi.product_id JOIN orders o ON o.order_id = oi.order_id WHERE p.name = 'Baklava' AND o.status = 'Tamamlandı'`

**q27** (medium, join): Çankaya şubesindeki çalışanların adları ve görevleri

- gold: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.district = 'Çankaya'`
- q7b: `SELECT e.first_name AS ad, e.last_name AS soyad, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya'`
- gemini: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.district = 'Çankaya'`

**q30** (medium, sözlük): Ortalama sepet tutarı ne kadar?

- gold: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) / COUNT(DISTINCT o.order_id), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- q7b: `SELECT AVG(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS ortalama_sepet_tutari FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'Tamamlandı'`
- gemini: `SELECT ROUND(AVG(order_total), 2) AS ortalama_sepet_tutari FROM (
  SELECT o.order_id, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS order_total 
  FROM orders o 
  JOIN order_items oi ON oi.order_id = o.order_id 
  WHERE o.status = 'Tamamlandı' 
  GROUP BY o.order_id
)`

**q31** (medium, türkçe karakter yok): Eskisehir subesi ne zaman acildi?

- gold: `SELECT opened_date FROM branches WHERE city = 'Eskişehir'`
- q7b: `SELECT opened_date AS acilis_tarihi FROM branches WHERE name = 'Eskisehir'`
- gemini: `SELECT opened_date FROM branches WHERE city = 'Eskişehir' OR name LIKE '%Eskişehir%'`

**q33** (medium, yazım hatası): Cheescake'in fiyatı kaç lira?

- gold: `SELECT unit_price FROM products WHERE name = 'Cheesecake'`
- q7b: `SELECT unit_price AS fiyati FROM products WHERE name = 'Cheescake'`
- gemini: `SELECT unit_price AS fiyat FROM products WHERE name = 'Cheesecake'`

**q36** (medium, aggregation): Siparişlerde ortalama kaç kalem ürün var?

- gold: `SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT order_id), 2) FROM order_items`
- q7b: `SELECT AVG(quantity) AS ortalama_kalem FROM order_items`
- gemini: `SELECT AVG(item_count) AS ortalama_kalem_sayisi FROM (SELECT order_id, COUNT(*) AS item_count FROM order_items GROUP BY order_id)`

**q39** (medium, değer bağlama): Türk kahvesinin 2026'daki toplam satış adedi

- gold: `SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Türk Kahvesi' AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`
- q7b: `SELECT SUM(oi.quantity) AS toplam_satış_adedi FROM order_items oi JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Türk Kahvesi' AND oi.order_date >= '2026-01-01' AND oi.order_date < '2027-01-01'`
- gemini: `SELECT SUM(oi.quantity) AS toplam_satis_adedi FROM order_items oi JOIN products p ON p.product_id = oi.product_id JOIN orders o ON o.order_id = oi.order_id WHERE p.name = 'Türk Kahvesi' AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`

**q42** (medium, aggregation): Paket serviste en çok kullanılan ödeme yöntemi

- gold: `SELECT payment_method FROM orders WHERE channel = 'Paket Servis' AND status = 'Tamamlandı' GROUP BY payment_method ORDER BY COUNT(*) DESC LIMIT 1`
- q7b: `SELECT payment_method AS odeme_yontemi, COUNT(*) AS kullanma_sayisi FROM orders WHERE channel = 'Paket Servisi' GROUP BY payment_method ORDER BY kullanma_sayisi DESC LIMIT 1`
- gemini: `SELECT payment_method FROM orders WHERE channel = 'Paket Servis' GROUP BY payment_method ORDER BY COUNT(*) DESC LIMIT 1`

**q44** (hard, zaman serisi): Soğuk içeceklerin 2025 yılındaki aylık satış adetleri

- gold: `SELECT strftime('%Y-%m', o.order_date) AS ay, SUM(oi.quantity) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id JOIN categories c ON c.category_id = p.category_id WHERE c.name = 'Soğuk İçecekler' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY ay ORDER BY ay`
- q7b: `SELECT strftime('%Y-%m', o.order_date) AS ay, COUNT(DISTINCT oi.order_item_id) AS satıs_adedi 
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
JOIN products p ON p.product_id = oi.product_id 
JOIN categories c ON c.category_id = p.category_id 
WHERE c.name = 'Soğuk içecekler' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' 
GROUP BY ay 
ORDER BY ay`
- gemini: `SELECT strftime('%Y-%m', o.order_date) AS ay, SUM(oi.quantity) AS toplam_satis_adeti FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id JOIN categories c ON c.category_id = p.category_id WHERE c.name = 'Soğuk İçecekler' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY ay ORDER BY ay`

**q49** (hard, sözlük): Her şubenin 2026 brüt kârı

- gold: `SELECT b.name, ROUND(SUM(oi.quantity * (oi.unit_price * (1 - oi.discount_rate) - p.unit_cost)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.name`
- q7b: `SELECT b.name AS sube, ROUND(SUM(oi.quantity * oi.unit_price), 2) AS brut_kar FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.name ORDER BY brut_kar DESC`
- gemini: `SELECT b.name AS sube, ROUND(SUM(oi.quantity * (oi.unit_price * (1 - oi.discount_rate) - p.unit_cost)), 2) AS brut_kar FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN products p ON p.product_id = oi.product_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.branch_id, b.name ORDER BY brut_kar DESC`


### few_shot: 3 question(s) broken by `gemini`

**q23** (medium, değer bağlama): Kredi kartıyla ödenen siparişlerin yüzdesi nedir?

- gold: `SELECT ROUND(100.0 * SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) / COUNT(*), 2) FROM orders WHERE status = 'Tamamlandı'`
- q7b: `SELECT CAST(SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(order_id) AS kredi_karti_yuzdesi FROM orders WHERE status = 'Tamamlandı'`
- gemini: `SELECT 
  ROUND(
    SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 
    2
  ) AS kredi_karti_yuzdesi 
FROM orders`

**q24** (medium, group by): Satış kanallarına göre sipariş sayısı

- gold: `SELECT channel, COUNT(*) FROM orders WHERE status = 'Tamamlandı' GROUP BY channel`
- q7b: `SELECT channel AS satis_kanali, COUNT(order_id) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' GROUP BY channel ORDER BY siparis_sayisi DESC`
- gemini: `SELECT channel AS satis_kanali, COUNT(*) AS siparis_sayisi FROM orders GROUP BY channel ORDER BY siparis_sayisi DESC`

**q55** (hard, join): En çok sipariş alan çalışan kim ve hangi şubede çalışıyor?

- gold: `SELECT e.first_name, e.last_name, b.name FROM orders o JOIN employees e ON e.employee_id = o.employee_id JOIN branches b ON b.branch_id = e.branch_id WHERE o.status = 'Tamamlandı' GROUP BY e.employee_id ORDER BY COUNT(*) DESC LIMIT 1`
- q7b: `SELECT e.first_name, e.last_name, b.name AS sube FROM employees e JOIN orders o ON o.employee_id = e.employee_id JOIN branches b ON b.branch_id = o.branch_id GROUP BY e.employee_id, b.branch_id ORDER BY COUNT(o.order_id) DESC LIMIT 1`
- gemini: `SELECT e.first_name || ' ' || e.last_name AS calisan, b.name AS sube, COUNT(o.order_id) AS siparis_sayisi 
FROM orders o 
JOIN employees e ON e.employee_id = o.employee_id 
JOIN branches b ON b.branch_id = e.branch_id 
WHERE o.status = 'Tamamlandı' 
GROUP BY e.employee_id 
ORDER BY siparis_sayisi DESC 
LIMIT 1`

