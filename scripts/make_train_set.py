"""Generate a fine-tuning set of Turkish question -> SQL pairs for the demo database.

How it works
  1. ~70 question/SQL templates are filled with real values from the database
     (branches, products, categories, cities, months, relative dates ...).
  2. Some questions are also written without Turkish characters or with a typo,
     the same way users type them; the SQL keeps the correct value.
  3. Every SQL is validated with the project's validator and executed: errors, empty results and
     ambiguous top-N answers (ties at the cut-off) are dropped.
  4. Leakage check against data/test_set.jsonl: a pair is dropped when its question is close to a test
     question (stem Jaccard) or its SQL has the same shape as a gold query (query split).
  5. Each pair is written as a chat sample whose user message is exactly the prompt the TurkishQL
     pipeline sends at inference time (linked schema, glossary, value hints, date hints, few-shot examples).

Output (data/train/):
  train.jsonl, val.jsonl   {"messages": [system, user, assistant]}  - ready for TRL / Unsloth SFT
  pairs.jsonl              question, sql, template, category, split ... for reading and reviewing
  report.md                counts per template, category and filter

Run:  python scripts/make_train_set.py
"""
from __future__ import annotations

import difflib
import itertools
import json
import random
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import sqlglot
from sqlglot import exp

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from turkishql import prompts, seed  # noqa: E402
from turkishql.config import settings  # noqa: E402
from turkishql.db import execute  # noqa: E402
from turkishql.linking import link  # noqa: E402
from turkishql.textutil import fold, stem, tokens, tr_lower  # noqa: E402
from turkishql.validator import validate  # noqa: E402

RNG_SEED = 2026
MAX_PER_TEMPLATE = 60
P_NO_DIACRITICS = 0.15
P_TYPO = 0.08
VAL_SHARE = 0.10
LEAK_QUESTION_JACCARD = 0.5
LEAK_SQL_SIMILARITY = 0.91
OUT_DIR = ROOT / "data" / "train"

REV = "oi.quantity * oi.unit_price * (1 - oi.discount_rate)"
PROF = "oi.quantity * (oi.unit_price * (1 - oi.discount_rate) - p.unit_cost)"
OJ = "orders o JOIN order_items oi ON oi.order_id = o.order_id"
YEAR = "o.order_date >= '{year}-01-01' AND o.order_date < '{year_next}-01-01'"
YEAR_NO_ALIAS = "order_date >= '{year}-01-01' AND order_date < '{year_next}-01-01'"

# (id, category, difficulty, slots, question phrasings, sql)
# Slots are filled from the database (see fillers()). @REV/@PROF/@OJ/@YEAR/@YEARN are SQL macros.
TEMPLATES: list[tuple[str, str, str, list[str], list[str], str]] = [
    # ---------------------------------------------------------------- products & categories
    ("p_price_between", "filtre", "easy", ["price_range"],
     ["Fiyatı {lo} TL ile {hi} TL arasında olan ürünler hangileri?", "{lo}-{hi} TL arası fiyatlı ürünleri listele."],
     "SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price BETWEEN {lo} AND {hi} ORDER BY fiyat"),
    ("p_price_lt", "filtre", "easy", ["price_lt"],
     ["Fiyatı {plt} TL'nin altında olan ürünler", "{plt} liradan ucuz ürünler hangileri?"],
     "SELECT name AS urun, unit_price AS fiyat FROM products WHERE unit_price < {plt} ORDER BY fiyat"),
    ("p_cat_list", "join", "easy", ["category"],
     ["{cat} kategorisinde hangi ürünler var?", "{cat} kategorisindeki ürünleri listele."],
     "SELECT p.name AS urun FROM products p JOIN categories c ON c.category_id = p.category_id WHERE c.name = '{cat}'"),
    ("p_cat_avg", "aggregation", "easy", ["category"],
     ["{cat} kategorisindeki ürünlerin ortalama fiyatı nedir?", "{cat} kategorisinde ortalama fiyat ne kadar?"],
     "SELECT ROUND(AVG(p.unit_price), 2) AS ortalama_fiyat FROM products p JOIN categories c "
     "ON c.category_id = p.category_id WHERE c.name = '{cat}'"),
    ("p_cat_cheapest", "superlative", "easy", ["category"],
     ["{cat} kategorisindeki en ucuz ürün hangisi?", "{cat} kategorisinde en düşük fiyatlı ürün"],
     "SELECT p.name AS urun, p.unit_price AS fiyat FROM products p JOIN categories c ON c.category_id = p.category_id "
     "WHERE c.name = '{cat}' ORDER BY fiyat ASC LIMIT 1"),
    ("p_cat_priciest", "superlative", "easy", ["category"],
     ["{cat} kategorisindeki en pahalı ürün hangisi?", "{cat} kategorisinde fiyatı en yüksek ürün"],
     "SELECT p.name AS urun, p.unit_price AS fiyat FROM products p JOIN categories c ON c.category_id = p.category_id "
     "WHERE c.name = '{cat}' ORDER BY fiyat DESC LIMIT 1"),
    ("p_cat_avg_group", "group by", "easy", [],
     ["Kategorilere göre ortalama ürün fiyatı", "Her kategorinin ortalama fiyatı nedir?"],
     "SELECT c.name AS kategori, ROUND(AVG(p.unit_price), 2) AS ortalama_fiyat FROM categories c "
     "JOIN products p ON p.category_id = c.category_id GROUP BY c.name ORDER BY ortalama_fiyat DESC"),
    ("p_margin_top", "superlative", "medium", ["n"],
     ["Birim kâr marjı (fiyat - maliyet) en yüksek {n} ürün",
      "Fiyatı ile maliyeti arasındaki fark en büyük {n} ürün hangileri?"],
     "SELECT name AS urun, ROUND(unit_price - unit_cost, 2) AS marj FROM products ORDER BY marj DESC LIMIT {n}"),
    ("p_cat_stock_gt", "join", "medium", ["category", "stock"],
     ["{cat} kategorisinde stoğu {stk} adetten fazla olan ürünler",
      "{cat} kategorisindeki ürünlerden stokta {stk} adetten fazla olanlar"],
     "SELECT p.name AS urun, p.stock_quantity AS stok FROM products p JOIN categories c ON c.category_id = p.category_id "
     "WHERE c.name = '{cat}' AND p.stock_quantity > {stk} ORDER BY stok DESC"),
    ("p_cat_active_count", "join", "easy", ["category"],
     ["{cat} kategorisinde satışta olan kaç ürün var?", "{cat} kategorisindeki aktif ürün sayısı"],
     "SELECT COUNT(*) AS urun_sayisi FROM products p JOIN categories c ON c.category_id = p.category_id "
     "WHERE c.name = '{cat}' AND p.is_active = 1"),
    ("p_cat_stock_sum", "group by", "easy", [],
     ["Kategori başına toplam stok adedi", "Her kategoride depoda toplam kaç ürün var?"],
     "SELECT c.name AS kategori, SUM(p.stock_quantity) AS toplam_stok FROM categories c "
     "JOIN products p ON p.category_id = c.category_id GROUP BY c.name ORDER BY toplam_stok DESC"),
    ("p_cost_above_avg", "iç içe sorgu", "medium", [],
     ["Maliyeti ortalama maliyetin üzerinde olan ürünler", "Birim maliyeti ortalamadan yüksek ürünler hangileri?"],
     "SELECT name AS urun, unit_cost AS maliyet FROM products WHERE unit_cost > (SELECT AVG(unit_cost) FROM products) "
     "ORDER BY maliyet DESC"),
    ("p_price_cost", "değer bağlama", "easy", ["product"],
     ["{product_gen} fiyatı ve maliyeti nedir?", "{product} ürününün liste fiyatı ve birim maliyeti"],
     "SELECT unit_price AS fiyat, unit_cost AS maliyet FROM products WHERE name = '{product}'"),
    ("p_category_of", "değer bağlama", "easy", ["product"],
     ["{product} hangi kategoride?", "{product} ürünü hangi kategoriye ait?"],
     "SELECT c.name AS kategori FROM products p JOIN categories c ON c.category_id = p.category_id "
     "WHERE p.name = '{product}'"),
    # ---------------------------------------------------------------- branches & employees
    ("e_branch_count", "join", "easy", ["branch"],
     ["{b_short} şubesinde kaç çalışan var?", "{b_short} şubesinin personel sayısı"],
     "SELECT COUNT(*) AS calisan_sayisi FROM employees e JOIN branches b ON b.branch_id = e.branch_id "
     "WHERE b.name = '{b_name}'"),
    ("e_branch_manager", "join", "easy", ["branch"],
     ["{b_short} şubesinin müdürü kim?", "{b_short} şubesini hangi müdür yönetiyor?"],
     "SELECT e.first_name AS ad, e.last_name AS soyad FROM employees e JOIN branches b ON b.branch_id = e.branch_id "
     "WHERE b.name = '{b_name}' AND e.role = 'Müdür'"),
    ("e_role_by_branch", "group by", "medium", ["role"],
     ["Şubelere göre {role_l} sayısı", "Her şubede kaç {role_l} çalışıyor?"],
     "SELECT b.name AS sube, COUNT(e.employee_id) AS calisan_sayisi FROM branches b LEFT JOIN employees e "
     "ON e.branch_id = b.branch_id AND e.role = '{role}' GROUP BY b.name ORDER BY b.name"),
    ("e_branch_salary", "aggregation", "medium", ["branch"],
     ["{b_short} şubesindeki çalışanların toplam aylık maaşı", "{b_short} şubesinin aylık maaş gideri ne kadar?"],
     "SELECT SUM(e.monthly_salary) AS toplam_maas FROM employees e JOIN branches b ON b.branch_id = e.branch_id "
     "WHERE b.name = '{b_name}'"),
    ("e_salary_gt", "filtre", "easy", ["salary"],
     ["Maaşı {sal} TL'nin üzerinde olan çalışanlar", "Aylık maaşı {sal} liradan fazla olan personel kimler?"],
     "SELECT first_name AS ad, last_name AS soyad, role AS gorev, monthly_salary AS maas FROM employees "
     "WHERE monthly_salary > {sal} ORDER BY maas DESC"),
    ("e_top_paid_role", "superlative", "medium", ["role"],
     ["En yüksek maaşlı {role_l} kim ve hangi şubede?", "En çok maaş alan {role_l} hangisi?"],
     "SELECT e.first_name AS ad, e.last_name AS soyad, b.name AS sube, e.monthly_salary AS maas FROM employees e "
     "JOIN branches b ON b.branch_id = e.branch_id WHERE e.role = '{role}' ORDER BY maas DESC LIMIT 1"),
    ("e_hired_year", "filtre", "easy", ["year_c"],
     ["{yc} yılında işe başlayan çalışanlar", "{yc_loc} işe giren personeli listele."],
     "SELECT first_name AS ad, last_name AS soyad, role AS gorev, hire_date AS ise_baslama FROM employees "
     "WHERE hire_date >= '{yc}-01-01' AND hire_date < '{yc_next}-01-01' ORDER BY ise_baslama"),
    ("b_city_count", "group by", "easy", [],
     ["Şehirlere göre şube sayısı", "Hangi ilde kaç şubemiz var?"],
     "SELECT city AS sehir, COUNT(*) AS sube_sayisi FROM branches GROUP BY city ORDER BY sube_sayisi DESC"),
    ("b_location", "değer bağlama", "easy", ["branch"],
     ["{b_short} şubesi hangi şehirde ve ilçede?", "{b_short} şubesinin il ve ilçesi nedir?"],
     "SELECT city AS sehir, district AS ilce FROM branches WHERE name = '{b_name}'"),
    ("e_avg_salary_branch", "group by", "medium", [],
     ["Her şubede çalışanların ortalama maaşı", "Şubelere göre ortalama personel maaşı"],
     "SELECT b.name AS sube, ROUND(AVG(e.monthly_salary), 2) AS ortalama_maas FROM employees e "
     "JOIN branches b ON b.branch_id = e.branch_id GROUP BY b.name ORDER BY ortalama_maas DESC"),
    # ---------------------------------------------------------------- customers
    ("c_city_tier", "filtre", "easy", ["ccity", "tier"],
     ["{ccity_loc} yaşayan {tier} üye sayısı", "{ccity_loc} kaç tane {tier} seviyesinde müşterimiz var?"],
     "SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE city = '{ccity}' AND loyalty_tier = '{tier}'"),
    ("c_city_tiers", "group by", "medium", ["ccity"],
     ["{ccity_loc} yaşayan müşterilerin sadakat seviyelerine göre dağılımı",
      "{ccity_loc} her sadakat seviyesinde kaç müşteri var?"],
     "SELECT loyalty_tier AS seviye, COUNT(*) AS musteri_sayisi FROM customers WHERE city = '{ccity}' "
     "GROUP BY loyalty_tier ORDER BY musteri_sayisi DESC"),
    ("c_tier_age", "sözlük", "medium", ["tier"],
     ["{tier} üyelerin yaş ortalaması", "{tier} seviyesindeki müşterilerin ortalama yaşı kaç?"],
     "SELECT ROUND(AVG({ref_year} - birth_year), 2) AS ortalama_yas FROM customers WHERE loyalty_tier = '{tier}'"),
    ("c_signup_year", "filtre", "easy", ["year_c"],
     ["{yc} yılında kaç müşteri sadakat programına katıldı?", "{yc_loc} kaç yeni üye kaydoldu?"],
     "SELECT COUNT(*) AS yeni_uye FROM customers WHERE signup_date >= '{yc}-01-01' AND signup_date < '{yc_next}-01-01'"),
    ("c_gender", "group by", "easy", [],
     ["Cinsiyete göre müşteri sayısı", "Kadın ve erkek müşteri sayıları"],
     "SELECT gender AS cinsiyet, COUNT(*) AS musteri_sayisi FROM customers GROUP BY gender"),
    ("c_signup_monthly", "zaman serisi", "medium", ["year_c"],
     ["{yc} yılında aylara göre yeni üye sayısı", "{yc_loc} her ay kaç müşteri kaydoldu?"],
     "SELECT strftime('%Y-%m', signup_date) AS ay, COUNT(*) AS yeni_uye FROM customers "
     "WHERE signup_date >= '{yc}-01-01' AND signup_date < '{yc_next}-01-01' GROUP BY ay ORDER BY ay"),
    ("c_birth_range", "filtre", "easy", ["birth"],
     ["{by1} ile {by2} yılları arasında doğmuş müşteri sayısı", "Doğum yılı {by1}-{by2} arasında olan kaç müşteri var?"],
     "SELECT COUNT(*) AS musteri_sayisi FROM customers WHERE birth_year BETWEEN {by1} AND {by2}"),
    # ---------------------------------------------------------------- orders: revenue, profit, basket
    ("o_year_channel_rev", "sözlük", "medium", ["year"],
     ["{year} yılında satış kanallarına göre ciro", "{year_loc} hangi kanaldan ne kadar ciro geldi?"],
     "SELECT o.channel AS kanal, ROUND(SUM(@REV), 2) AS ciro FROM @OJ WHERE o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY o.channel ORDER BY ciro DESC"),
    ("o_year_payment_rev", "sözlük", "medium", ["year"],
     ["{year} yılında ödeme yöntemlerine göre ciro", "{year_loc} hangi ödeme yöntemiyle ne kadar ciro elde ettik?"],
     "SELECT o.payment_method AS odeme_yontemi, ROUND(SUM(@REV), 2) AS ciro FROM @OJ WHERE o.status = 'Tamamlandı' "
     "AND @YEAR GROUP BY o.payment_method ORDER BY ciro DESC"),
    ("o_cat_year_rev", "sözlük", "medium", ["category", "year"],
     ["{cat} kategorisinin {year} cirosu", "{year_loc} {cat} kategorisinden ne kadar ciro elde ettik?"],
     "SELECT ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "JOIN categories c ON c.category_id = p.category_id WHERE c.name = '{cat}' AND o.status = 'Tamamlandı' AND @YEAR"),
    ("o_product_year_rev", "sözlük", "medium", ["product", "year"],
     ["{product_gen} {year} yılındaki cirosu", "{year_loc} {product} satışlarından ne kadar ciro elde ettik?"],
     "SELECT ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "WHERE p.name = '{product}' AND o.status = 'Tamamlandı' AND @YEAR"),
    ("o_branch_year_profit", "sözlük", "hard", ["branch", "year"],
     ["{b_short} şubesinin {year} brüt kârı", "{year_loc} {b_short} şubesi ne kadar kâr etti?"],
     "SELECT ROUND(SUM(@PROF), 2) AS brut_kar FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND @YEAR"),
    ("o_top_profit_products", "sözlük", "hard", ["year", "n"],
     ["{year} yılında en kârlı {n} ürün", "{year_loc} brüt kârı en yüksek {n} ürün hangileri?"],
     "SELECT p.name AS urun, ROUND(SUM(@PROF), 2) AS brut_kar FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY p.name ORDER BY brut_kar DESC LIMIT {n}"),
    ("o_branch_basket", "sözlük", "medium", ["branch"],
     ["{b_short} şubesinin ortalama sepet tutarı", "{b_short} şubesinde sipariş başına ortalama harcama ne kadar?"],
     "SELECT ROUND(SUM(@REV) / COUNT(DISTINCT o.order_id), 2) AS ortalama_sepet FROM @OJ "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı'"),
    ("o_channel_basket", "sözlük", "medium", ["year"],
     ["{year} yılında kanallara göre ortalama sepet tutarı", "{year_loc} her satış kanalında sepet ortalaması"],
     "SELECT o.channel AS kanal, ROUND(SUM(@REV) / COUNT(DISTINCT o.order_id), 2) AS ortalama_sepet FROM @OJ "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY o.channel ORDER BY ortalama_sepet DESC"),
    ("o_branch_month_rev_channel", "group by", "medium", ["branch", "month"],
     ["{b_short} şubesinin {month_name} {year} cirosu kanallara göre",
      "{month_name} {year} ayında {b_short} şubesinde hangi kanaldan ne kadar ciro geldi?"],
     "SELECT o.channel AS kanal, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND o.order_date >= '{m_start}' "
     "AND o.order_date < '{m_end}' GROUP BY o.channel ORDER BY ciro DESC"),
    ("o_year_discount_total", "aggregation", "medium", ["year"],
     ["{year} yılında verilen toplam indirim tutarı", "{year_loc} müşterilere toplam ne kadar indirim yapıldı?"],
     "SELECT ROUND(SUM(oi.quantity * oi.unit_price * oi.discount_rate), 2) AS toplam_indirim FROM @OJ "
     "WHERE o.status = 'Tamamlandı' AND @YEAR"),
    ("o_branch_items_per_order", "aggregation", "medium", ["branch"],
     ["{b_short} şubesinde bir siparişte ortalama kaç adet ürün satılıyor?",
      "{b_short} şubesinde siparişlerde ortalama kaç adet ürün var?"],
     "SELECT ROUND(1.0 * SUM(oi.quantity) / COUNT(DISTINCT o.order_id), 2) AS ortalama_adet FROM @OJ "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı'"),
    # ---------------------------------------------------------------- orders: counts, status, payment
    ("o_branch_month_count", "filtre", "medium", ["branch", "month"],
     ["{b_short} şubesinde {month_name} {year} ayında kaç sipariş tamamlandı?",
      "{month_name} {year} döneminde {b_short} şubesinin sipariş sayısı"],
     "SELECT COUNT(*) AS siparis_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND o.order_date >= '{m_start}' AND o.order_date < '{m_end}'"),
    ("o_cancel_by_branch_year", "group by", "medium", ["year"],
     ["{year} yılında şubelere göre iptal edilen sipariş sayısı", "{year_loc} hangi şubede kaç sipariş iptal edildi?"],
     "SELECT b.name AS sube, COUNT(*) AS iptal_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE o.status = 'İptal' AND @YEAR GROUP BY b.name ORDER BY iptal_sayisi DESC"),
    ("o_cancel_rate_branch", "aggregation", "medium", ["branch"],
     ["{b_short} şubesinde iptal oranı yüzde kaç?", "{b_short} şubesindeki siparişlerin yüzde kaçı iptal edildi?"],
     "SELECT ROUND(100.0 * SUM(CASE WHEN o.status = 'İptal' THEN 1 ELSE 0 END) / COUNT(*), 2) AS iptal_orani "
     "FROM orders o JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}'"),
    ("o_payment_share_year", "değer bağlama", "medium", ["payment", "year"],
     ["{year} yılında {payment} ile ödenen siparişlerin oranı yüzde kaç?",
      "{year_loc} siparişlerin yüzde kaçı {payment} ile ödendi?"],
     "SELECT ROUND(100.0 * SUM(CASE WHEN payment_method = '{payment}' THEN 1 ELSE 0 END) / COUNT(*), 2) AS oran "
     "FROM orders WHERE status = 'Tamamlandı' AND @YEARN"),
    ("o_branch_year_payment", "filtre", "medium", ["branch", "year", "payment"],
     ["{b_short} şubesinde {year} yılında {payment} ile ödenen sipariş sayısı",
      "{year_loc} {b_short} şubesinde kaç sipariş {payment} ile ödendi?"],
     "SELECT COUNT(*) AS siparis_sayisi FROM orders o JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name = '{b_name}' AND o.payment_method = '{payment}' AND o.status = 'Tamamlandı' AND @YEAR"),
    ("o_pay_channel_rev", "değer bağlama", "medium", ["payment", "channel"],
     ["{payment} ile ödenen {channel_q} siparişlerin toplam cirosu",
      "{channel_q} kanalında {payment} ile yapılan satışların cirosu"],
     "SELECT ROUND(SUM(@REV), 2) AS ciro FROM @OJ WHERE o.payment_method = '{payment}' AND o.channel = '{channel}' "
     "AND o.status = 'Tamamlandı'"),
    ("o_tier_year_spend", "değer bağlama", "medium", ["tier", "year"],
     ["{tier} üyelerin {year} yılındaki toplam harcaması",
      "{year_loc} {tier} seviyesindeki müşteriler toplam ne kadar harcadı?"],
     "SELECT ROUND(SUM(@REV), 2) AS harcama FROM @OJ JOIN customers cu ON cu.customer_id = o.customer_id "
     "WHERE cu.loyalty_tier = '{tier}' AND o.status = 'Tamamlandı' AND @YEAR"),
    ("o_city_branch_orders", "değer bağlama", "hard", ["ccity", "branch"],
     ["{ccity_loc} yaşayan müşteriler {b_short} şubesinden kaç sipariş verdi?",
      "{b_short} şubesine {ccity} müşterilerinden gelen sipariş sayısı"],
     "SELECT COUNT(*) AS siparis_sayisi FROM orders o JOIN customers cu ON cu.customer_id = o.customer_id "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE cu.city = '{ccity}' AND b.name = '{b_name}' "
     "AND o.status = 'Tamamlandı'"),
    ("o_tier_rev_year", "group by", "medium", ["year"],
     ["{year} yılında sadakat seviyelerine göre ciro", "{year_loc} hangi üyelik seviyesinden ne kadar ciro geldi?"],
     "SELECT cu.loyalty_tier AS seviye, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN customers cu "
     "ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY cu.loyalty_tier ORDER BY ciro DESC"),
    ("o_role_orders_year", "group by", "medium", ["year"],
     ["{year} yılında çalışan görevlerine göre alınan sipariş sayısı",
      "{year_loc} müdür, barista ve kasiyerler kaçar sipariş aldı?"],
     "SELECT e.role AS gorev, COUNT(*) AS siparis_sayisi FROM orders o JOIN employees e ON e.employee_id = o.employee_id "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY e.role ORDER BY siparis_sayisi DESC"),
    # ---------------------------------------------------------------- time series
    ("o_branch_monthly_rev", "zaman serisi", "medium", ["branch", "year"],
     ["{b_short} şubesinin {year} aylık cirosu", "{year_loc} {b_short} şubesinin aylara göre cirosu"],
     "SELECT strftime('%Y-%m', o.order_date) AS ay, ROUND(SUM(@REV), 2) AS ciro FROM @OJ "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY ay ORDER BY ay"),
    ("o_product_monthly_qty", "zaman serisi", "medium", ["product", "year"],
     ["{product_gen} {year} yılındaki aylık satış adedi", "{year_loc} {product} her ay kaç adet satıldı?"],
     "SELECT strftime('%Y-%m', o.order_date) AS ay, SUM(oi.quantity) AS adet FROM @OJ "
     "JOIN products p ON p.product_id = oi.product_id WHERE p.name = '{product}' AND o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY ay ORDER BY ay"),
    ("o_weekday_count", "zaman serisi", "medium", ["year"],
     ["{year} yılında haftanın günlerine göre sipariş sayısı", "{year_loc} haftanın hangi günü kaç sipariş geldi?"],
     "SELECT CASE strftime('%w', order_date) WHEN '1' THEN 'Pazartesi' WHEN '2' THEN 'Salı' WHEN '3' THEN 'Çarşamba' "
     "WHEN '4' THEN 'Perşembe' WHEN '5' THEN 'Cuma' WHEN '6' THEN 'Cumartesi' ELSE 'Pazar' END AS gun, "
     "COUNT(*) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' AND @YEARN "
     "GROUP BY strftime('%w', order_date) ORDER BY (CAST(strftime('%w', order_date) AS INTEGER) + 6) % 7"),
    ("o_branch_hourly", "zaman serisi", "medium", ["branch"],
     ["{b_short} şubesinde saatlere göre sipariş sayısı", "{b_short} şubesi günün hangi saatinde kaç sipariş alıyor?"],
     "SELECT strftime('%H', o.order_date) AS saat, COUNT(*) AS siparis_sayisi FROM orders o "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' "
     "GROUP BY saat ORDER BY saat"),
    ("w_monthly_change", "zaman serisi", "hard", ["year"],
     ["{year} yılında aylık ciro ve bir önceki aya göre değişim",
      "{year_loc} her ayın cirosu önceki aya göre ne kadar değişti?"],
     "WITH m AS (SELECT strftime('%Y-%m', o.order_date) AS ay, SUM(@REV) AS ciro FROM @OJ "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY ay) SELECT ay, ROUND(ciro, 2) AS ciro, "
     "ROUND(ciro - LAG(ciro) OVER (ORDER BY ay), 2) AS degisim FROM m ORDER BY ay"),
    # ---------------------------------------------------------------- superlatives
    ("o_top_branch_rev_year", "superlative", "medium", ["year"],
     ["{year} yılında en çok ciro yapan şube hangisi?", "{year_loc} cirosu en yüksek şube"],
     "SELECT b.name AS sube, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY b.name ORDER BY ciro DESC LIMIT 1"),
    ("o_bottom_branch_rev_year", "superlative", "medium", ["year"],
     ["{year} yılında en az ciro yapan şube hangisi?", "{year_loc} cirosu en düşük şube"],
     "SELECT b.name AS sube, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY b.name ORDER BY ciro ASC LIMIT 1"),
    ("o_city_top_products", "superlative", "hard", ["ccity", "n"],
     ["{ccity_loc} yaşayan müşterilerin en çok satın aldığı {n} ürün",
      "{ccity} müşterilerinin en çok aldığı {n} ürün hangileri?"],
     "SELECT p.name AS urun, SUM(oi.quantity) AS adet FROM @OJ JOIN customers cu ON cu.customer_id = o.customer_id "
     "JOIN products p ON p.product_id = oi.product_id WHERE cu.city = '{ccity}' AND o.status = 'Tamamlandı' "
     "GROUP BY p.name ORDER BY adet DESC LIMIT {n}"),
    ("o_branch_year_top_products", "superlative", "medium", ["branch", "year", "n"],
     ["{b_short} şubesinde {year} yılında en çok satılan {n} ürün", "{year_loc} {b_short} şubesinin en çok satan {n} ürünü"],
     "SELECT p.name AS urun, SUM(oi.quantity) AS adet FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY p.name ORDER BY adet DESC LIMIT {n}"),
    ("o_top_employees_year", "superlative", "medium", ["year", "n"],
     ["{year} yılında en çok sipariş alan {n} çalışan", "{year_loc} en fazla sipariş alan {n} personel kim?"],
     "SELECT e.first_name AS ad, e.last_name AS soyad, b.name AS sube, COUNT(*) AS siparis_sayisi FROM orders o "
     "JOIN employees e ON e.employee_id = o.employee_id JOIN branches b ON b.branch_id = e.branch_id "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY e.employee_id ORDER BY siparis_sayisi DESC LIMIT {n}"),
    ("o_branch_top_customers", "superlative", "hard", ["branch", "n"],
     ["{b_short} şubesinde en çok harcama yapan {n} müşteri",
      "{b_short} şubesinin harcamaya göre en değerli {n} müşterisi"],
     "SELECT cu.first_name AS ad, cu.last_name AS soyad, ROUND(SUM(@REV), 2) AS harcama FROM @OJ "
     "JOIN customers cu ON cu.customer_id = o.customer_id JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' GROUP BY cu.customer_id ORDER BY harcama DESC LIMIT {n}"),
    ("w_cat_top_product", "superlative", "hard", ["year"],
     ["{year} yılında her kategoride en çok satılan ürün", "{year_loc} her kategorinin en çok satan ürünü hangisi?"],
     "WITH s AS (SELECT p.category_id, p.product_id, SUM(oi.quantity) AS adet FROM @OJ "
     "JOIN products p ON p.product_id = oi.product_id WHERE o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY p.category_id, p.product_id), r AS (SELECT category_id, product_id, adet, "
     "RANK() OVER (PARTITION BY category_id ORDER BY adet DESC) AS rk FROM s) "
     "SELECT c.name AS kategori, p.name AS urun, r.adet AS adet FROM r JOIN categories c ON c.category_id = r.category_id "
     "JOIN products p ON p.product_id = r.product_id WHERE r.rk = 1 ORDER BY kategori"),
    ("w_city_top_customer", "superlative", "hard", [],
     ["Her şehirde en çok harcama yapan müşteri", "Şehirlere göre en çok harcayan müşteriler kimler?"],
     "WITH s AS (SELECT cu.customer_id, cu.city, SUM(@REV) AS harcama FROM @OJ JOIN customers cu "
     "ON cu.customer_id = o.customer_id WHERE o.status = 'Tamamlandı' GROUP BY cu.customer_id), "
     "r AS (SELECT customer_id, city, harcama, RANK() OVER (PARTITION BY city ORDER BY harcama DESC) AS rk FROM s) "
     "SELECT r.city AS sehir, cu.first_name AS ad, cu.last_name AS soyad, ROUND(r.harcama, 2) AS harcama FROM r "
     "JOIN customers cu ON cu.customer_id = r.customer_id WHERE r.rk = 1 ORDER BY sehir"),
    ("w_month_top_branch", "superlative", "hard", ["year"],
     ["{year} yılında her ay en çok ciro yapan şube", "{year_loc} ay ay cirosu en yüksek şubeler"],
     "WITH s AS (SELECT strftime('%Y-%m', o.order_date) AS ay, o.branch_id, SUM(@REV) AS ciro FROM @OJ "
     "WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY ay, o.branch_id), r AS (SELECT ay, branch_id, ciro, "
     "RANK() OVER (PARTITION BY ay ORDER BY ciro DESC) AS rk FROM s) SELECT r.ay AS ay, b.name AS sube, "
     "ROUND(r.ciro, 2) AS ciro FROM r JOIN branches b ON b.branch_id = r.branch_id WHERE r.rk = 1 ORDER BY ay"),
    # ---------------------------------------------------------------- comparisons & nested
    ("o_compare_branches", "karşılaştırma", "hard", ["bpair", "year"],
     ["{b_short} ve {b2_short} şubelerinin {year} cirosunu karşılaştır",
      "{year_loc} {b_short} {b_mi} daha çok ciro yaptı yoksa {b2_short} {b2_mi}?"],
     "SELECT b.name AS sube, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name IN ('{b_name}', '{b2_name}') AND o.status = 'Tamamlandı' AND @YEAR GROUP BY b.name ORDER BY ciro DESC"),
    ("o_weekend_vs_weekday", "karşılaştırma", "hard", ["year"],
     ["{year} yılında hafta içi ve hafta sonu sipariş sayılarını karşılaştır",
      "{year_loc} hafta sonu mu hafta içi mi daha çok sipariş geldi?"],
     "SELECT CASE WHEN strftime('%w', order_date) IN ('0', '6') THEN 'Hafta sonu' ELSE 'Hafta içi' END AS donem, "
     "COUNT(*) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' AND @YEARN GROUP BY donem"),
    ("o_month_compare_count", "karşılaştırma", "hard", ["month_cmp"],
     ["{month_name} 2025 ile {month_name} 2026 sipariş sayılarını karşılaştır",
      "{month_name} ayında 2025 ve 2026 yıllarında kaçar sipariş tamamlandı?"],
     "SELECT strftime('%Y', order_date) AS yil, COUNT(*) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' "
     "AND strftime('%m', order_date) = '{mm}' AND strftime('%Y', order_date) IN ('2025', '2026') GROUP BY yil ORDER BY yil"),
    ("o_above_avg_orders", "iç içe sorgu", "hard", ["year"],
     ["{year} yılında tutarı ortalama sipariş tutarının üzerinde olan kaç sipariş var?",
      "{year_loc} ortalamanın üzerinde harcama yapılan sipariş sayısı"],
     "WITH t AS (SELECT o.order_id, SUM(@REV) AS tutar FROM @OJ WHERE o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY o.order_id) SELECT COUNT(*) AS siparis_sayisi FROM t WHERE tutar > (SELECT AVG(tutar) FROM t)"),
    ("o_unsold_products", "iç içe sorgu", "hard", ["branch", "month"],
     ["{month_name} {year} ayında {b_short} şubesinde hiç satılmayan ürünler",
      "{b_short} şubesinde {month_name} {year} döneminde hiç satışı olmayan ürünler hangileri?"],
     "SELECT p.name AS urun FROM products p WHERE p.product_id NOT IN (SELECT oi.product_id FROM @OJ "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' "
     "AND o.order_date >= '{m_start}' AND o.order_date < '{m_end}')"),
    ("o_branches_above_avg_rev", "iç içe sorgu", "hard", ["year"],
     ["{year} yılında cirosu şube ortalamasının üzerinde olan şubeler",
      "{year_loc} ortalama şube cirosunu geçen şubeler hangileri?"],
     "WITH s AS (SELECT o.branch_id, SUM(@REV) AS ciro FROM @OJ WHERE o.status = 'Tamamlandı' AND @YEAR "
     "GROUP BY o.branch_id) SELECT b.name AS sube, ROUND(s.ciro, 2) AS ciro FROM s JOIN branches b "
     "ON b.branch_id = s.branch_id WHERE s.ciro > (SELECT AVG(ciro) FROM s) ORDER BY ciro DESC"),
    ("h_loyal_customers", "iç içe sorgu", "hard", ["year", "order_k"],
     ["{year} yılında {k} siparişten fazla veren müşteri sayısı",
      "{year_loc} {k} kereden fazla sipariş veren kaç müşteri var?"],
     "SELECT COUNT(*) AS musteri_sayisi FROM (SELECT customer_id FROM orders WHERE customer_id IS NOT NULL "
     "AND status = 'Tamamlandı' AND @YEARN GROUP BY customer_id HAVING COUNT(*) > {k})"),
    ("w_branch_share", "sözlük", "hard", ["year"],
     ["{year} yılında her şubenin toplam ciro içindeki payı (yüzde)", "{year_loc} şubelerin cirodaki yüzde payları"],
     "SELECT b.name AS sube, ROUND(100.0 * SUM(@REV) / SUM(SUM(@REV)) OVER (), 2) AS pay FROM @OJ "
     "JOIN branches b ON b.branch_id = o.branch_id WHERE o.status = 'Tamamlandı' AND @YEAR GROUP BY b.name ORDER BY pay DESC"),
    # ---------------------------------------------------------------- relative dates
    ("o_rel_top_products", "göreli tarih", "medium", ["rel", "n"],
     ["{Rel} en çok satılan {n} ürün", "{Rel} en çok satan {n} ürün hangileri?"],
     "SELECT p.name AS urun, SUM(oi.quantity) AS adet FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "WHERE o.status = 'Tamamlandı' AND o.order_date >= '{r_start}' AND o.order_date < '{r_end}' "
     "GROUP BY p.name ORDER BY adet DESC LIMIT {n}"),
    ("o_rel_channel_count", "göreli tarih", "medium", ["rel"],
     ["{Rel} satış kanallarına göre sipariş sayısı", "{Rel} hangi kanaldan kaç sipariş geldi?"],
     "SELECT channel AS kanal, COUNT(*) AS siparis_sayisi FROM orders WHERE status = 'Tamamlandı' "
     "AND order_date >= '{r_start}' AND order_date < '{r_end}' GROUP BY channel ORDER BY siparis_sayisi DESC"),
    ("o_rel_status", "göreli tarih", "medium", ["rel"],
     ["{Rel} iptal ve iade edilen sipariş sayıları", "{Rel} kaç sipariş iptal, kaç sipariş iade edildi?"],
     "SELECT status AS durum, COUNT(*) AS siparis_sayisi FROM orders WHERE status IN ('İptal', 'İade') "
     "AND order_date >= '{r_start}' AND order_date < '{r_end}' GROUP BY status"),
    ("o_rel_cat_rev", "göreli tarih", "medium", ["rel"],
     ["{Rel} kategorilere göre ciro", "{Rel} hangi kategoriden ne kadar ciro elde ettik?"],
     "SELECT c.name AS kategori, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN products p ON p.product_id = oi.product_id "
     "JOIN categories c ON c.category_id = p.category_id WHERE o.status = 'Tamamlandı' AND o.order_date >= '{r_start}' "
     "AND o.order_date < '{r_end}' GROUP BY c.name ORDER BY ciro DESC"),
    ("o_rel_branch_rank", "göreli tarih", "medium", ["rel"],
     ["{Rel} şubeleri ciroya göre sırala", "{Rel} şubelerin ciro sıralaması nasıl?"],
     "SELECT b.name AS sube, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE o.status = 'Tamamlandı' AND o.order_date >= '{r_start}' AND o.order_date < '{r_end}' "
     "GROUP BY b.name ORDER BY ciro DESC"),
    ("o_rel_branch_channel", "göreli tarih", "medium", ["rel", "branch"],
     ["{Rel} {b_short} şubesinin kanallara göre cirosu", "{b_short} şubesi {rel} hangi kanaldan ne kadar ciro yaptı?"],
     "SELECT o.channel AS kanal, ROUND(SUM(@REV), 2) AS ciro FROM @OJ JOIN branches b ON b.branch_id = o.branch_id "
     "WHERE b.name = '{b_name}' AND o.status = 'Tamamlandı' AND o.order_date >= '{r_start}' "
     "AND o.order_date < '{r_end}' GROUP BY o.channel ORDER BY ciro DESC"),
]

MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
VOWELS = "aeıioöuü"


def _last_vowel(word: str) -> str:
    return next((ch for ch in reversed(tr_lower(word)) if ch in VOWELS), "e")


def loc(word: str) -> str:
    """Locative suffix with vowel harmony and consonant hardening: Ankara'da, İzmir'de, 2025'te."""
    back = _last_vowel(word) in "aıou"
    hard = tr_lower(word)[-1] in "fstkçşhp"
    return f"{word}'{'t' if hard else 'd'}{'a' if back else 'e'}"


I4 = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "i": "i", "ö": "ü", "ü": "ü"}
# English names take the suffix by pronunciation, not spelling ("çizkeyk'in", "kold bru'nun")
GEN_BY_SOUND = {"Cheesecake": "Cheesecake'in", "Cold Brew": "Cold Brew'un", "Waffle": "Waffle'ın",
                "Vegan Wrap": "Vegan Wrap'in"}


def gen(word: str) -> str:
    """Genitive suffix: Latte'nin, Simit'in, Çay'ın."""
    if word in GEN_BY_SOUND:
        return GEN_BY_SOUND[word]
    n = "n" if tr_lower(word)[-1] in VOWELS else ""
    return f"{word}'{n}{I4[_last_vowel(word)]}n"


def mi(word: str) -> str:
    """Question particle with vowel harmony: Beşiktaş mı, Kadıköy mü, Şişli mi."""
    return "m" + I4[_last_vowel(word)]


YEAR_LOC = {2023: "2023'te", 2024: "2024'te", 2025: "2025'te", 2026: "2026'da"}


def fillers(con: sqlite3.Connection) -> dict[str, list[dict]]:
    ref = date.fromisoformat(settings.reference_date)
    nxt = ref + timedelta(days=1)
    first_this = ref.replace(day=1)
    first_prev = (first_this - timedelta(days=1)).replace(day=1)
    monday = ref - timedelta(days=ref.weekday())

    branches = [{"b_name": n, "b_short": n.replace(" Şubesi", ""), "b_opened": o}
                for n, o in con.execute("SELECT name, opened_date FROM branches ORDER BY branch_id")]
    products = [{"product": n, "product_gen": gen(n)}
                for (n,) in con.execute("SELECT name FROM products ORDER BY product_id") if n[-1].isalpha()]
    months = []
    d = date(2025, 1, 1)
    while d <= ref:
        end = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
        months.append({"month_name": MONTHS[d.month - 1], "year": d.year, "m_start": d.isoformat(),
                       "m_end": min(end, nxt).isoformat()})
        d = end
    rels = [("bu ay", first_this, nxt), ("geçen ay", first_prev, first_this), ("bu yıl", date(ref.year, 1, 1), nxt),
            ("geçen yıl", date(ref.year - 1, 1, 1), date(ref.year, 1, 1)), ("bu hafta", monday, nxt),
            ("geçen hafta", monday - timedelta(days=7), monday), ("son 30 günde", ref - timedelta(days=29), nxt),
            ("son 7 günde", ref - timedelta(days=6), nxt)]
    return {
        "branch": branches,
        "bpair": [{"b_name": a["b_name"], "b_short": a["b_short"], "b_mi": mi(a["b_short"]),
                   "b2_name": b["b_name"], "b2_short": b["b_short"], "b2_mi": mi(b["b_short"])}
                  for a, b in itertools.combinations(branches, 2)],
        "year": [{"year": y, "year_next": y + 1, "year_loc": YEAR_LOC[y]} for y in (2025, 2026)],
        "year_c": [{"yc": y, "yc_next": y + 1, "yc_loc": YEAR_LOC[y]} for y in (2023, 2024, 2025, 2026)],
        "month": months,
        "month_cmp": [{"month_name": MONTHS[m - 1], "mm": f"{m:02d}"} for m in range(1, ref.month + 1)],
        "product": products,
        "category": [{"cat": n} for (n,) in con.execute("SELECT name FROM categories ORDER BY category_id")],
        "payment": [{"payment": p} for p in ("Kredi Kartı", "Nakit", "Mobil Ödeme")],
        "channel": [{"channel": c, "channel_q": q} for c, q in
                    (("Mağaza", "mağaza"), ("Online", "online"), ("Paket Servis", "paket servis"))],
        "tier": [{"tier": t} for t in ("Standart", "Gümüş", "Altın")],
        "role": [{"role": r, "role_l": tr_lower(r)} for r in ("Müdür", "Barista", "Kasiyer")],
        "ccity": [{"ccity": c, "ccity_loc": loc(c)}
                  for (c,) in con.execute("SELECT DISTINCT city FROM customers ORDER BY city")],
        "n": [{"n": n} for n in (3, 5, 10)],
        "rel": [{"rel": r, "Rel": r[0].upper() + r[1:], "r_start": s.isoformat(), "r_end": e.isoformat()}
                for r, s, e in rels],
        "price_range": [{"lo": lo, "hi": hi} for lo, hi in ((30, 80), (50, 100), (80, 130), (100, 150), (120, 170))],
        "price_lt": [{"plt": p} for p in (40, 60, 100, 120)],
        "salary": [{"sal": s} for s in (40000, 45000, 80000, 90000)],
        "stock": [{"stk": s} for s in (100, 200, 300)],
        "order_k": [{"k": k} for k in (5, 10, 20, 30)],
        "birth": [{"by1": a, "by2": b} for a, b in ((1960, 1969), (1970, 1979), (1980, 1989), (1990, 1999), (2000, 2007))],
    }


def expand_sql(sql: str) -> str:
    return (sql.replace("@REV", REV).replace("@PROF", PROF).replace("@OJ", OJ)
            .replace("@YEARN", YEAR_NO_ALIAS).replace("@YEAR", YEAR))


def combos(slots: list[str], fill: dict[str, list[dict]]) -> list[dict]:
    out = []
    for parts in itertools.product(*(fill[s] for s in slots)):
        v: dict = {}
        for p in parts:
            v.update(p)
        # a branch cannot be asked about a month before it opened
        if "b_opened" in v and "m_start" in v and v["m_end"] <= v["b_opened"]:
            continue
        out.append(v)
    return out


# ---------------------------------------------------------------- augmentation
def no_diacritics(q: str, rng: random.Random) -> str:
    s = fold(q)
    return s.replace("'", "") if rng.random() < 0.6 else s


def typo(q: str, v: dict, rng: random.Random) -> str | None:
    """One edit (drop or swap a letter) inside a value word, e.g. 'Kadıköy' -> 'Kadköy'."""
    words = [w for key in ("b_short", "product", "ccity", "cat") if key in v
             for w in str(v[key]).split() if len(w) >= 5 and w in q]
    if not words:
        return None
    w = rng.choice(words)
    i = rng.randint(1, len(w) - 2)
    bad = w[:i] + w[i + 1:] if rng.random() < 0.5 else w[:i] + w[i + 1] + w[i] + w[i + 2:]
    return q.replace(w, bad, 1) if bad != w else None


# ---------------------------------------------------------------- checks
def stems(q: str) -> set[str]:
    return {stem(t) for t in tokens(q) if len(t) > 2}


def sql_shape(sql: str) -> list[str]:
    # the long glossary formulas would make every revenue/profit query look alike: collapse them to one token
    s = sql.replace(PROF, "PROF_EXPR").replace(REV, "REV_EXPR")
    s = re.sub(r"'(?:[^']|'')*'", "?", s.lower())
    s = re.sub(r"\b\d+(?:\.\d+)?\b", "?", s)
    s = re.sub(r"\bas\s+\w+", "", s)
    return re.findall(r"\w+|[^\w\s]", s)


def jaccard(a: set, b: set) -> float:
    return len(a & b) / (len(a | b) or 1)


def tie_at_cutoff(con: sqlite3.Connection, sql: str) -> bool:
    """For '... ORDER BY <alias> ... LIMIT k': True if row k and row k+1 have the same ordering value."""
    m = re.search(r"ORDER BY (\w+)(?: (?:ASC|DESC))? LIMIT (\d+)$", sql)
    if not m:
        return False
    col, k = m.group(1), int(m.group(2))
    cur = con.execute(sql[: m.start(2)] + str(k + 1))
    names = [d[0] for d in cur.description]
    rows = cur.fetchall()
    if col not in names or len(rows) <= k:
        return False
    i = names.index(col)
    return rows[k - 1][i] == rows[k][i]


def to_chat(question: str, sql: str) -> tuple[dict, list[str]]:
    """Exactly the prompt the TurkishQL pipeline builds at inference time (pipeline._run_turkishql).
    Also returns the tables the SQL uses that schema linking left out of the prompt: training on those
    would teach the model to use tables it was never shown."""
    lk = link(question)
    schema_tables = None if lk.fallback_full_schema else lk.tables
    examples = prompts.select_examples(question, schema_tables, settings.few_shot_k)
    messages = prompts.turkishql_messages(question, lk, examples, schema_tables)
    tree = sqlglot.parse_one(sql, read="sqlite")
    ctes = {c.alias for c in tree.find_all(exp.CTE)}
    used = {t.name for t in tree.find_all(exp.Table)} - ctes
    missing = sorted(used - set(schema_tables)) if schema_tables else []
    return {"messages": messages + [{"role": "assistant", "content": f"```sql\n{sql}\n```"}]}, missing


def main() -> None:
    rng = random.Random(RNG_SEED)
    seed.build()
    con = sqlite3.connect(settings.db_path)
    fill = fillers(con)
    ref_year = date.fromisoformat(settings.reference_date).year

    test = [json.loads(l) for l in (ROOT / "data" / "test_set.jsonl").read_text("utf-8").splitlines() if l.strip()]
    test_stems = [(t["id"], stems(t["question"])) for t in test]
    test_shapes = [(t["id"], sql_shape(t["gold_sql"])) for t in test]

    stats: dict[str, Counter] = defaultdict(Counter)
    leak_examples: list[str] = []
    schema_gaps: list[str] = []
    kept: list[dict] = []
    seen_q: set[str] = set()
    shape_cache: dict[str, str | None] = {}

    for tid, cat, diff, slots, phrasings, sql_t in TEMPLATES:
        sql_t = expand_sql(sql_t)
        cands = [(v, p) for v in combos(slots, fill) for p in phrasings]
        rng.shuffle(cands)
        for v, phrasing in cands[:MAX_PER_TEMPLATE]:
            v = {**v, "ref_year": ref_year}
            q, sql = phrasing.format(**v), sql_t.format(**v)
            variants = [(q, "orijinal")]
            if rng.random() < P_NO_DIACRITICS:
                variants.append((no_diacritics(q, rng), "türkçe karakter yok"))
            if rng.random() < P_TYPO and (tq := typo(q, v, rng)):
                variants.append((tq, "yazım hatası"))

            stats[tid]["üretilen"] += 1
            if not validate(sql).ok:
                stats[tid]["validator"] += 1
                continue
            res = execute(sql)
            if not res.ok:
                stats[tid]["hata"] += 1
                continue
            if not res.rows or all(x is None for r in res.rows for x in r):
                stats[tid]["boş sonuç"] += 1
                continue
            if tie_at_cutoff(con, sql):
                stats[tid]["eşitlik (top-N)"] += 1
                continue
            if sql_t not in shape_cache:  # the SQL shape is the same for every fill of a template
                shape = sql_shape(sql)
                shape_cache[sql_t] = next((i for i, g in test_shapes
                                           if difflib.SequenceMatcher(None, shape, g).ratio() >= LEAK_SQL_SIMILARITY),
                                          None)
            if shape_cache[sql_t]:
                stats[tid][f"sızıntı: SQL ({shape_cache[sql_t]})"] += 1
                continue
            for qv, aug in variants:
                key = qv.strip()
                if key in seen_q:
                    continue
                close = next((i for i, s in test_stems if jaccard(stems(qv), s) >= LEAK_QUESTION_JACCARD), None)
                if close:
                    stats[tid]["sızıntı: soru"] += 1
                    if len(leak_examples) < 15:
                        leak_examples.append(f"- `{qv}` ≈ {close}")
                    continue
                seen_q.add(key)
                chat, missing = to_chat(qv, sql)
                if missing:
                    stats[tid]["şemada eksik tablo"] += 1
                    if len(schema_gaps) < 15:
                        schema_gaps.append(f"- `{qv}` → prompt'ta yok: {', '.join(missing)}")
                    continue
                stats[tid]["kalan"] += 1
                kept.append({"question": qv, "sql": sql, "template": tid, "category": cat, "difficulty": diff,
                             "augmentation": aug, "rows": len(res.rows), "_chat": chat})

    rng.shuffle(kept)
    n_val = max(1, int(len(kept) * VAL_SHARE))
    for i, ex in enumerate(kept):
        ex["split"] = "val" if i < n_val else "train"

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "train.jsonl").open("w", encoding="utf-8") as tr, \
            (OUT_DIR / "val.jsonl").open("w", encoding="utf-8") as va, \
            (OUT_DIR / "pairs.jsonl").open("w", encoding="utf-8") as pa:
        for ex in kept:
            chat = ex.pop("_chat")
            (va if ex["split"] == "val" else tr).write(json.dumps(chat, ensure_ascii=False) + "\n")
            pa.write(json.dumps(ex, ensure_ascii=False) + "\n")

    write_report(kept, stats, leak_examples, schema_gaps)
    print(f"{len(kept)} pairs -> {OUT_DIR} (train {len(kept) - n_val}, val {n_val}); see report.md")


def write_report(kept: list[dict], stats: dict[str, Counter], leak_examples: list[str],
                 schema_gaps: list[str]) -> None:
    def table(counter: Counter, title: str) -> list[str]:
        lines = [f"| {title} | Örnek |", "|---|---|"]
        lines += [f"| {k} | {v} |" for k, v in counter.most_common()]
        return lines

    filters = sorted({k for c in stats.values() for k in c if k not in ("üretilen", "kalan")})
    head = ["Şablon", "Üretilen", *filters, "Kalan (varyantlarla)"]
    rows = [f"| {tid} | {c['üretilen']} | " + " | ".join(str(c.get(f, 0)) for f in filters) + f" | {c['kalan']} |"
            for tid, c in stats.items()]
    lines = [
        "# Eğitim veri seti raporu", "",
        f"- Toplam çift: **{len(kept)}** (train {sum(e['split'] == 'train' for e in kept)}, "
        f"val {sum(e['split'] == 'val' for e in kept)})",
        f"- Şablon sayısı: {len(TEMPLATES)}, şablon başına en fazla {MAX_PER_TEMPLATE} doldurma",
        f"- Sızıntı eşikleri: soru kök Jaccard ≥ {LEAK_QUESTION_JACCARD}, SQL şekil benzerliği ≥ {LEAK_SQL_SIMILARITY} "
        "(test setindeki herhangi bir soruya/gold sorguya karşı)", "",
        "## Kategori", *table(Counter(e["category"] for e in kept), "Kategori"), "",
        "## Zorluk", *table(Counter(e["difficulty"] for e in kept), "Zorluk"), "",
        "## Çeşitlendirme", *table(Counter(e["augmentation"] for e in kept), "Tür"), "",
        "## Şablon bazında filtreler", "| " + " | ".join(head) + " |", "|" + "---|" * len(head), *rows, "",
        "## Soru sızıntısıyla elenen örnekler (ilk 15)", *leak_examples, "",
        "## Linking'in tabloyu bulamadığı için elenen örnekler (ilk 15)",
        "Aynı sorular canlı sistemde de eksik şemayla modele gider: linking için iyileştirme listesi.",
        *schema_gaps, "",
    ]
    (OUT_DIR / "report.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
