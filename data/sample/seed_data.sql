
-- =========================================
-- DataPilot AI - Sample Database Seed Data
-- =========================================

-- 1. CUSTOMERS
INSERT INTO customers
(customer_name, email, city, country)
VALUES
('Rahul Sharma', 'rahul@gmail.com', 'Delhi', 'India'),
('Amit Verma', 'amit@gmail.com', 'Mumbai', 'India'),
('Priya Singh', 'priya@gmail.com', 'Pune', 'India'),
('Neha Patel', 'neha@gmail.com', 'Ahmedabad', 'India'),
('Arjun Mehta', 'arjun@gmail.com', 'Bangalore', 'India'),
('Sneha Gupta', 'sneha@gmail.com', 'Hyderabad', 'India'),
('Karan Malhotra', 'karan@gmail.com', 'Delhi', 'India'),
('Ananya Rao', 'ananya@gmail.com', 'Chennai', 'India'),
('Vikram Joshi', 'vikram@gmail.com', 'Pune', 'India'),
('Riya Kapoor', 'riya@gmail.com', 'Mumbai', 'India')
ON CONFLICT (email) DO NOTHING;


-- 2. PRODUCTS
INSERT INTO products
(product_name, category, unit_price, stock_quantity)
SELECT v.product_name, v.category, v.unit_price, v.stock_quantity
FROM (VALUES
    ('Laptop', 'Electronics', 65000.00, 25),
    ('Smartphone', 'Electronics', 30000.00, 40),
    ('Headphones', 'Accessories', 2500.00, 100),
    ('Keyboard', 'Accessories', 1500.00, 60),
    ('Mouse', 'Accessories', 800.00, 120),
    ('Monitor', 'Electronics', 12000.00, 30),
    ('Office Chair', 'Furniture', 8500.00, 20),
    ('Desk', 'Furniture', 10000.00, 15),
    ('USB Drive', 'Storage', 700.00, 150),
    ('External SSD', 'Storage', 5500.00, 35)
) AS v(product_name, category, unit_price, stock_quantity)
WHERE NOT EXISTS (
    SELECT 1
    FROM products p
    WHERE p.product_name = v.product_name
);


-- 3. ORDERS
INSERT INTO orders (customer_id, order_date, status)
SELECT c.customer_id, v.order_date, v.status
FROM (VALUES
    ('rahul@gmail.com', CURRENT_DATE - 20, 'Delivered'),
    ('amit@gmail.com', CURRENT_DATE - 18, 'Delivered'),
    ('priya@gmail.com', CURRENT_DATE - 15, 'Shipped'),
    ('neha@gmail.com', CURRENT_DATE - 12, 'Processing'),
    ('arjun@gmail.com', CURRENT_DATE - 10, 'Delivered'),
    ('sneha@gmail.com', CURRENT_DATE - 8, 'Pending'),
    ('karan@gmail.com', CURRENT_DATE - 6, 'Delivered'),
    ('ananya@gmail.com', CURRENT_DATE - 4, 'Cancelled'),
    ('vikram@gmail.com', CURRENT_DATE - 2, 'Shipped'),
    ('riya@gmail.com', CURRENT_DATE, 'Pending')
) AS v(email, order_date, status)
JOIN customers c ON c.email = v.email
WHERE NOT EXISTS (
    SELECT 1
    FROM orders o
    WHERE o.customer_id = c.customer_id
      AND o.order_date = v.order_date
      AND o.status = v.status
);


-- 4. ORDER ITEMS
INSERT INTO order_items
(order_id, product_id, quantity, unit_price, discount_pct)
SELECT
    o.order_id,
    p.product_id,
    v.quantity,
    v.unit_price,
    v.discount_pct
FROM (VALUES
    ('rahul@gmail.com', CURRENT_DATE - 20, 'Laptop', 1, 65000.00, 5.00),
    ('rahul@gmail.com', CURRENT_DATE - 20, 'Mouse', 2, 800.00, 0.00),

    ('amit@gmail.com', CURRENT_DATE - 18, 'Smartphone', 1, 30000.00, 10.00),
    ('amit@gmail.com', CURRENT_DATE - 18, 'Headphones', 1, 2500.00, 0.00),

    ('priya@gmail.com', CURRENT_DATE - 15, 'Monitor', 2, 12000.00, 5.00),
    ('priya@gmail.com', CURRENT_DATE - 15, 'Keyboard', 1, 1500.00, 0.00),

    ('neha@gmail.com', CURRENT_DATE - 12, 'Office Chair', 1, 8500.00, 0.00),
    ('neha@gmail.com', CURRENT_DATE - 12, 'Desk', 1, 10000.00, 5.00),

    ('arjun@gmail.com', CURRENT_DATE - 10, 'Laptop', 1, 65000.00, 8.00),
    ('arjun@gmail.com', CURRENT_DATE - 10, 'External SSD', 1, 5500.00, 0.00),

    ('sneha@gmail.com', CURRENT_DATE - 8, 'Smartphone', 2, 30000.00, 5.00),
    ('sneha@gmail.com', CURRENT_DATE - 8, 'USB Drive', 3, 700.00, 0.00),

    ('karan@gmail.com', CURRENT_DATE - 6, 'Monitor', 1, 12000.00, 0.00),
    ('karan@gmail.com', CURRENT_DATE - 6, 'Mouse', 2, 800.00, 0.00),

    ('ananya@gmail.com', CURRENT_DATE - 4, 'Headphones', 2, 2500.00, 10.00),
    ('ananya@gmail.com', CURRENT_DATE - 4, 'Keyboard', 1, 1500.00, 0.00),

    ('vikram@gmail.com', CURRENT_DATE - 2, 'Desk', 1, 10000.00, 0.00),
    ('vikram@gmail.com', CURRENT_DATE - 2, 'Office Chair', 2, 8500.00, 5.00),

    ('riya@gmail.com', CURRENT_DATE, 'External SSD', 2, 5500.00, 5.00),
    ('riya@gmail.com', CURRENT_DATE, 'USB Drive', 2, 700.00, 0.00)
) AS v(email, order_date, product_name, quantity, unit_price, discount_pct)
JOIN customers c ON c.email = v.email
JOIN orders o
    ON o.customer_id = c.customer_id
   AND o.order_date = v.order_date
JOIN products p ON p.product_name = v.product_name
WHERE NOT EXISTS (
    SELECT 1
    FROM order_items oi
    WHERE oi.order_id = o.order_id
      AND oi.product_id = p.product_id
);
