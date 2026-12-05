# Run comparison: `q7b` vs `gemini`

- **q7b**: run `20261205-195939-final-local7b-rtx4060`, model `qwen2.5-coder:7b`, 60 questions
- **gemini**: run `20261205-195000-final-gemini-flash-lite`, model `gemini-flash-lite-latest`, 60 questions

## Overall (execution accuracy %, latency p50 in ms)

| Method | q7b strict | q7b relaxed | q7b exec | q7b p50 | gemini strict | gemini relaxed | gemini exec | gemini p50 |
|---|---|---|---|---|---|---|---|---|
| turkishql | 65.0 | 76.7 | 100.0 | 1420 | 73.3 | 88.3 | 100.0 | 4039 |
| few_shot | 45.0 | 53.3 | 80.0 | 967 | 63.3 | 75.0 | 98.3 | 1838 |

## Strict accuracy by difficulty (`q7b` → `gemini`)

| Method | easy | medium | hard |
|---|---|---|---|
| turkishql | 80.0 → 86.7 (n=15) | 74.1 → 85.2 (n=27) | 38.9 → 44.4 (n=18) |
| few_shot | 73.3 → 80.0 (n=15) | 44.4 → 77.8 (n=27) | 22.2 → 27.8 (n=18) |

## Strict accuracy by category (`q7b` → `gemini`)

| Method | aggregation | basit | değer bağlama | filtre | group by | göreli tarih | iç içe sorgu | join | karşılaştırma | superlative | sözlük | türkçe karakter yok | yazım hatası | zaman serisi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turkishql | 57.1 → 71.4 (n=7) | 66.7 → 66.7 (n=3) | 66.7 → 83.3 (n=6) | 77.8 → 77.8 (n=9) | 100.0 → 100.0 (n=5) | 50.0 → 75.0 (n=4) | 0.0 → 33.3 (n=3) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 66.7 → 33.3 (n=3) | 66.7 → 83.3 (n=6) | 75.0 → 100.0 (n=4) | 100.0 → 100.0 (n=1) | 75.0 → 75.0 (n=4) |
| few_shot | 42.9 → 71.4 (n=7) | 66.7 → 66.7 (n=3) | 16.7 → 50.0 (n=6) | 66.7 → 88.9 (n=9) | 100.0 → 80.0 (n=5) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=3) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 33.3 → 33.3 (n=3) | 16.7 → 66.7 (n=6) | 50.0 → 75.0 (n=4) | 0.0 → 100.0 (n=1) | 50.0 → 75.0 (n=4) |

## Question-level flips (strict) and McNemar test

| Method | both right | only `gemini` right | only `q7b` right | both wrong | McNemar p |
|---|---|---|---|---|---|
| turkishql | 37 | 7 | 2 | 14 | 0.180 |
| few_shot | 21 | 17 | 6 | 16 | 0.035 |

### turkishql: 7 question(s) fixed by `gemini`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- q7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- gemini: `SELECT name AS urun, unit_price AS fiyat 
FROM products 
WHERE unit_price > 150 
ORDER BY unit_price DESC`

**q20** (medium, sözlük): 2026 yılında şehirlere göre ciro

- gold: `SELECT b.city, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city`
- q7b: `SELECT cu.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id JOIN customers cu ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY cu.city ORDER BY ciro DESC`
- gemini: `SELECT b.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city ORDER BY ciro DESC`

**q31** (medium, türkçe karakter yok): Eskisehir subesi ne zaman acildi?

- gold: `SELECT opened_date FROM branches WHERE city = 'Eskişehir'`
- q7b: `SELECT opened_date AS acilis_tarihi FROM branches WHERE name = 'Kadıköy Şubesi'`
- gemini: `SELECT opened_date AS acilis_tarihi FROM branches WHERE city = 'Eskişehir'`

**q34** (medium, değer bağlama): Mobil ödeme ile yapılan online siparişler kaç tane?

- gold: `SELECT COUNT(*) FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online' AND status = 'Tamamlandı'`
- q7b: `SELECT COUNT(*) AS mobil_odeme_siparis_sayisi FROM orders WHERE payment_method = 'Mobil Ödeme' AND channel = 'Online'`
- gemini: `SELECT COUNT(*) AS siparis_sayisi 
FROM orders 
WHERE status = 'Tamamlandı' 
  AND payment_method = 'Mobil Ödeme' 
  AND channel = 'Online'`

**q36** (medium, aggregation): Siparişlerde ortalama kaç kalem ürün var?

- gold: `SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT order_id), 2) FROM order_items`
- q7b: `SELECT AVG(oi.quantity) AS ortalama_kalem FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- gemini: `SELECT ROUND(CAST(COUNT(*) AS REAL) / COUNT(DISTINCT order_id), 2) AS ortalama_kalem_sayisi FROM order_items`

**q48** (hard, iç içe sorgu): 2026 yılında hiç sipariş vermemiş kayıtlı müşteri sayısı

- gold: `SELECT COUNT(*) FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- q7b: `SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL AND status = 'Tamamlandı' AND order_date >= '2026-01-01' AND order_date < '2027-01-01')`
- gemini: `SELECT COUNT(*) AS musteri_sayisi 
FROM customers 
WHERE customer_id NOT IN (
    SELECT DISTINCT customer_id 
    FROM orders 
    WHERE customer_id IS NOT NULL 
      AND order_date >= '2026-01-01' 
      AND order_date < '2027-01-01'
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
    (SUM(CASE WHEN o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) - 
     SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END)) * 100.0 / 
    SUM(CASE WHEN o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END), 2
  ) AS ciro_artis_yuzdesi
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
WHERE o.status = 'Tamamlandı' 
  AND ((o.order_date >= '2026-01-01' AND o.order_date < '2026-12-01') 
       OR (o.order_date >= '2025-01-01' AND o.order_date < '2025-12-01'))`


### turkishql: 2 question(s) broken by `gemini`

**q35** (medium, filtre): 2024 yılı ve sonrasında açılan şubeler hangileri?

- gold: `SELECT name FROM branches WHERE opened_date >= '2024-01-01'`
- q7b: `SELECT name AS sube_adı FROM branches WHERE opened_date >= '2024-01-01'`
- gemini: `SELECT name AS sube_adi, city AS il, district AS ilce, opened_date AS acilis_tarihi FROM branches WHERE opened_date >= '2024-01-01' ORDER BY opened_date ASC`

**q47** (hard, superlative): En çok harcama yapan Altın üye kim ve ne kadar harcamış?

- gold: `SELECT cu.first_name, cu.last_name, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY harcama DESC LIMIT 1`
- q7b: `SELECT cu.first_name AS ad, cu.last_name AS soyad, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama 
FROM customers cu 
JOIN orders o ON o.customer_id = cu.customer_id 
JOIN order_items oi ON oi.order_id = o.order_id 
WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' 
GROUP BY cu.customer_id 
ORDER BY toplam_harcama DESC 
LIMIT 1`
- gemini: `SELECT 
    c.first_name || ' ' || c.last_name AS ad_soyad, 
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama 
FROM customers c 
JOIN orders o ON o.customer_id = c.customer_id 
JOIN order_items oi ON oi.order_id = o.order_id 
WHERE c.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' 
GROUP BY c.customer_id, c.first_name, c.last_name 
ORDER BY toplam_harcama DESC 
LIMIT 1`


### few_shot: 17 question(s) fixed by `gemini`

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
- gemini: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro 
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
JOIN branches b ON b.branch_id = o.branch_id 
WHERE b.district = 'Kadıköy' AND o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'`

**q25** (medium, değer bağlama): Baklava toplamda kaç adet satıldı?

- gold: `SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Baklava' AND o.status = 'Tamamlandı'`
- q7b: `SELECT SUM(oi.quantity) AS toplam_adet FROM order_items oi JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Baklava'`
- gemini: `SELECT SUM(oi.quantity) AS toplam_satis_adeti FROM order_items oi JOIN products p ON p.product_id = oi.product_id JOIN orders o ON o.order_id = oi.order_id WHERE p.name = 'Baklava' AND o.status = 'Tamamlandı'`

**q30** (medium, sözlük): Ortalama sepet tutarı ne kadar?

- gold: `SELECT ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) / COUNT(DISTINCT o.order_id), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- q7b: `SELECT AVG(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS ortalama_sepet_tutari FROM order_items oi JOIN orders o ON o.order_id = oi.order_id WHERE o.status = 'Tamamlandı'`
- gemini: `SELECT ROUND(AVG(sepet_tutar), 2) AS ortalama_sepet_tutari 
FROM (
  SELECT o.order_id, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS sepet_tutar 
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
- gemini: `SELECT unit_price FROM products WHERE name LIKE '%Cheesecake%'`

**q36** (medium, aggregation): Siparişlerde ortalama kaç kalem ürün var?

- gold: `SELECT ROUND(1.0 * COUNT(*) / COUNT(DISTINCT order_id), 2) FROM order_items`
- q7b: `SELECT AVG(quantity) AS ortalama_kalem FROM order_items`
- gemini: `SELECT AVG(item_count) AS ortalama_kalem_sayisi FROM (SELECT order_id, COUNT(*) AS item_count FROM order_items GROUP BY order_id)`

**q39** (medium, değer bağlama): Türk kahvesinin 2026'daki toplam satış adedi

- gold: `SELECT SUM(oi.quantity) FROM order_items oi JOIN orders o ON o.order_id = oi.order_id JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Türk Kahvesi' AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`
- q7b: `SELECT SUM(oi.quantity) AS toplam_satış_adedi FROM order_items oi JOIN products p ON p.product_id = oi.product_id WHERE p.name = 'Türk Kahvesi' AND oi.order_date >= '2026-01-01' AND oi.order_date < '2027-01-01'`
- gemini: `SELECT SUM(oi.quantity) AS toplam_satis_adedi FROM order_items oi JOIN products p ON p.product_id = oi.product_id JOIN orders o ON o.order_id = oi.order_id WHERE p.name = 'Türk Kahvesi' AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`

**q40** (medium, join): İade edilen siparişlerin şubelere göre sayısı

- gold: `SELECT b.name, COUNT(*) FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'İade' GROUP BY b.name`
- q7b: `SELECT b.name AS sube, COUNT(DISTINCT o.order_id) AS iade_siparis_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'İade Edildi' GROUP BY b.name ORDER BY iade_siparis_sayisi DESC`
- gemini: `SELECT b.name AS sube, COUNT(o.order_id) AS iade_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'İade' GROUP BY b.name ORDER BY iade_sayisi DESC`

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

**q50** (hard, aggregation): Müşterilerin yaş gruplarına (18-25, 26-40, 41-60, 60 üstü) göre dağılımı

- gold: `SELECT CASE WHEN 2026 - birth_year <= 25 THEN '18-25' WHEN 2026 - birth_year <= 40 THEN '26-40' WHEN 2026 - birth_year <= 60 THEN '41-60' ELSE '60 üstü' END AS grup, COUNT(*) FROM customers GROUP BY grup`
- q7b: `SELECT 
  CASE 
    WHEN birth_year BETWEEN 1999 AND 2006 THEN '18-25'
    WHEN birth_year BETWEEN 1986 AND 2005 THEN '26-40'
    WHEN birth_year BETWEEN 1966 AND 1985 THEN '41-60'
    ELSE '60 üstü'
  END AS yas_grubu,
  COUNT(*) AS musteri_sayisi
FROM customers
GROUP BY yas_grubu
ORDER BY yas_grubu`
- gemini: `SELECT 
  CASE 
    WHEN (2026 - birth_year) BETWEEN 18 AND 25 THEN '18-25'
    WHEN (2026 - birth_year) BETWEEN 26 AND 40 THEN '26-40'
    WHEN (2026 - birth_year) BETWEEN 41 AND 60 THEN '41-60'
    WHEN (2026 - birth_year) > 60 THEN '60 üstü'
    ELSE 'Diğer'
  END AS yas_grubu,
  COUNT(*) AS musteri_sayisi
FROM customers
WHERE birth_year IS NOT NULL
GROUP BY yas_grubu
ORDER BY 
  CASE yas_grubu
    WHEN '18-25' THEN 1
    WHEN '26-40' THEN 2
    WHEN '41-60' THEN 3
    WHEN '60 üstü' THEN 4
    ELSE 5
  END`


### few_shot: 6 question(s) broken by `gemini`

**q10** (easy, filtre): Stok adedi 300'ün üzerinde olan ürünler hangileri?

- gold: `SELECT name FROM products WHERE stock_quantity > 300`
- q7b: `SELECT name AS urun FROM products WHERE stock_quantity > 300`
- gemini: `SELECT name AS urun, stock_quantity AS stok_adedi FROM products WHERE stock_quantity > 300 ORDER BY stock_quantity DESC`

**q15** (easy, aggregation): Depodaki toplam stok adedi kaç?

- gold: `SELECT SUM(stock_quantity) FROM products`
- q7b: `SELECT SUM(stock_quantity) AS toplam_stok FROM products`
- gemini: `SELECT SUM(stock_quantity) AS toplam_stok FROM products WHERE is_active = 1`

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
- gemini: `SELECT channel, COUNT(*) AS siparis_sayisi FROM orders GROUP BY channel ORDER BY siparis_sayisi DESC`

**q47** (hard, superlative): En çok harcama yapan Altın üye kim ve ne kadar harcamış?

- gold: `SELECT cu.first_name, cu.last_name, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS harcama FROM customers cu JOIN orders o ON o.customer_id = cu.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE cu.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY harcama DESC LIMIT 1`
- q7b: `SELECT c.first_name, c.last_name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS toplam_harcama
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE c.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı'
GROUP BY c.customer_id
ORDER BY toplam_harcama DESC
LIMIT 1`
- gemini: `SELECT c.first_name || ' ' || c.last_name AS musteri, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id WHERE c.loyalty_tier = 'Altın' AND o.status = 'Tamamlandı' GROUP BY c.customer_id, c.first_name, c.last_name ORDER BY toplam_harcama DESC LIMIT 1`

**q55** (hard, join): En çok sipariş alan çalışan kim ve hangi şubede çalışıyor?

- gold: `SELECT e.first_name, e.last_name, b.name FROM orders o JOIN employees e ON e.employee_id = o.employee_id JOIN branches b ON b.branch_id = e.branch_id WHERE o.status = 'Tamamlandı' GROUP BY e.employee_id ORDER BY COUNT(*) DESC LIMIT 1`
- q7b: `SELECT e.first_name, e.last_name, b.name AS sube FROM employees e JOIN orders o ON o.employee_id = e.employee_id JOIN branches b ON b.branch_id = o.branch_id GROUP BY e.employee_id, b.branch_id ORDER BY COUNT(o.order_id) DESC LIMIT 1`
- gemini: `SELECT e.first_name || ' ' || e.last_name AS calisan, b.name AS sube, COUNT(o.order_id) AS siparis_sayisi 
FROM orders o 
JOIN employees e ON e.employee_id = o.employee_id 
JOIN branches b ON b.branch_id = e.branch_id 
WHERE o.status = 'Tamamlandı' 
GROUP BY e.employee_id, calisan, sube 
ORDER BY siparis_sayisi DESC 
LIMIT 1`

