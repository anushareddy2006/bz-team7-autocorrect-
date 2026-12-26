"""
Generates:
  1. data/catalog.json          — Realistic Amazon/Flipkart-style Indian e-commerce products
  2. data/dictionary.json       — 10,000-word general dictionary for live API statistics
  3. data/search_dictionary.json — Product-relevant subset used for live spelling suggestions
  4. benchmark/datasets/        — Shared deterministic 500k-word dictionary & 100-query test set
                                  used identically by BOTH benchmark.py and BenchmarkRunner.java
"""

from __future__ import annotations

import json
import os
import random
import re
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BENCH_DATA_DIR = ROOT / "benchmark" / "datasets"

SEED = 42

# Curated realistic Amazon / Flipkart catalog
CATALOG: List[Dict] = [
    # Smartphones
    {"id": "p001", "name": "Apple iPhone 15 128GB Black", "brand": "Apple", "category": "Mobiles", "price": 65999, "mrp": 79900, "rating": 4.6, "reviews": 18420, "tags": ["iphone", "apple", "smartphone", "mobile", "5g", "black"]},
    {"id": "p002", "name": "Samsung Galaxy S24 5G 256GB Marble Gray", "brand": "Samsung", "category": "Mobiles", "price": 74999, "mrp": 79999, "rating": 4.5, "reviews": 9210, "tags": ["samsung", "galaxy", "smartphone", "mobile", "android", "5g"]},
    {"id": "p003", "name": "OnePlus 12R 5G 16GB RAM Cool Blue", "brand": "OnePlus", "category": "Mobiles", "price": 42999, "mrp": 45999, "rating": 4.5, "reviews": 11500, "tags": ["oneplus", "smartphone", "mobile", "5g", "android", "gaming"]},
    {"id": "p004", "name": "Xiaomi Redmi Note 13 Pro 5G", "brand": "Xiaomi", "category": "Mobiles", "price": 23999, "mrp": 28999, "rating": 4.3, "reviews": 22300, "tags": ["xiaomi", "redmi", "smartphone", "mobile", "budget", "5g"]},
    {"id": "p005", "name": "Realme Narzo 70 Pro 5G Glass Green", "brand": "Realme", "category": "Mobiles", "price": 19999, "mrp": 24999, "rating": 4.2, "reviews": 6740, "tags": ["realme", "narzo", "smartphone", "mobile", "5g", "camera"]},
    {"id": "p006", "name": "Nothing Phone 2a 5G White 128GB", "brand": "Nothing", "category": "Mobiles", "price": 23999, "mrp": 25999, "rating": 4.4, "reviews": 8300, "tags": ["nothing", "phone", "smartphone", "5g", "minimal"]},
    {"id": "p007", "name": "Google Pixel 8a Obsidian 128GB", "brand": "Google", "category": "Mobiles", "price": 46999, "mrp": 52999, "rating": 4.5, "reviews": 4120, "tags": ["google", "pixel", "smartphone", "camera", "android", "ai"]},
    {"id": "p008", "name": "iQOO Neo 9 Pro Snapdragon 8 Gen 2", "brand": "iQOO", "category": "Mobiles", "price": 34999, "mrp": 39999, "rating": 4.5, "reviews": 5980, "tags": ["iqoo", "gaming", "smartphone", "snapdragon", "5g"]},
    {"id": "p009", "name": "Motorola Edge 50 Fusion 5G", "brand": "Motorola", "category": "Mobiles", "price": 22999, "mrp": 25999, "rating": 4.3, "reviews": 7450, "tags": ["motorola", "moto", "edge", "smartphone", "5g", "curved"]},
    {"id": "p010", "name": "Samsung Galaxy M35 5G 6000mAh", "brand": "Samsung", "category": "Mobiles", "price": 16999, "mrp": 24499, "rating": 4.2, "reviews": 13400, "tags": ["samsung", "galaxy", "battery", "smartphone", "budget"]},

    # Audio & Headphones
    {"id": "p011", "name": "Sony WH-1000XM5 Wireless Noise Cancelling Headphones", "brand": "Sony", "category": "Audio", "price": 26990, "mrp": 34990, "rating": 4.7, "reviews": 14200, "tags": ["sony", "wireless", "headphones", "bluetooth", "noise", "anc"]},
    {"id": "p012", "name": "boAt Rockerz 450 Bluetooth Headphones", "brand": "boAt", "category": "Audio", "price": 1399, "mrp": 3990, "rating": 4.1, "reviews": 98500, "tags": ["boat", "wireless", "headphones", "bluetooth", "bass", "budget"]},
    {"id": "p013", "name": "Apple AirPods Pro 2nd Gen USB-C", "brand": "Apple", "category": "Audio", "price": 20999, "mrp": 24900, "rating": 4.8, "reviews": 21300, "tags": ["apple", "airpods", "earbuds", "wireless", "bluetooth", "anc"]},
    {"id": "p014", "name": "JBL Flip 6 Portable Bluetooth Speaker", "brand": "JBL", "category": "Audio", "price": 9999, "mrp": 13999, "rating": 4.6, "reviews": 12400, "tags": ["jbl", "speaker", "bluetooth", "portable", "waterproof", "wireless"]},
    {"id": "p015", "name": "Sennheiser Accentum Wireless Headphones", "brand": "Sennheiser", "category": "Audio", "price": 11990, "mrp": 15990, "rating": 4.5, "reviews": 2840, "tags": ["sennheiser", "wireless", "headphones", "audiophile", "bluetooth"]},
    {"id": "p016", "name": "OnePlus Nord Buds 3 Pro Earbuds", "brand": "OnePlus", "category": "Audio", "price": 2999, "mrp": 3699, "rating": 4.3, "reviews": 16200, "tags": ["oneplus", "earbuds", "wireless", "bluetooth", "anc"]},
    {"id": "p017", "name": "Noise Buds VS104 Truly Wireless Earbuds", "brand": "Noise", "category": "Audio", "price": 1099, "mrp": 3499, "rating": 4.0, "reviews": 45100, "tags": ["noise", "earbuds", "wireless", "bluetooth", "budget"]},
    {"id": "p018", "name": "Bose QuietComfort Ultra Headphones", "brand": "Bose", "category": "Audio", "price": 32900, "mrp": 35900, "rating": 4.6, "reviews": 1820, "tags": ["bose", "wireless", "headphones", "anc", "bluetooth"]},

    # Laptops & Tablets
    {"id": "p019", "name": "Apple MacBook Air M2 13.6-inch 256GB", "brand": "Apple", "category": "Laptops", "price": 82990, "mrp": 99900, "rating": 4.8, "reviews": 15300, "tags": ["apple", "macbook", "laptop", "ultrabook", "student"]},
    {"id": "p020", "name": "HP Pavilion 15 Intel Core i5 13th Gen", "brand": "HP", "category": "Laptops", "price": 56990, "mrp": 72990, "rating": 4.3, "reviews": 7820, "tags": ["hp", "pavilion", "laptop", "intel", "office", "student"]},
    {"id": "p021", "name": "Dell Inspiron 14 AMD Ryzen 5 512GB SSD", "brand": "Dell", "category": "Laptops", "price": 47990, "mrp": 61990, "rating": 4.2, "reviews": 6340, "tags": ["dell", "inspiron", "laptop", "ryzen", "ssd", "student"]},
    {"id": "p022", "name": "Lenovo IdeaPad Slim 3 16GB RAM", "brand": "Lenovo", "category": "Laptops", "price": 44990, "mrp": 58990, "rating": 4.3, "reviews": 9100, "tags": ["lenovo", "ideapad", "laptop", "programming", "student"]},
    {"id": "p023", "name": "ASUS ROG Strix G16 Gaming Laptop RTX 4060", "brand": "ASUS", "category": "Laptops", "price": 119990, "mrp": 144990, "rating": 4.6, "reviews": 2410, "tags": ["asus", "rog", "gaming", "laptop", "nvidia", "graphics"]},
    {"id": "p024", "name": "Acer Aspire Lite Metal Body Laptop", "brand": "Acer", "category": "Laptops", "price": 34990, "mrp": 48990, "rating": 4.1, "reviews": 5210, "tags": ["acer", "aspire", "laptop", "budget", "office"]},
    {"id": "p025", "name": "Apple iPad 10th Gen Wi-Fi 64GB Blue", "brand": "Apple", "category": "Laptops", "price": 31900, "mrp": 39900, "rating": 4.7, "reviews": 11400, "tags": ["apple", "ipad", "tablet", "study", "stylus"]},
    {"id": "p026", "name": "Samsung Galaxy Tab S9 FE 128GB", "brand": "Samsung", "category": "Laptops", "price": 32999, "mrp": 44999, "rating": 4.5, "reviews": 3890, "tags": ["samsung", "galaxy", "tablet", "spen", "android"]},

    # Accessories & Peripherals
    {"id": "p027", "name": "Logitech MX Master 3S Wireless Mouse", "brand": "Logitech", "category": "Accessories", "price": 8495, "mrp": 10995, "rating": 4.8, "reviews": 8720, "tags": ["logitech", "mouse", "wireless", "ergonomic", "bluetooth"]},
    {"id": "p028", "name": "Keychron K2 Mechanical Keyboard Bluetooth", "brand": "Keychron", "category": "Accessories", "price": 8299, "mrp": 9999, "rating": 4.7, "reviews": 3120, "tags": ["keychron", "mechanical", "keyboard", "bluetooth", "wireless", "coding"]},
    {"id": "p029", "name": "Logitech G102 Lightsync Gaming Mouse", "brand": "Logitech", "category": "Accessories", "price": 1495, "mrp": 2195, "rating": 4.5, "reviews": 41200, "tags": ["logitech", "gaming", "mouse", "wired", "rgb"]},
    {"id": "p030", "name": "SanDisk Extreme 1TB Portable SSD", "brand": "SanDisk", "category": "Accessories", "price": 9299, "mrp": 14500, "rating": 4.6, "reviews": 12450, "tags": ["sandisk", "ssd", "storage", "portable", "external", "backup"]},
    {"id": "p031", "name": "Anker 65W GaN Fast USB-C Charger", "brand": "Anker", "category": "Accessories", "price": 2999, "mrp": 4499, "rating": 4.6, "reviews": 5640, "tags": ["anker", "charger", "fast", "adapter", "laptop", "mobile"]},
    {"id": "p032", "name": "Mi 20000mAh Power Bank 33W Fast Charging", "brand": "Xiaomi", "category": "Accessories", "price": 2199, "mrp": 3199, "rating": 4.4, "reviews": 67800, "tags": ["xiaomi", "mi", "powerbank", "battery", "charger", "portable"]},
    {"id": "p033", "name": "Amazon Basics Laptop Stand Aluminum", "brand": "Amazon", "category": "Accessories", "price": 899, "mrp": 1999, "rating": 4.3, "reviews": 19400, "tags": ["amazon", "laptop", "stand", "aluminum", "ergonomic", "desk"]},
    {"id": "p034", "name": "Samsung T7 Shield 2TB External SSD", "brand": "Samsung", "category": "Accessories", "price": 16499, "mrp": 23999, "rating": 4.7, "reviews": 6430, "tags": ["samsung", "ssd", "external", "storage", "backup"]},

    # Smartwatches
    {"id": "p035", "name": "Apple Watch Series 9 GPS 45mm", "brand": "Apple", "category": "Watches", "price": 39999, "mrp": 44900, "rating": 4.7, "reviews": 5210, "tags": ["apple", "watch", "smartwatch", "fitness", "gps"]},
    {"id": "p036", "name": "Noise ColorFit Pro 5 Smartwatch", "brand": "Noise", "category": "Watches", "price": 3499, "mrp": 7999, "rating": 4.2, "reviews": 32100, "tags": ["noise", "smartwatch", "watch", "fitness", "amoled"]},
    {"id": "p037", "name": "Fire-Boltt Ninja Call Pro Plus Smartwatch", "brand": "Fire-Boltt", "category": "Watches", "price": 1499, "mrp": 19999, "rating": 4.1, "reviews": 74500, "tags": ["fireboltt", "smartwatch", "watch", "calling", "budget"]},
    {"id": "p038", "name": "Samsung Galaxy Watch 6 Classic Bluetooth", "brand": "Samsung", "category": "Watches", "price": 24999, "mrp": 36999, "rating": 4.5, "reviews": 3180, "tags": ["samsung", "galaxy", "smartwatch", "watch", "fitness"]},
    {"id": "p039", "name": "Casio G-Shock Digital Men Watch", "brand": "Casio", "category": "Watches", "price": 7495, "mrp": 8995, "rating": 4.7, "reviews": 9430, "tags": ["casio", "gshock", "watch", "digital", "waterproof"]},
    {"id": "p040", "name": "Titan Neo Analog Leather Strap Watch", "brand": "Titan", "category": "Watches", "price": 4995, "mrp": 5995, "rating": 4.5, "reviews": 11200, "tags": ["titan", "watch", "analog", "leather", "formal"]},

    # Home Appliances
    {"id": "p041", "name": "LG 242L 3 Star Frost-Free Refrigerator", "brand": "LG", "category": "Appliances", "price": 25990, "mrp": 37099, "rating": 4.4, "reviews": 14200, "tags": ["lg", "refrigerator", "fridge", "inverter", "kitchen"]},
    {"id": "p042", "name": "Samsung 7 kg Fully Automatic Washing Machine", "brand": "Samsung", "category": "Appliances", "price": 17990, "mrp": 22500, "rating": 4.4, "reviews": 19800, "tags": ["samsung", "washing", "machine", "laundry", "appliance"]},
    {"id": "p043", "name": "Philips Digital Air Fryer 4.1L", "brand": "Philips", "category": "Appliances", "price": 7499, "mrp": 11995, "rating": 4.5, "reviews": 28400, "tags": ["philips", "air", "fryer", "kitchen", "healthy", "cooking"]},
    {"id": "p044", "name": "Prestige Electric Kettle 1.5 Litre", "brand": "Prestige", "category": "Appliances", "price": 749, "mrp": 1245, "rating": 4.2, "reviews": 82300, "tags": ["prestige", "electric", "kettle", "kitchen", "hostel", "tea"]},
    {"id": "p045", "name": "Whirlpool 20L Solo Microwave Oven", "brand": "Whirlpool", "category": "Appliances", "price": 6290, "mrp": 8900, "rating": 4.3, "reviews": 7410, "tags": ["whirlpool", "microwave", "oven", "kitchen", "cooking"]},
    {"id": "p046", "name": "Dyson V12 Detect Slim Cordless Vacuum", "brand": "Dyson", "category": "Appliances", "price": 47900, "mrp": 55900, "rating": 4.7, "reviews": 1950, "tags": ["dyson", "vacuum", "cleaner", "cordless", "home"]},

    # Fashion & Footwear
    {"id": "p047", "name": "Nike Revolution 7 Running Shoes", "brand": "Nike", "category": "Fashion", "price": 3295, "mrp": 3695, "rating": 4.4, "reviews": 13400, "tags": ["nike", "running", "shoes", "sports", "sneakers"]},
    {"id": "p048", "name": "Adidas Ultrabounce Men Sports Shoes", "brand": "Adidas", "category": "Fashion", "price": 4599, "mrp": 6999, "rating": 4.3, "reviews": 7820, "tags": ["adidas", "shoes", "running", "sports", "sneakers"]},
    {"id": "p049", "name": "Puma Smashic Casual Sneakers White", "brand": "Puma", "category": "Fashion", "price": 1999, "mrp": 4499, "rating": 4.2, "reviews": 22900, "tags": ["puma", "sneakers", "shoes", "white", "casual"]},
    {"id": "p050", "name": "American Tourister 32L Laptop Backpack", "brand": "American Tourister", "category": "Fashion", "price": 1499, "mrp": 2800, "rating": 4.3, "reviews": 51200, "tags": ["backpack", "bag", "laptop", "travel", "college", "tourister"]},
    {"id": "p051", "name": "Wildcraft Hypagrip Water-Resistant Backpack", "brand": "Wildcraft", "category": "Fashion", "price": 1699, "mrp": 3199, "rating": 4.3, "reviews": 19400, "tags": ["wildcraft", "backpack", "bag", "travel", "waterproof"]},
    {"id": "p052", "name": "Levi's Men 511 Slim Fit Jeans", "brand": "Levi's", "category": "Fashion", "price": 2399, "mrp": 3599, "rating": 4.3, "reviews": 16500, "tags": ["levis", "jeans", "denim", "fashion", "slim", "men"]},

    # Books & Smart Devices
    {"id": "p053", "name": "Amazon Kindle Paperwhite 11th Gen 16GB", "brand": "Amazon", "category": "Books & Smart", "price": 13999, "mrp": 14999, "rating": 4.7, "reviews": 24100, "tags": ["amazon", "kindle", "ebook", "reader", "books", "paperwhite"]},
    {"id": "p054", "name": "Amazon Echo Dot 5th Gen Smart Speaker", "brand": "Amazon", "category": "Books & Smart", "price": 4499, "mrp": 5499, "rating": 4.5, "reviews": 38900, "tags": ["amazon", "echo", "alexa", "speaker", "smart", "bluetooth"]},
    {"id": "p055", "name": "Flipkart SmartBuy Tempered Glass Kit", "brand": "Flipkart", "category": "Books & Smart", "price": 299, "mrp": 999, "rating": 4.1, "reviews": 14200, "tags": ["flipkart", "smartbuy", "screen", "protector", "tempered", "glass"]},
    {"id": "p056", "name": "Introduction to Algorithms (CLRS) 4th Edition", "brand": "MIT Press", "category": "Books & Smart", "price": 4899, "mrp": 6999, "rating": 4.8, "reviews": 5320, "tags": ["algorithms", "clrs", "book", "programming", "interview", "dsa"]},
    {"id": "p057", "name": "Cracking the Coding Interview 6th Edition", "brand": "CareerCup", "category": "Books & Smart", "price": 599, "mrp": 999, "rating": 4.7, "reviews": 28900, "tags": ["coding", "interview", "book", "placement", "algorithms", "programming"]},
    {"id": "p058", "name": "Atomic Habits by James Clear Paperback", "brand": "Penguin", "category": "Books & Smart", "price": 499, "mrp": 799, "rating": 4.8, "reviews": 89100, "tags": ["atomic", "habits", "book", "selfhelp", "productivity"]},
    {"id": "p059", "name": "Sony PlayStation 5 Slim Console 1TB", "brand": "Sony", "category": "Books & Smart", "price": 49990, "mrp": 54990, "rating": 4.8, "reviews": 7420, "tags": ["sony", "playstation", "ps5", "console", "gaming"]},
    {"id": "p060", "name": "Flipkart Gift Card Digital Voucher", "brand": "Flipkart", "category": "Books & Smart", "price": 1000, "mrp": 1000, "rating": 4.6, "reviews": 32100, "tags": ["flipkart", "gift", "card", "voucher", "digital"]},
]

# Additional demo listings. Prices, ratings, and review counts are illustrative.
EXTRA_PRODUCT_ROWS: List[Tuple[str, str, str, int, int, List[str]]] = [
    ("Samsung Galaxy A55 5G 256GB", "Samsung", "Mobiles", 39999, 44999, ["samsung", "galaxy", "smartphone", "mobile", "5g", "amoled"]),
    ("OnePlus Nord CE4 5G 8GB 128GB", "OnePlus", "Mobiles", 24999, 27999, ["oneplus", "nord", "smartphone", "mobile", "5g", "fast"]),
    ("Google Pixel 8 128GB Obsidian", "Google", "Mobiles", 56999, 75999, ["google", "pixel", "smartphone", "mobile", "camera", "android"]),
    ("Xiaomi Redmi Note 13 Pro Plus 5G", "Xiaomi", "Mobiles", 31999, 35999, ["xiaomi", "redmi", "note", "smartphone", "mobile", "5g"]),
    ("Motorola Edge 50 Pro 5G", "Motorola", "Mobiles", 31999, 35999, ["motorola", "edge", "smartphone", "mobile", "5g", "camera"]),
    ("Realme 12 Pro Plus 5G 256GB", "Realme", "Mobiles", 29999, 33999, ["realme", "smartphone", "mobile", "5g", "camera"]),
    ("Vivo V30 5G 256GB", "Vivo", "Mobiles", 33999, 36999, ["vivo", "smartphone", "mobile", "5g", "camera", "amoled"]),
    ("Oppo Reno 11 Pro 5G", "Oppo", "Mobiles", 37999, 41999, ["oppo", "reno", "smartphone", "mobile", "5g", "portrait"]),
    ("Poco X6 Pro 5G 256GB", "Poco", "Mobiles", 26999, 29999, ["poco", "smartphone", "mobile", "5g", "gaming"]),
    ("Apple iPhone 15 Plus 128GB", "Apple", "Mobiles", 79900, 89900, ["apple", "iphone", "smartphone", "mobile", "camera"]),

    ("Sony WF C700N Noise Cancelling Earbuds", "Sony", "Audio", 7990, 9990, ["sony", "wireless", "earbuds", "bluetooth", "noise", "cancelling"]),
    ("JBL Tune 770NC Wireless Headphones", "JBL", "Audio", 6999, 9999, ["jbl", "wireless", "headphones", "bluetooth", "noise", "cancelling"]),
    ("boAt Airdopes 161 Bluetooth Earbuds", "boAt", "Audio", 1099, 2490, ["boat", "airdopes", "wireless", "earbuds", "bluetooth", "budget"]),
    ("Sennheiser HD 450BT Wireless Headphones", "Sennheiser", "Audio", 8990, 14990, ["sennheiser", "wireless", "headphones", "bluetooth", "noise"]),
    ("Bose SoundLink Flex Bluetooth Speaker", "Bose", "Audio", 14900, 17900, ["bose", "soundlink", "speaker", "bluetooth", "portable", "waterproof"]),
    ("Marshall Emberton II Portable Speaker", "Marshall", "Audio", 14999, 17999, ["marshall", "emberton", "speaker", "bluetooth", "portable"]),
    ("Realme Buds Air 5 Pro Wireless Earbuds", "Realme", "Audio", 4499, 5999, ["realme", "buds", "wireless", "earbuds", "bluetooth", "noise"]),
    ("Nothing Ear 2 Wireless Earbuds", "Nothing", "Audio", 9999, 11999, ["nothing", "ear", "wireless", "earbuds", "bluetooth", "noise"]),
    ("Samsung Galaxy Buds FE Wireless Earbuds", "Samsung", "Audio", 6999, 9999, ["samsung", "galaxy", "buds", "wireless", "earbuds", "bluetooth"]),
    ("JBL Go 3 Portable Bluetooth Speaker", "JBL", "Audio", 2699, 3999, ["jbl", "speaker", "portable", "bluetooth", "waterproof"]),

    ("Lenovo LOQ 15 Gaming Laptop RTX 4050", "Lenovo", "Laptops", 79990, 94990, ["lenovo", "laptop", "gaming", "graphics", "student"]),
    ("HP Victus 15 Ryzen 5 Gaming Laptop", "HP", "Laptops", 64990, 79990, ["hp", "victus", "laptop", "gaming", "ryzen"]),
    ("Acer Nitro V 15 Gaming Laptop RTX 4050", "Acer", "Laptops", 74990, 89990, ["acer", "nitro", "laptop", "gaming", "graphics"]),
    ("ASUS Vivobook 16X OLED Laptop", "ASUS", "Laptops", 64990, 79990, ["asus", "vivobook", "laptop", "oled", "student"]),
    ("Dell XPS 13 Plus Laptop", "Dell", "Laptops", 139990, 159990, ["dell", "xps", "laptop", "ultrabook", "office"]),
    ("MSI Thin GF63 Gaming Laptop", "MSI", "Laptops", 59990, 74990, ["msi", "laptop", "gaming", "graphics", "student"]),
    ("Lenovo ThinkPad E14 Gen 5 Laptop", "Lenovo", "Laptops", 69990, 84990, ["lenovo", "thinkpad", "laptop", "office", "business"]),
    ("HP Envy x360 14 Touchscreen Laptop", "HP", "Laptops", 84990, 99990, ["hp", "envy", "laptop", "touchscreen", "office"]),
    ("Acer Swift Go 14 OLED Laptop", "Acer", "Laptops", 74990, 89990, ["acer", "swift", "laptop", "oled", "ultrabook"]),
    ("Samsung Galaxy Book4 15 Laptop", "Samsung", "Laptops", 69990, 84990, ["samsung", "galaxy", "laptop", "office", "student"]),

    ("Logitech K380 Multi Device Bluetooth Keyboard", "Logitech", "Accessories", 2995, 3995, ["logitech", "keyboard", "bluetooth", "wireless", "typing"]),
    ("Razer DeathAdder Essential Gaming Mouse", "Razer", "Accessories", 1499, 2499, ["razer", "mouse", "gaming", "wired", "ergonomic"]),
    ("TP Link Archer AX55 WiFi 6 Router", "TP-Link", "Accessories", 6999, 9999, ["tplink", "router", "wifi", "network", "wireless"]),
    ("Samsung 990 EVO 1TB Internal SSD", "Samsung", "Accessories", 10999, 14999, ["samsung", "ssd", "storage", "internal", "laptop"]),
    ("Belkin USB C 6 in 1 Multiport Hub", "Belkin", "Accessories", 4999, 6999, ["belkin", "usb", "adapter", "hub", "laptop"]),
    ("Portronics Hydra 10 Port USB Hub", "Portronics", "Accessories", 1499, 2499, ["portronics", "usb", "hub", "adapter", "portable"]),
    ("Amazon Basics 4K HDMI Cable 2m", "Amazon", "Accessories", 499, 999, ["amazon", "hdmi", "cable", "4k", "tv"]),
    ("Dell 27 Inch Full HD Monitor", "Dell", "Accessories", 12990, 16990, ["dell", "monitor", "display", "desktop", "office"]),
    ("SanDisk Ultra Dual Drive USB Type C 128GB", "SanDisk", "Accessories", 1299, 1999, ["sandisk", "usb", "storage", "portable", "backup"]),
    ("Spigen Ultra Hybrid Phone Case", "Spigen", "Accessories", 1499, 1999, ["spigen", "phone", "cover", "case", "mobile"]),

    ("Garmin Forerunner 255 GPS Running Watch", "Garmin", "Watches", 27990, 34990, ["garmin", "watch", "smartwatch", "gps", "running", "fitness"]),
    ("Fitbit Versa 4 Fitness Smartwatch", "Fitbit", "Watches", 15999, 22999, ["fitbit", "watch", "smartwatch", "fitness", "health"]),
    ("Amazfit GTR 4 AMOLED Smartwatch", "Amazfit", "Watches", 12999, 16999, ["amazfit", "watch", "smartwatch", "amoled", "fitness"]),
    ("Fossil Gen 6 Stainless Steel Smartwatch", "Fossil", "Watches", 18995, 23995, ["fossil", "watch", "smartwatch", "steel", "calling"]),
    ("Casio Vintage Digital Unisex Watch", "Casio", "Watches", 2495, 3495, ["casio", "watch", "digital", "vintage", "waterproof"]),
    ("Titan Edge Ceramic Analog Watch", "Titan", "Watches", 17995, 22995, ["titan", "watch", "analog", "ceramic", "formal"]),
    ("Timex Expedition Scout Field Watch", "Timex", "Watches", 4995, 6995, ["timex", "watch", "analog", "field", "waterproof"]),
    ("Noise Endeavour Rugged Smartwatch", "Noise", "Watches", 3999, 6999, ["noise", "watch", "smartwatch", "rugged", "fitness"]),
    ("Huawei Watch Fit 3 AMOLED Smartwatch", "Huawei", "Watches", 9999, 13999, ["huawei", "watch", "smartwatch", "amoled", "fitness"]),
    ("Amazfit Bip 5 Unity Smartwatch", "Amazfit", "Watches", 4999, 6999, ["amazfit", "watch", "smartwatch", "fitness", "calling"]),

    ("LG 260L Double Door Inverter Refrigerator", "LG", "Appliances", 29990, 38990, ["lg", "refrigerator", "fridge", "inverter", "kitchen"]),
    ("Bosch 8kg Front Load Washing Machine", "Bosch", "Appliances", 39990, 52990, ["bosch", "washing", "machine", "laundry", "inverter"]),
    ("IFB 12 Place Settings Dishwasher", "IFB", "Appliances", 32990, 44990, ["ifb", "dishwasher", "kitchen", "cleaner", "home"]),
    ("Bajaj Rex 500W Mixer Grinder", "Bajaj", "Appliances", 2399, 3499, ["bajaj", "mixer", "grinder", "kitchen", "cooking"]),
    ("Philips Air Fryer 6.2L Digital", "Philips", "Appliances", 9999, 14995, ["philips", "air", "fryer", "digital", "cooking"]),
    ("Havells Calido PTC Room Heater", "Havells", "Appliances", 3999, 5999, ["havells", "heater", "room", "electric", "home"]),
    ("Eureka Forbes Robo Vac N Mop Cleaner", "Eureka Forbes", "Appliances", 21999, 34999, ["eureka", "robot", "vacuum", "cleaner", "home"]),
    ("Voltas 1.5 Ton Inverter Split Air Conditioner", "Voltas", "Appliances", 35990, 51990, ["voltas", "air", "conditioner", "inverter", "cooler"]),
    ("Samsung 43 Inch Crystal 4K Smart TV", "Samsung", "Appliances", 32990, 49990, ["samsung", "television", "tv", "smart", "4k"]),
    ("Crompton Energion Hyperjet Ceiling Fan", "Crompton", "Appliances", 3299, 4999, ["crompton", "fan", "electric", "home", "energy"]),

    ("Puma Velocity Nitro Running Shoes", "Puma", "Fashion", 7999, 9999, ["puma", "running", "shoes", "sports", "sneakers"]),
    ("Campus Oxyfit Walking Shoes", "Campus", "Fashion", 1499, 2499, ["campus", "walking", "shoes", "sports", "casual"]),
    ("Levis 511 Slim Fit Denim Jeans", "Levis", "Fashion", 2799, 3999, ["levis", "jeans", "denim", "slim", "fashion"]),
    ("Allen Solly Regular Fit Cotton Shirt", "Allen Solly", "Fashion", 1599, 2499, ["allen", "solly", "shirt", "cotton", "formal"]),
    ("Biba Printed Cotton Straight Kurta", "Biba", "Fashion", 1299, 2199, ["biba", "kurta", "cotton", "fashion", "ethnic"]),
    ("Fabindia Handloom Cotton Kurta", "Fabindia", "Fashion", 2499, 3499, ["fabindia", "kurta", "cotton", "handloom", "ethnic"]),
    ("Fastrack UV Protected Square Sunglasses", "Fastrack", "Fashion", 899, 1499, ["fastrack", "sunglasses", "uv", "fashion", "travel"]),
    ("Wildcraft 45L Hiking Backpack", "Wildcraft", "Fashion", 2999, 4499, ["wildcraft", "backpack", "bag", "travel", "hiking"]),
    ("Puma Essentials Fleece Hoodie", "Puma", "Fashion", 1999, 2999, ["puma", "hoodie", "sweater", "cotton", "casual"]),
    ("Van Heusen Genuine Leather Wallet", "Van Heusen", "Fashion", 1199, 1999, ["van", "heusen", "wallet", "leather", "fashion"]),

    ("Amazon Fire TV Stick 4K Max", "Amazon", "Books & Smart", 6499, 8499, ["amazon", "fire", "tv", "streaming", "smart"]),
    ("Amazon Echo Show 8 Smart Display", "Amazon", "Books & Smart", 14999, 17999, ["amazon", "echo", "alexa", "smart", "display"]),
    ("Kobo Clara BW eReader 16GB", "Kobo", "Books & Smart", 12999, 15999, ["kobo", "ebook", "reader", "books", "digital"]),
    ("TP Link Tapo C220 Smart Security Camera", "TP-Link", "Books & Smart", 3499, 4999, ["tplink", "tapo", "camera", "smart", "security"]),
    ("Philips Hue White Smart Bulb Starter Kit", "Philips", "Books & Smart", 4999, 6999, ["philips", "hue", "smart", "bulb", "lighting"]),
    ("TP Link Tapo Mini Smart Plug", "TP-Link", "Books & Smart", 999, 1499, ["tplink", "tapo", "smart", "plug", "home"]),
    ("Xbox Wireless Controller Carbon Black", "Microsoft", "Books & Smart", 5490, 6490, ["xbox", "controller", "wireless", "gaming", "console"]),
    ("Raspberry Pi 5 8GB Starter Board", "Raspberry Pi", "Books & Smart", 11999, 13999, ["raspberry", "pi", "computer", "board", "programming"]),
    ("Practical Python Programming Paperback", "TechPress", "Books & Smart", 699, 999, ["python", "programming", "book", "coding", "beginner"]),
    ("Everyday Personal Finance Handbook", "Bright Leaf", "Books & Smart", 499, 799, ["finance", "book", "money", "guide", "beginner"]),
]


def build_catalog() -> List[Dict]:
    products = [dict(product) for product in CATALOG]
    for product_id, row in enumerate(EXTRA_PRODUCT_ROWS, start=len(products) + 1):
        name, brand, category, price, mrp, tags = row
        products.append({
            "id": f"p{product_id:03d}",
            "name": name,
            "brand": brand,
            "category": category,
            "price": price,
            "mrp": mrp,
            "rating": round(4.0 + ((product_id * 7) % 9) / 10, 1),
            "reviews": 750 + ((product_id * 7919) % 85000),
            "tags": tags,
        })
    return products


# High-frequency core vocabulary (e-commerce brands, products, English, technical terms)
CORE_HIGH_FREQ: Dict[str, Tuple[int, str]] = {
    # Platforms & brands
    "amazon": (9800, "brand"), "flipkart": (9500, "brand"), "apple": (9600, "brand"),
    "iphone": (9900, "product"), "samsung": (9700, "brand"), "galaxy": (8800, "product"),
    "oneplus": (8900, "brand"), "xiaomi": (8400, "brand"), "redmi": (8700, "brand"),
    "realme": (8200, "brand"), "nothing": (6400, "brand"), "google": (9100, "brand"),
    "pixel": (7600, "product"), "motorola": (7200, "brand"), "iqoo": (6100, "brand"),
    "sony": (9200, "brand"), "boat": (8900, "brand"), "airpods": (8800, "product"),
    "jbl": (8300, "brand"), "sennheiser": (5800, "brand"), "bose": (7100, "brand"),
    "noise": (7800, "brand"), "fireboltt": (6200, "brand"), "macbook": (8700, "product"),
    "ipad": (8500, "product"), "hp": (8100, "brand"), "dell": (8400, "brand"),
    "lenovo": (8200, "brand"), "asus": (7900, "brand"), "acer": (7100, "brand"),
    "logitech": (8000, "brand"), "keychron": (4900, "brand"), "sandisk": (7500, "brand"),
    "anker": (6100, "brand"), "casio": (6900, "brand"), "titan": (7300, "brand"),
    "philips": (7700, "brand"), "prestige": (7100, "brand"), "whirlpool": (6800, "brand"),
    "dyson": (6400, "brand"), "nike": (9100, "brand"), "adidas": (8800, "brand"),
    "puma": (8500, "brand"), "wildcraft": (5900, "brand"), "levis": (7200, "brand"),
    "kindle": (7600, "product"), "echo": (7100, "product"), "alexa": (7800, "product"),
    "playstation": (7900, "product"), "tourister": (5600, "brand"),
    # Core product nouns
    "smartphone": (9400, "product"), "phone": (9300, "product"), "mobile": (9500, "product"),
    "laptop": (9600, "product"), "tablet": (8100, "product"), "monitor": (7800, "product"),
    "headphones": (9200, "product"), "headset": (7200, "product"), "earbuds": (8900, "product"),
    "earphones": (8400, "product"), "speaker": (8600, "product"), "bluetooth": (9100, "tech"),
    "wireless": (9300, "tech"), "keyboard": (8700, "product"), "mechanical": (6900, "tech"),
    "mouse": (8800, "product"), "charger": (8900, "product"), "powerbank": (8100, "product"),
    "adapter": (7000, "product"), "cable": (7900, "product"), "camera": (8600, "product"),
    "smartwatch": (8700, "product"), "watch": (9000, "product"), "refrigerator": (7400, "product"),
    "fridge": (7900, "product"), "washing": (7600, "product"), "machine": (7700, "product"),
    "microwave": (7200, "product"), "oven": (6900, "product"), "fryer": (6800, "product"),
    "kettle": (7300, "product"), "vacuum": (6600, "product"), "cleaner": (6700, "product"),
    "shoes": (9200, "fashion"), "sneakers": (8400, "fashion"), "running": (8000, "fashion"),
    "backpack": (8300, "fashion"), "jeans": (8200, "fashion"), "shirt": (8500, "fashion"),
    "jacket": (7800, "fashion"), "sweater": (6800, "fashion"), "kurta": (7900, "fashion"),
    "saree": (8100, "fashion"), "wallet": (7300, "fashion"), "sunglasses": (7500, "fashion"),
    "bottle": (7600, "home"), "mattress": (7100, "home"), "pillow": (7000, "home"),
    "blanket": (6500, "home"), "blender": (6400, "home"), "mixer": (7200, "home"),
    "grinder": (7000, "home"), "heater": (6800, "home"), "cooler": (7100, "home"),
    "television": (7800, "product"), "projector": (6200, "product"), "printer": (7300, "product"),
    "router": (7400, "tech"), "ssd": (7800, "tech"), "storage": (7600, "tech"),
    "memory": (7400, "tech"), "processor": (7100, "tech"), "graphics": (7000, "tech"),
    "gaming": (8900, "tech"), "console": (7300, "product"), "controller": (6900, "product"),
    "stand": (7100, "product"), "cover": (7700, "product"), "screen": (7600, "product"),
    "tempered": (6700, "product"), "glass": (7200, "product"), "battery": (8200, "tech"),
    "electric": (7500, "tech"), "portable": (7800, "tech"), "digital": (7400, "tech"),
    "analog": (6500, "tech"), "waterproof": (7200, "tech"), "cancelling": (6400, "tech"),
    "noise": (7800, "tech"), "budget": (7200, "english"), "premium": (7300, "english"),
    "books": (8400, "product"), "book": (8500, "product"), "voucher": (6300, "product"),
    "gift": (7600, "english"), "card": (7800, "english"), "algorithm": (6900, "tech"),
    "algorithms": (7100, "tech"), "programming": (7500, "tech"), "interview": (7600, "english"),
    "coding": (7800, "tech"), "python": (8100, "tech"), "javascript": (7900, "tech"),
    "database": (7300, "tech"), "network": (7400, "tech"), "server": (7200, "tech"),
    "receive": (6500, "english"), "relieve": (4200, "english"), "receiver": (4100, "english"),
    "recipe": (5400, "english"), "review": (7500, "english"), "amaze": (3200, "english"),
    "amazing": (6200, "english"), "order": (8300, "english"), "delivery": (8500, "english"),
    "payment": (7900, "english"), "refund": (7400, "english"), "return": (7800, "english"),
    "discount": (8200, "english"), "offer": (8100, "english"), "coupon": (7300, "english"),
    "checkout": (6900, "english"), "warranty": (7200, "english"), "original": (7000, "english"),
    "black": (8600, "english"), "white": (8400, "english"), "silver": (7100, "english"),
    "green": (7300, "english"), "blue": (8000, "english"), "red": (7800, "english"),
    "leather": (7100, "fashion"), "cotton": (7700, "fashion"), "aluminum": (6600, "tech"),
    "ergonomic": (6100, "tech"), "snapdragon": (6200, "tech"), "amoled": (6500, "tech"),
    "inverter": (6600, "tech"), "cordless": (6300, "tech"), "fast": (7800, "english"),
    "slim": (7100, "english"), "smart": (8200, "english"), "sports": (7900, "english"),
    "casual": (7300, "english"), "formal": (7000, "english"), "travel": (7700, "english"),
    "college": (7200, "english"), "office": (7500, "english"), "kitchen": (8100, "english"),
    "healthy": (6800, "english"), "cooking": (7000, "english"), "atomic": (5900, "english"),
    "habits": (6200, "english"), "android": (8500, "tech"), "desktop": (7200, "tech"),
    "display": (7600, "tech"), "stylus": (5800, "tech"), "backup": (7100, "tech"),
}

PREFIXES = [
    "aero", "auto", "bio", "byte", "cam", "cloud", "comp", "core", "cyber", "data",
    "digi", "duo", "eco", "electro", "fast", "flex", "geo", "gig", "glow", "hyper",
    "info", "insta", "intel", "inter", "kilo", "light", "link", "lite", "logi", "macro",
    "max", "mega", "meta", "micro", "mini", "mobi", "mono", "multi", "nano", "neo",
    "net", "nova", "omni", "opti", "over", "para", "pico", "poly", "port", "power",
    "prime", "pro", "proto", "quad", "quick", "radio", "rapid", "retro", "robo", "safe",
    "self", "semi", "sens", "smart", "soft", "solo", "sonic", "spec", "star", "sub",
    "super", "sync", "tech", "tele", "terra", "therm", "tri", "turbo", "ultra", "uni",
    "urban", "velo", "vert", "video", "virt", "volt", "wave", "wear", "web", "wide",
    "wire", "work", "xeno", "zero", "zen", "alpha", "beta", "delta", "gamma", "omega",
]

ROOTS = [
    "adapt", "amp", "audio", "band", "base", "beam", "blade", "block", "board", "bolt",
    "book", "boost", "box", "brand", "bridge", "byte", "cable", "cache", "card", "case",
    "cast", "cell", "chain", "chip", "clamp", "click", "clock", "clone", "cloud", "code",
    "coil", "color", "comb", "cone", "cool", "cord", "core", "cover", "craft", "crisp",
    "crop", "cube", "curve", "cycle", "dash", "desk", "dial", "disc", "dock", "dome",
    "door", "dot", "drive", "drop", "drum", "edge", "fan", "feed", "file", "film",
    "find", "firm", "fit", "flash", "flat", "flow", "focus", "fold", "font", "form",
    "frame", "front", "fuse", "gain", "gate", "gear", "gen", "glass", "glide", "globe",
    "grid", "grip", "guard", "guide", "hand", "hard", "head", "heat", "hinge", "hold",
    "home", "hook", "host", "hub", "icon", "index", "input", "iron", "item", "jack",
    "jet", "joint", "jump", "key", "kit", "knob", "lamp", "land", "layer", "lead",
    "lens", "level", "lift", "line", "list", "load", "lock", "loop", "main", "mark",
    "mask", "mat", "match", "mesh", "meter", "mill", "mode", "mod", "mold", "mount",
    "move", "mute", "neck", "node", "note", "pack", "pad", "page", "pair", "panel",
    "part", "pass", "patch", "path", "peak", "pen", "pin", "pipe", "plan", "plate",
    "play", "plug", "pod", "point", "pole", "port", "post", "pot", "press", "print",
    "probe", "pulse", "pump", "pure", "push", "rack", "rail", "ram", "range", "rate",
    "read", "reel", "rest", "ring", "rod", "roll", "room", "root", "row", "rule",
    "run", "scale", "scan", "scope", "seal", "seat", "seed", "send", "sense", "set",
    "shaft", "shape", "share", "sheet", "shell", "shift", "shine", "shock", "shop", "side",
    "sign", "size", "skin", "slot", "snap", "soft", "sound", "space", "span", "spark",
    "spin", "spot", "spray", "stack", "stage", "stamp", "stand", "state", "steel", "stem",
    "step", "stick", "stop", "store", "strap", "strip", "stud", "style", "suit", "surf",
    "swap", "sweep", "swing", "tab", "tack", "tag", "tank", "tap", "tape", "task",
    "term", "test", "text", "therm", "tick", "tile", "time", "tint", "tip", "tone",
    "tool", "top", "touch", "tower", "track", "trade", "tray", "trim", "trip", "tube",
    "tune", "turn", "type", "unit", "val", "valve", "vent", "view", "volt", "wall",
    "warm", "wash", "watch", "water", "wheel", "width", "wing", "wipe", "wire", "wood",
    "wrap", "wrist", "zone", "zoom",
]

SUFFIXES = [
    "", "er", "or", "ed", "ing", "ic", "al", "en", "ly", "fy", "ize", "ive", "ous",
    "able", "ible", "ment", "ness", "tion", "sion", "ship", "ware", "link", "sync",
    "mate", "pro", "max", "lite", "plus", "mini", "flex", "lock", "safe", "care",
    "tech", "flow", "pad", "pod", "box", "hub", "kit", "fit", "set", "net", "bar",
    "tron", "matic", "graph", "scope", "meter", "sense", "guard", "drive", "pack",
    "case", "line", "port", "gear", "mark", "dock", "band", "wear", "wave", "cast",
    "ster", "izer", "ation", "ology", "ics", "ity", "ism", "ist", "dom", "hood",
    "ward", "wise", "less", "ful", "ify", "ant", "ent", "ary", "ory", "ual", "ean",
]

# Short common English words (lengths 2-5) & long compound/technical terms (lengths 14-26)
SHORT_ENGLISH = [
    "at", "by", "do", "go", "in", "is", "it", "no", "of", "on", "or", "to", "up", "us",
    "all", "and", "any", "are", "bag", "bar", "bat", "bed", "big", "box", "boy", "bus",
    "buy", "can", "cap", "car", "cat", "cpu", "cup", "cut", "day", "dog", "dry", "ear",
    "end", "eye", "fan", "far", "fix", "for", "fun", "gas", "gel", "get", "gym", "hat",
    "hot", "hub", "ice", "ink", "jar", "jet", "job", "joy", "key", "kid", "kit", "lab",
    "led", "leg", "lid", "lip", "log", "low", "mac", "man", "map", "mat", "max", "men",
    "mix", "mod", "mug", "net", "new", "now", "nut", "off", "oil", "old", "one", "out",
    "own", "pad", "pan", "pay", "pen", "pet", "pin", "pod", "pop", "pot", "pro", "ram",
    "raw", "red", "rib", "rim", "rod", "rom", "row", "rug", "run", "sad", "sat", "saw",
    "say", "sea", "set", "sim", "sip", "sit", "six", "sky", "spa", "sub", "sun", "tab",
    "tag", "tan", "tap", "tea", "ten", "tie", "tin", "tip", "top", "toy", "try", "two",
    "ups", "usb", "use", "van", "vip", "war", "way", "web", "wet", "who", "why", "win",
    "yet", "zip", "zoo",
]

LONG_TECH_TERMS = [
    "microcontroller", "telecommunications", "electromagnetic", "photovoltaic",
    "semiconductor", "authentication", "synchronization", "personalization",
    "virtualization", "decentralization", "interoperability", "biocompatibility",
    "nanotechnology", "electrochemical", "thermodynamics", "hydrodynamics",
    "spectrophotometer", "accelerometer", "microprocessor", "overclocking",
    "refrigeration", "dehumidifier", "chromatography", "piezoelectric",
    "magnetometer", "oscilloscope", "multithreading", "instrumentation",
    "airconditioner", "supercapacitor", "cryptography", "cybersecurity",
    "hyperparameter", "recommendation", "differentiation", "reproducibility",
]


def build_vocabulary(
    target_size: int,
    seed: int = SEED,
    catalog: List[Dict] | None = None,
) -> List[Tuple[str, int, str]]:
    """
    Deterministically build a realistic vocabulary of `target_size` unique words
    spanning short (2-4), medium (5-11), and long (12-26) lengths with mixed categories.
    """
    rng = random.Random(seed)
    seen = set()
    vocab: List[Tuple[str, int, str]] = []

    def add(word: str, freq: int, cat: str) -> None:
        w = word.lower().strip()
        if w and w.isalpha() and w not in seen:
            seen.add(w)
            vocab.append((w, freq, cat))

    # 1. Core curated e-commerce terms
    for w, (f, c) in CORE_HIGH_FREQ.items():
        add(w, f, c)

    # 2. All catalog product tokens
    for p in (CATALOG if catalog is None else catalog):
        for t in p["tags"]:
            add(t, rng.randint(4000, 8800), "product")
        for token in p["name"].lower().split():
            cleaned = "".join(ch for ch in token if ch.isalpha())
            if len(cleaned) >= 2:
                add(cleaned, rng.randint(2500, 7500), "product")

    # 3. Short English & long technical terms
    for w in SHORT_ENGLISH:
        add(w, rng.randint(1500, 6500), "english")
    for w in LONG_TECH_TERMS:
        add(w, rng.randint(500, 4200), "tech")

    # 4. Combinatorial realistic English/product/tech words (diverse lengths 4..26!)
    # Deterministic shuffle for realistic distribution across dictionary prefixes
    for _ in range(target_size * 5):
        if len(vocab) >= target_size:
            break
        mode = rng.random()
        if mode < 0.30:
            # medium 2-part word (root + suffix)
            w = rng.choice(ROOTS) + rng.choice(SUFFIXES)
            cat = "english"
        elif mode < 0.60:
            # tech/product compound (prefix + root)
            w = rng.choice(PREFIXES) + rng.choice(ROOTS)
            cat = "product"
        elif mode < 0.88:
            # long compound (prefix + root + suffix) -> lengths 10..24!
            w = rng.choice(PREFIXES) + rng.choice(ROOTS) + rng.choice(SUFFIXES)
            cat = "tech"
        else:
            # ultra-long compound (prefix + prefix + root + suffix) -> lengths 14..28!
            w = rng.choice(PREFIXES) + rng.choice(PREFIXES) + rng.choice(ROOTS) + rng.choice(SUFFIXES)
            cat = "tech"

        if 2 <= len(w) <= 28:
            # Zipf-like skewed frequency so realistic tie-breaking happens
            freq = int(max(1, rng.expovariate(1 / 400)))
            add(w, freq, cat)

    # Fallback if combinatorial space saturates
    letters = "abcdefghijklmnopqrstuvwxyz"
    salt = 0
    while len(vocab) < target_size:
        w = rng.choice(ROOTS) + letters[salt % 26] + letters[(salt // 26) % 26] + letters[(salt // 676) % 26]
        if salt >= 26 * 26 * 26:
            w += letters[(salt // 17576) % 26]
        salt += 1
        add(w, rng.randint(1, 200), "synthetic")

    return vocab[:target_size]


SEARCH_STOP_WORDS = {
    "a", "an", "and", "as", "at", "by", "for", "from", "in", "is", "it",
    "of", "on", "or", "the", "to", "with",
}


def build_product_vocabulary(
    catalog: List[Dict],
    vocabulary: List[Tuple[str, int, str]],
) -> List[Tuple[str, int, str]]:
    product_terms = set()
    for product in catalog:
        fields = [
            product["name"],
            product["brand"],
            product["category"],
            *product["tags"],
        ]
        for field in fields:
            product_terms.update(re.findall(r"[a-z]+", field.lower()))

    return [
        entry
        for entry in vocabulary
        if entry[0] in product_terms and entry[0] not in SEARCH_STOP_WORDS
    ]


def inject_typo(word: str, rng: random.Random) -> str:
    """Apply 1 or 2 random insertions, deletions, or substitutions (guaranteed != word)."""
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    chars = list(word)
    num_edits = 1 if (len(word) <= 4 or rng.random() < 0.65) else 2
    for _ in range(num_edits):
        op = rng.choice(["insert", "delete", "substitute"])
        if op == "delete" and len(chars) <= 2:
            op = "substitute"
        if op == "insert":
            pos = rng.randint(0, len(chars))
            chars.insert(pos, rng.choice(alphabet))
        elif op == "delete":
            pos = rng.randint(0, len(chars) - 1)
            chars.pop(pos)
        else:
            pos = rng.randint(0, len(chars) - 1)
            choices = [c for c in alphabet if c != chars[pos]]
            chars[pos] = rng.choice(choices)
    mutated = "".join(chars)
    if mutated == word:
        pos = 0
        mutated = ("x" if word[0] != "x" else "z") + word[1:]
    return mutated


def build_benchmark_queries(vocab: List[Tuple[str, int, str]], num_queries: int = 100, seed: int = 123) -> List[Tuple[str, str]]:
    """
    Returns list of (query, expected_word).
    - 88% misspelled queries generated from realistic words (curated + sampled)
    - 12% uncorrectable queries (expected_word = '__NONE__') with no match within T=2
    """
    rng = random.Random(seed)
    queries: List[Tuple[str, str]] = []

    core_words = list(CORE_HIGH_FREQ.keys())
    rng.shuffle(core_words)
    # Use 60 curated product/brand/english words + 28 sampled words across dictionary
    num_uncorrectable = 12
    num_valid = num_queries - num_uncorrectable
    selected_targets: List[str] = core_words[:60]
    remaining = num_valid - len(selected_targets)
    sampled = rng.sample(vocab, k=remaining)
    selected_targets.extend(w for w, _, _ in sampled)

    for target in selected_targets:
        queries.append((inject_typo(target, rng), target))

    # Add uncorrectable queries (gibberish strings with extreme length or alien patterns)
    uncorrectable = [
        "qzxzqxqz", "qqqqqqqqq", "zzzzzzzzzz", "xjvkqpwz",
        "xxxxxxxxxxxx", "bbbbqqqqzzzz", "superqqqxxxzzz", "jjjjkkkkqqqq",
        "vvvvwwwwxxxx", "zqzqzqzqzqzqz", "pqzxwvqzxw", "kkkkqqqqzzzzzz",
    ]
    for u in uncorrectable[:num_uncorrectable]:
        queries.append((u, "__NONE__"))

    rng.shuffle(queries)
    return queries


def write_catalog_and_live_dictionary() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    catalog = build_catalog()
    catalog_path = DATA_DIR / "catalog.json"
    catalog_path.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"Wrote {len(catalog)} products -> {catalog_path}")

    live_vocab = build_vocabulary(10_000, seed=SEED, catalog=catalog)
    dict_payload = [{"word": w, "frequency": f, "category": c} for w, f, c in live_vocab]
    dict_path = DATA_DIR / "dictionary.json"
    dict_path.write_text(json.dumps(dict_payload), encoding="utf-8")
    print(f"Wrote {len(live_vocab)} live API dictionary words -> {dict_path}")

    product_vocab = build_product_vocabulary(catalog, live_vocab)
    search_payload = [{"word": w, "frequency": f, "category": c} for w, f, c in product_vocab]
    search_path = DATA_DIR / "search_dictionary.json"
    search_path.write_text(json.dumps(search_payload), encoding="utf-8")
    print(f"Wrote {len(product_vocab)} product search terms -> {search_path}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    BENCH_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Save the expanded catalog and its corresponding live search dictionary.
    write_catalog_and_live_dictionary()

    # 3. Save deterministic 500,000-word benchmark dictionary (prefix-sliced for 1k/10k/50k/100k/500k)
    full_vocab = build_vocabulary(500_000, seed=SEED)
    bench_dict_path = BENCH_DATA_DIR / "dict_500k.tsv"
    with bench_dict_path.open("w", encoding="utf-8") as fh:
        for w, f, c in full_vocab:
            fh.write(f"{w}\t{f}\t{c}\n")
    print(f"Wrote {len(full_vocab)} benchmark words -> {bench_dict_path}")

    # 4. Save 100 deterministic benchmark queries (shared across ALL dictionary sizes & BOTH runtimes)
    queries = build_benchmark_queries(full_vocab[:1000], num_queries=100, seed=123)
    queries_path = BENCH_DATA_DIR / "queries_100.tsv"
    with queries_path.open("w", encoding="utf-8") as fh:
        for q, expected in queries:
            fh.write(f"{q}\t{expected}\n")
    print(f"Wrote {len(queries)} benchmark queries -> {queries_path}")


if __name__ == "__main__":
    main()
