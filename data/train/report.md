# Eğitim veri seti raporu

- Toplam çift: **1427** (train 1285, val 142)
- Şablon sayısı: 80, şablon başına en fazla 60 doldurma
- Sızıntı eşikleri: soru kök Jaccard ≥ 0.5, SQL şekil benzerliği ≥ 0.91 (test setindeki herhangi bir soruya/gold sorguya karşı)

## Kategori
| Kategori | Örnek |
|---|---|
| filtre | 272 |
| değer bağlama | 268 |
| sözlük | 187 |
| göreli tarih | 131 |
| join | 106 |
| karşılaştırma | 101 |
| group by | 91 |
| superlative | 83 |
| zaman serisi | 69 |
| iç içe sorgu | 60 |
| aggregation | 59 |

## Zorluk
| Zorluk | Örnek |
|---|---|
| medium | 705 |
| easy | 369 |
| hard | 353 |

## Çeşitlendirme
| Tür | Örnek |
|---|---|
| orijinal | 1165 |
| türkçe karakter yok | 191 |
| yazım hatası | 71 |

## Şablon bazında filtreler
| Şablon | Üretilen | boş sonuç | eşitlik (top-N) | sızıntı: SQL (q20) | sızıntı: SQL (q38) | sızıntı: SQL (q44) | sızıntı: SQL (q60) | sızıntı: soru | şemada eksik tablo | Kalan (varyantlarla) |
|---|---|---|---|---|---|---|---|---|---|---|
| p_price_between | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 11 |
| p_price_lt | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| p_cat_list | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 12 |
| p_cat_avg | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 9 | 0 | 7 |
| p_cat_cheapest | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 13 |
| p_cat_priciest | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 5 |
| p_cat_avg_group | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| p_margin_top | 6 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| p_cat_stock_gt | 36 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 45 |
| p_cat_active_count | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 4 |
| p_cat_stock_sum | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| p_cost_above_avg | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| p_price_cost | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 71 |
| p_category_of | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 71 |
| e_branch_count | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 21 |
| e_branch_manager | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 |
| e_role_by_branch | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |
| e_branch_salary | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 |
| e_salary_gt | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| e_top_paid_role | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 3 |
| e_hired_year | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| b_city_count | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| b_location | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| e_avg_salary_branch | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| c_city_tier | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 61 |
| c_city_tiers | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 19 | 0 | 0 |
| c_tier_age | 6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |
| c_signup_year | 8 | 0 | 0 | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| c_gender | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| c_signup_monthly | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| c_birth_range | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 15 |
| o_year_channel_rev | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 3 |
| o_year_payment_rev | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 4 |
| o_cat_year_rev | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 29 |
| o_product_year_rev | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 73 |
| o_branch_year_profit | 32 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 40 |
| o_top_profit_products | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |
| o_branch_basket | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 10 |
| o_channel_basket | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| o_branch_month_rev_channel | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 67 |
| o_year_discount_total | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| o_branch_items_per_order | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 8 | 0 | 11 |
| o_branch_month_count | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 76 |
| o_cancel_by_branch_year | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 |
| o_cancel_rate_branch | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| o_payment_share_year | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 |
| o_branch_year_payment | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 81 |
| o_pay_channel_rev | 18 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 18 |
| o_tier_year_spend | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 0 |
| o_city_branch_orders | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 75 |
| o_tier_rev_year | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 4 |
| o_role_orders_year | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| o_branch_monthly_rev | 32 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 | 33 |
| o_product_monthly_qty | 60 | 0 | 0 | 0 | 0 | 60 | 0 | 0 | 0 | 0 |
| o_weekday_count | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| o_branch_hourly | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 19 |
| w_monthly_change | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| o_top_branch_rev_year | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| o_bottom_branch_rev_year | 4 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| o_city_top_products | 48 | 0 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 46 |
| o_branch_year_top_products | 60 | 0 | 5 | 0 | 0 | 0 | 55 | 0 | 0 | 0 |
| o_top_employees_year | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 0 |
| o_branch_top_customers | 48 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 56 | 0 |
| w_cat_top_product | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| w_city_top_customer | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| w_month_top_branch | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 |
| o_compare_branches | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 73 |
| o_weekend_vs_weekday | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| o_month_compare_count | 22 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 23 |
| o_above_avg_orders | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 2 |
| o_unsold_products | 60 | 34 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 37 |
| o_branches_above_avg_rev | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| h_loyal_customers | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 15 |
| w_branch_share | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 4 |
| o_rel_top_products | 48 | 0 | 18 | 0 | 0 | 0 | 0 | 12 | 0 | 20 |
| o_rel_channel_count | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 9 |
| o_rel_status | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 9 | 0 | 10 |
| o_rel_cat_rev | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 17 |
| o_rel_branch_rank | 16 | 0 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 0 |
| o_rel_branch_channel | 60 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 75 |

## Soru sızıntısıyla elenen örnekler (ilk 15)
- `30-80 TL arası fiyatlı ürünleri listele.` ≈ q08
- `Soğuk İçecekler kategorisinde hangi ürünler var?` ≈ q13
- `Paketli Ürünler kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `Paketli Ürüner kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `Soğuk İçecekler kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `Tatlılar kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `Sıcak İçecekler kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `sicak icecekler kategorisindeki urunlerin ortalama fiyati nedir?` ≈ q08
- `Sandviçler kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `Fırın Ürünleri kategorisindeki ürünlerin ortalama fiyatı nedir?` ≈ q08
- `firin urunleri kategorisindeki urunlerin ortalama fiyati nedir?` ≈ q08
- `Soğuk İçecekler kategorisinde en düşük fiyatlı ürün` ≈ q13
- `Soğuk İçecekler kategorisindeki en ucuz ürün hangisi?` ≈ q13
- `Tatlılar kategorisindeki en pahalı ürün hangisi?` ≈ q05
- `Soğuk İçecekler kategorisindeki en pahalı ürün hangisi?` ≈ q05

## Linking'in tabloyu bulamadığı için elenen örnekler (ilk 15)
Aynı sorular canlı sistemde de eksik şemayla modele gider: linking için iyileştirme listesi.
- `En çok maaş alan kasiyer hangisi?` → prompt'ta yok: branches
- `En çok maaş alan barista hangisi?` → prompt'ta yok: branches
- `En çok maaş alan müdür hangisi?` → prompt'ta yok: branches
- `Siit'in 2025 yılındaki cirosu` → prompt'ta yok: products
- `Ton Balılı Sandviç'in 2025 yılındaki cirosu` → prompt'ta yok: products
- `Türk Khavesi'nin 2026 yılındaki cirosu` → prompt'ta yok: products
- `2026'da Standart seviyesindeki müşteriler toplam ne kadar harcadı?` → prompt'ta yok: order_items, orders
- `Altın üyelerin 2025 yılındaki toplam harcaması` → prompt'ta yok: order_items
- `2026'da Gümüş seviyesindeki müşteriler toplam ne kadar harcadı?` → prompt'ta yok: order_items, orders
- `Standart üyelerin 2026 yılındaki toplam harcaması` → prompt'ta yok: order_items
- `standart uyelerin 2026 yilindaki toplam harcamasi` → prompt'ta yok: order_items
- `2025'te Altın seviyesindeki müşteriler toplam ne kadar harcadı?` → prompt'ta yok: order_items, orders
- `2025'te altin seviyesindeki musteriler toplam ne kadar harcadi?` → prompt'ta yok: order_items, orders
- `Altın üyelerin 2026 yılındaki toplam harcaması` → prompt'ta yok: order_items
- `2025'te Gümüş seviyesindeki müşteriler toplam ne kadar harcadı?` → prompt'ta yok: order_items, orders
