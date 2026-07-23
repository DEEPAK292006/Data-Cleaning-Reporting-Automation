"""
Sample Data Generator for Data Cleaning & Reporting Automation pipeline.
Generates realistic 'dirty' datasets (CSV and Excel) containing common real-world data quality issues:
- Missing values (NaN, null, empty strings, 'N/A')
- Duplicate rows (exact and partial duplicates)
- Inconsistent text casing and trailing/leading whitespace
- Mixed/dirty date formats ("2023/05/12", "12-May-2023", "2023.05.12", "invalid_date")
- Invalid numerical values and outliers (e.g. negative quantities, extreme prices)
"""

import os
import random
import csv
from datetime import datetime, timedelta

def generate_dirty_sales_data(num_rows=150, output_dir="."):
    os.makedirs(output_dir, exist_ok=True)
    csv_path = os.path.join(output_dir, "dirty_sales_data.csv")
    
    products = [
        " Laptop Pro 15 ", "laptop pro 15", "LAPTOP PRO 15",
        "Wireless Mouse", "wireless mouse", " Wireless Mouse ",
        "Mechanical Keyboard", "mechanical keyboard", "Mech Keyboard",
        "4K Monitor 27in", "4k monitor 27in", "MONITOR 27",
        "USB-C Hub Multi", "usb-c hub", "USB-C HUB",
        "Noise-Cancel Headphones", "headphones", "Headphones Pro"
    ]
    
    categories = ["Electronics", "electronics", "ELECTRONICS", " Accessories", "accessories", "Office ", None]
    regions = ["North", "north", "NORTH ", "South", "south", "West", "east", "N/A", ""]
    dates = [
        "2023-01-15", "2023/01/15", "15-Jan-2023", "2023.01.15",
        "2023-02-20", "20-02-2023", "Feb 20, 2023",
        "2023-03-05", "2023/03/05", "05-03-2023",
        "2023-04-12", "INVALID_DATE", "", "2023-05-30"
    ]
    
    rows = []
    base_id = 1001
    
    # Generate structured base data with intentional flaws
    for i in range(num_rows):
        transaction_id = f"TRX-{base_id + i}"
        
        # Inject random duplicates occasionally
        if i > 10 and random.random() < 0.15:
            # Pick a previously created row to make exact or near duplicate
            dupe_row = list(rows[random.randint(0, len(rows)-1)])
            rows.append(dupe_row)
            continue
            
        product = random.choice(products)
        category = random.choice(categories) if random.random() > 0.10 else ""
        region = random.choice(regions)
        date_val = random.choice(dates) if random.random() > 0.08 else None
        
        # Quantity flaws (missing, negative, string dirty)
        q_rand = random.random()
        if q_rand < 0.05:
            quantity = ""
        elif q_rand < 0.10:
            quantity = "-5"  # Anomaly/outlier
        elif q_rand < 0.12:
            quantity = "9999" # Extreme outlier
        else:
            quantity = str(random.randint(1, 20))
            
        # Price flaws
        p_rand = random.random()
        if p_rand < 0.08:
            unit_price = None
        elif p_rand < 0.12:
            unit_price = "-150.00"  # Invalid price
        else:
            unit_price = f"{random.choice([25.0, 49.99, 120.5, 299.99, 850.0, 1200.0]):.2f}"
            
        # Customer rating flaws
        r_rand = random.random()
        if r_rand < 0.15:
            rating = ""
        else:
            rating = f"{random.uniform(1.0, 5.0):.1f}"
            
        rows.append([transaction_id, date_val, product, category, region, quantity, unit_price, rating])

    headers = [
        "Transaction ID", "Date", "Product Name", 
        "Category", "Region", "Quantity", "Unit Price", "Customer Rating"
    ]
    
    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
        
    print(f"Generated dirty sales dataset with {len(rows)} rows at '{csv_path}'")
    return csv_path

if __name__ == "__main__":
    generate_dirty_sales_data(180, ".")
