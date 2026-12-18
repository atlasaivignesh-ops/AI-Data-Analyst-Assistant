"""Creates a realistic sample e-commerce SQLite database (sample.db)."""
import random
import sqlite3
from datetime import date, timedelta

def create(path: str = "sample.db", seed: int = 42) -> None:
    random.seed(seed)
    conn = sqlite3.connect(path)
    conn.executescript("""
    DROP TABLE IF EXISTS order_items; DROP TABLE IF EXISTS orders;
    DROP TABLE IF EXISTS products;    DROP TABLE IF EXISTS customers;
    CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, city TEXT, signup_date TEXT);
    CREATE TABLE products  (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, price REAL);
    CREATE TABLE orders    (order_id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT, status TEXT,
                            FOREIGN KEY (customer_id) REFERENCES customers(customer_id));
    CREATE TABLE order_items (item_id INTEGER PRIMARY KEY, order_id INTEGER, product_id INTEGER, quantity INTEGER,
                            FOREIGN KEY (order_id) REFERENCES orders(order_id),
                            FOREIGN KEY (product_id) REFERENCES products(product_id));
    """)
    cities = ["Hyderabad", "Bengaluru", "Chennai", "Mumbai", "Delhi", "Tirupati", "Nellore", "Vijayawada"]
    first = ["Arjun", "Sneha", "Ravi", "Priya", "Kiran", "Divya", "Anil", "Meena", "Suresh", "Lakshmi", "Varun", "Pooja"]
    last = ["Reddy", "Naidu", "Sharma", "Rao", "Kumar", "Patel", "Iyer", "Singh"]
    catalog = {
        "Electronics": [("Wireless Earbuds", 1999), ("Smartwatch", 3499), ("Power Bank", 1299), ("Bluetooth Speaker", 2199)],
        "Books": [("Python Crash Course", 699), ("Deep Learning Basics", 899), ("SQL Cookbook", 599)],
        "Fashion": [("Running Shoes", 2499), ("Denim Jacket", 1899), ("Cotton T-Shirt", 499)],
        "Home": [("Desk Lamp", 799), ("Coffee Maker", 2999), ("Water Bottle", 349)],
    }
    start = date(2025, 1, 1)
    for i in range(1, 201):
        conn.execute("INSERT INTO customers VALUES (?,?,?,?)", (
            i, f"{random.choice(first)} {random.choice(last)}", random.choice(cities),
            (start + timedelta(days=random.randint(0, 300))).isoformat()))
    pid = 1
    for cat, items in catalog.items():
        for name, price in items:
            conn.execute("INSERT INTO products VALUES (?,?,?,?)", (pid, name, cat, float(price)))
            pid += 1
    item_id = 1
    for oid in range(1, 1501):
        d = start + timedelta(days=random.randint(0, 540))
        status = random.choices(["delivered", "shipped", "cancelled", "returned"], [70, 15, 10, 5])[0]
        conn.execute("INSERT INTO orders VALUES (?,?,?,?)", (oid, random.randint(1, 200), d.isoformat(), status))
        for _ in range(random.randint(1, 4)):
            conn.execute("INSERT INTO order_items VALUES (?,?,?,?)",
                         (item_id, oid, random.randint(1, pid - 1), random.randint(1, 3)))
            item_id += 1
    conn.commit()
    conn.close()

if __name__ == "__main__":
    create()
    print("sample.db created")
