# Run comparison: `q7b` vs `q3b`

- **q7b**: run `20261205-195939-final-local7b-rtx4060`, model `qwen2.5-coder:7b`, 60 questions
- **q3b**: run `20261205-195752-final-local3b-rtx4060`, model `qwen2.5-coder:3b`, 60 questions

## Overall (execution accuracy %, latency p50 in ms)

| Method | q7b strict | q7b relaxed | q7b exec | q7b p50 | q3b strict | q3b relaxed | q3b exec | q3b p50 |
|---|---|---|---|---|---|---|---|---|
| turkishql | 65.0 | 76.7 | 100.0 | 1420 | 66.7 | 80.0 | 100.0 | 712 |
| few_shot | 45.0 | 53.3 | 80.0 | 967 | 41.7 | 48.3 | 78.3 | 449 |

## Strict accuracy by difficulty (`q7b` → `q3b`)

| Method | easy | medium | hard |
|---|---|---|---|
| turkishql | 80.0 → 86.7 (n=15) | 74.1 → 81.5 (n=27) | 38.9 → 27.8 (n=18) |
| few_shot | 73.3 → 86.7 (n=15) | 44.4 → 37.0 (n=27) | 22.2 → 11.1 (n=18) |

## Strict accuracy by category (`q7b` → `q3b`)

| Method | aggregation | basit | değer bağlama | filtre | group by | göreli tarih | iç içe sorgu | join | karşılaştırma | superlative | sözlük | türkçe karakter yok | yazım hatası | zaman serisi |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| turkishql | 57.1 → 42.9 (n=7) | 66.7 → 66.7 (n=3) | 66.7 → 50.0 (n=6) | 77.8 → 88.9 (n=9) | 100.0 → 100.0 (n=5) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=3) | 50.0 → 75.0 (n=4) | 0.0 → 0.0 (n=1) | 66.7 → 33.3 (n=3) | 66.7 → 83.3 (n=6) | 75.0 → 100.0 (n=4) | 100.0 → 100.0 (n=1) | 75.0 → 75.0 (n=4) |
| few_shot | 42.9 → 42.9 (n=7) | 66.7 → 66.7 (n=3) | 16.7 → 16.7 (n=6) | 66.7 → 88.9 (n=9) | 100.0 → 80.0 (n=5) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=3) | 50.0 → 50.0 (n=4) | 0.0 → 0.0 (n=1) | 33.3 → 0.0 (n=3) | 16.7 → 16.7 (n=6) | 50.0 → 0.0 (n=4) | 0.0 → 100.0 (n=1) | 50.0 → 25.0 (n=4) |

## Question-level flips (strict) and McNemar test

| Method | both right | only `q3b` right | only `q7b` right | both wrong | McNemar p |
|---|---|---|---|---|---|
| turkishql | 36 | 4 | 3 | 17 | 1.000 |
| few_shot | 19 | 6 | 8 | 27 | 0.791 |

### turkishql: 4 question(s) fixed by `q3b`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- q7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- q3b: `SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price > 150`

**q20** (medium, sözlük): 2026 yılında şehirlere göre ciro

- gold: `SELECT b.city, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city`
- q7b: `SELECT cu.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id JOIN customers cu ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY cu.city ORDER BY ciro DESC`
- q3b: `SELECT b.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city ORDER BY ciro DESC`

**q27** (medium, join): Çankaya şubesindeki çalışanların adları ve görevleri

- gold: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.district = 'Çankaya'`
- q7b: `SELECT e.first_name || ' ' || e.last_name AS calisan, e.role AS gorev FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`
- q3b: `SELECT e.first_name, e.last_name, e.role FROM employees e JOIN branches b ON b.branch_id = e.branch_id WHERE b.name = 'Çankaya Şubesi'`

**q31** (medium, türkçe karakter yok): Eskisehir subesi ne zaman acildi?

- gold: `SELECT opened_date FROM branches WHERE city = 'Eskişehir'`
- q7b: `SELECT opened_date AS acilis_tarihi FROM branches WHERE name = 'Kadıköy Şubesi'`
- q3b: `SELECT opened_date FROM branches WHERE city = 'Eskişehir'`


### turkishql: 3 question(s) broken by `q3b`

**q23** (medium, değer bağlama): Kredi kartıyla ödenen siparişlerin yüzdesi nedir?

- gold: `SELECT ROUND(100.0 * SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) / COUNT(*), 2) FROM orders WHERE status = 'Tamamlandı'`
- q7b: `SELECT ROUND(COUNT(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE NULL END) * 100.0 / COUNT(order_id), 2) AS kredi_karti_yuzdesi FROM orders WHERE status = 'Tamamlandı'`
- q3b: `SELECT CAST(COUNT(*) AS REAL) * 100 / (SELECT COUNT(*) FROM orders WHERE status = 'Tamamlandı') AS kredi_karti_orani FROM orders WHERE payment_method = 'Kredi Kartı'`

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
- q3b: `SELECT cu.first_name, cu.last_name, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS toplam_harcama
FROM customers cu
JOIN orders o ON o.customer_id = cu.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE cu.loyalty_tier = 'Altın'
GROUP BY cu.customer_id
ORDER BY toplam_harcama DESC
LIMIT 1`

**q50** (hard, aggregation): Müşterilerin yaş gruplarına (18-25, 26-40, 41-60, 60 üstü) göre dağılımı

- gold: `SELECT CASE WHEN 2026 - birth_year <= 25 THEN '18-25' WHEN 2026 - birth_year <= 40 THEN '26-40' WHEN 2026 - birth_year <= 60 THEN '41-60' ELSE '60 üstü' END AS grup, COUNT(*) FROM customers GROUP BY grup`
- q7b: `SELECT 
  CASE 
    WHEN 2026 - birth_year BETWEEN 18 AND 25 THEN '18-25'
    WHEN 2026 - birth_year BETWEEN 26 AND 40 THEN '26-40'
    WHEN 2026 - birth_year BETWEEN 41 AND 60 THEN '41-60'
    ELSE '60 üstü'
  END AS yas_grubu,
  COUNT(*) AS musteri_sayisi
FROM customers
GROUP BY yas_grubu
ORDER BY musteri_sayisi DESC`
- q3b: `SELECT 
    CASE 
        WHEN birth_year >= 1998 THEN '18-25'
        WHEN birth_year >= 1983 THEN '26-40'
        WHEN birth_year >= 1968 THEN '41-60'
        ELSE '60 üstü'
    END AS yaş_grubu,
    COUNT(*) AS musteri_sayisi
FROM customers
GROUP BY yaş_grubu
ORDER BY yaş_grubu`


### few_shot: 6 question(s) fixed by `q3b`

**q04** (easy, filtre): Fiyatı 150 TL'den yüksek olan ürünleri listele.

- gold: `SELECT name, unit_price FROM products WHERE unit_price > 150`
- q7b: `SELECT name AS urun FROM products WHERE unit_price > 150`
- q3b: `SELECT p.name AS urun, p.unit_price AS fiyat FROM products p WHERE p.unit_price > 150`

**q14** (easy, filtre): Toplam kaç sipariş iptal edildi?

- gold: `SELECT COUNT(*) FROM orders WHERE status = 'İptal'`
- q7b: `SELECT COUNT(order_id) AS iptal_edilen_siparis_sayisi FROM orders WHERE status = 'İptal Edildi'`
- q3b: `SELECT COUNT(*) AS siparis_sayisi FROM orders WHERE status = 'İptal'`

**q20** (medium, sözlük): 2026 yılında şehirlere göre ciro

- gold: `SELECT b.city, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city`
- q7b: `SELECT c.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY c.city ORDER BY ciro DESC`
- q3b: `SELECT b.city AS sehir, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01' GROUP BY b.city ORDER BY ciro DESC`

**q26** (medium, göreli tarih): Bu ay en çok sipariş alan şube hangisi?

- gold: `SELECT b.name FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2026-11-01' AND o.order_date < '2026-12-01' GROUP BY b.name ORDER BY COUNT(*) DESC LIMIT 1`
- q7b: `SELECT b.name AS sube, COUNT(DISTINCT o.order_id) AS siparis_sayisi 
FROM orders o 
JOIN branches b ON b.branch_id = o.branch_id 
WHERE o.status = 'Tamamlandı' 
  AND o.order_date >= '2026-11-01' 
  AND o.order_date < '2026-12-01' 
GROUP BY b.name 
ORDER BY siparis_sayisi DESC 
LIMIT 1`
- q3b: `SELECT b.name AS sube FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE strftime('%Y-%m', o.order_date) = '2026-11' GROUP BY b.name ORDER BY COUNT(DISTINCT order_id) DESC LIMIT 1`

**q33** (medium, yazım hatası): Cheescake'in fiyatı kaç lira?

- gold: `SELECT unit_price FROM products WHERE name = 'Cheesecake'`
- q7b: `SELECT unit_price AS fiyati FROM products WHERE name = 'Cheescake'`
- q3b: `SELECT unit_price FROM products WHERE name = 'Cheesecake'`

**q58** (hard, değer bağlama): Bursa'da yaşayan müşterilerin en çok tercih ettiği ödeme yöntemi

- gold: `SELECT o.payment_method FROM orders o JOIN customers cu ON cu.customer_id = o.customer_id WHERE cu.city = 'Bursa' AND o.status = 'Tamamlandı' GROUP BY o.payment_method ORDER BY COUNT(*) DESC LIMIT 1`
- q7b: `SELECT payment_method, COUNT(*) AS tercih_sayisi 
FROM orders 
JOIN customers ON customers.customer_id = orders.customer_id 
WHERE customers.city = 'Bursa' 
GROUP BY payment_method 
ORDER BY tercih_sayisi DESC 
LIMIT 1`
- q3b: `SELECT payment_method FROM orders WHERE customer_id IN (SELECT customer_id FROM customers WHERE city = 'Bursa') GROUP BY payment_method ORDER BY COUNT(*) DESC LIMIT 1`


### few_shot: 8 question(s) broken by `q3b`

**q23** (medium, değer bağlama): Kredi kartıyla ödenen siparişlerin yüzdesi nedir?

- gold: `SELECT ROUND(100.0 * SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) / COUNT(*), 2) FROM orders WHERE status = 'Tamamlandı'`
- q7b: `SELECT CAST(SUM(CASE WHEN payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(order_id) AS kredi_karti_yuzdesi FROM orders WHERE status = 'Tamamlandı'`
- q3b: `SELECT CAST(SUM(CASE WHEN o.payment_method = 'Kredi Kartı' THEN 1 ELSE 0 END) AS REAL) * 100 / COUNT(*) AS kredi_karti_orani FROM orders o`

**q24** (medium, group by): Satış kanallarına göre sipariş sayısı

- gold: `SELECT channel, COUNT(*) FROM orders WHERE status = 'Tamamlandı' GROUP BY channel`
- q7b: `SELECT channel AS satis_kanali, COUNT(order_id) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' GROUP BY channel ORDER BY siparis_sayisi DESC`
- q3b: `SELECT channel, COUNT(DISTINCT order_id) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' AND order_date >= '2026-01-01' AND order_date < '2027-01-01' GROUP BY channel ORDER BY siparis_sayisi DESC`

**q32** (medium, türkçe karakter yok): istanbuldaki subelerin ilceleri

- gold: `SELECT district FROM branches WHERE city = 'İstanbul'`
- q7b: `SELECT DISTINCT district FROM branches WHERE city = 'İstanbul'`
- q3b: `SELECT DISTINCT b.city, b.district FROM branches b WHERE b.city = 'İstanbul'`

**q38** (medium, göreli tarih): Son 30 günde kaç yeni müşteri kaydoldu?

- gold: `SELECT COUNT(*) FROM customers WHERE signup_date >= '2026-11-01' AND signup_date <= '2026-11-30'`
- q7b: `SELECT COUNT(*) AS yeni_musteri_sayisi FROM customers WHERE signup_date >= '2026-10-30'`
- q3b: `SELECT COUNT(DISTINCT customer_id) AS yeni_musteri_sayisi FROM customers WHERE signup_date >= date('now', '-30 days')`

**q41** (medium, türkçe karakter yok): altin uyelerin sayisi

- gold: `SELECT COUNT(*) FROM customers WHERE loyalty_tier = 'Altın'`
- q7b: `SELECT COUNT(*) AS altin_uyeler_sayisi FROM customers WHERE loyalty_tier = 'Altın'`
- q3b: `SELECT COUNT(*) AS altin_uyeleri_sayisi FROM employees WHERE role = 'Altın Uyeleri'`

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
- q3b: `SELECT c.first_name, c.last_name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS toplam_harcama
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
JOIN order_items oi ON oi.order_id = o.order_id
WHERE c.loyalty_tier = 'Altın'
GROUP BY c.customer_id
ORDER BY toplam_harcama DESC
LIMIT 1`

**q57** (hard, sözlük): Online kanalın toplam ciro içindeki payı yüzde kaç?

- gold: `SELECT ROUND(100.0 * SUM(CASE WHEN o.channel = 'Online' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) / SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı'`
- q7b: `SELECT ROUND(SUM(CASE WHEN channel = 'Online' THEN oi.quantity * oi.unit_price * (1 - oi.discount_rate) ELSE 0 END) * 100 / SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS online_ciro_yuzdesi
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'Tamamlandı'`
- q3b: `SELECT SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS ciro, 
       SUM(oi.quantity * oi.unit_price) AS toplam_satis_ciro, 
       (SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) / SUM(oi.quantity * oi.unit_price)) * 100 AS payi_yuzde
FROM orders o 
JOIN order_items oi ON oi.order_id = o.order_id 
WHERE o.channel = 'Online' AND o.status = 'Tamamlandı' AND o.order_date >= '2026-01-01' AND o.order_date < '2027-01-01'`

**q59** (hard, zaman serisi): 2025'te çeyrek bazında ciro (Q1-Q4)

- gold: `SELECT 'Q' || ((CAST(strftime('%m', o.order_date) AS INTEGER) + 2) / 3) AS ceyrek, ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) FROM orders o JOIN order_items oi ON oi.order_id = o.order_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01' GROUP BY ceyrek ORDER BY ceyrek`
- q7b: `SELECT 
  CASE 
    WHEN strftime('%m', order_date) BETWEEN '01' AND '03' THEN 'Q1'
    WHEN strftime('%m', order_date) BETWEEN '04' AND '06' THEN 'Q2'
    WHEN strftime('%m', order_date) BETWEEN '07' AND '09' THEN 'Q3'
    WHEN strftime('%m', order_date) BETWEEN '10' AND '12' THEN 'Q4'
  END AS quarter,
  ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)), 2) AS ciro
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.status = 'Tamamlandı' AND o.order_date >= '2025-01-01' AND o.order_date < '2026-01-01'
GROUP BY quarter
ORDER BY quarter`
- q3b: `SELECT strftime('%Y-%m', order_date) AS ay, COUNT(DISTINCT order_id) AS siparis_sayisi, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_rate)) AS ciro FROM orders o JOIN order_items oi ON oi.order_id = o.order_id JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND order_date >= '2025-01-01' AND order_date < '2026-01-01' GROUP BY strftime('%Y-%m', order_date) ORDER BY ay`

