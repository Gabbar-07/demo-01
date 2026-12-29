USE flipkart_analytics;

SELECT 
    COUNT(*) AS total_listings,
    ROUND(AVG(rating), 2) AS avg_customer_rating
FROM flipkart_other_products;

SELECT 
    MIN(retail_price) AS min_retail_price,
    MAX(retail_price) AS max_retail_price,
    ROUND(AVG(retail_price), 2) AS avg_retail_price
FROM flipkart_other_products;

SELECT 
    MIN(discount_percentage) AS min_discount_pct,
    MAX(discount_percentage) AS max_discount_pct,
    ROUND(AVG(discount_percentage), 2) AS avg_discount_pct
FROM flipkart_other_products;

SELECT 
    product_id, product_name, category, retail_price, discount_price, discount_percentage
FROM flipkart_other_products
WHERE discount_percentage > 30
ORDER BY discount_percentage DESC;

SELECT 
    product_id, product_name, brand, category, rating, num_reviews
FROM flipkart_other_products
WHERE rating >= 4.0
ORDER BY rating DESC, num_reviews DESC;

SELECT 
    category, 
    sub_category, 
    COUNT(*) AS listing_count
FROM flipkart_other_products
GROUP BY category, sub_category
ORDER BY category ASC, listing_count DESC;

SELECT 
    category, 
    ROUND(AVG(discount_percentage), 2) AS avg_discount_pct
FROM flipkart_other_products
GROUP BY category
ORDER BY avg_discount_pct DESC;

SELECT 
    category, 
    COUNT(*) AS total_listings
FROM flipkart_other_products
GROUP BY category
HAVING COUNT(*) > 100
ORDER BY total_listings DESC;

SELECT 
    brand, 
    COUNT(*) AS total_listings,
    ROUND(AVG(rating), 2) AS avg_brand_rating
FROM flipkart_other_products
WHERE brand IS NOT NULL AND brand != 'Unknown'
GROUP BY brand
HAVING COUNT(*) > 10
ORDER BY total_listings DESC;

SELECT 
    product_id, product_name, brand, retail_price, discount_price, discount_percentage
FROM flipkart_other_products
ORDER BY discount_percentage DESC
LIMIT 10;

SELECT 
    seller_name,
    COUNT(*) AS total_products,
    ROUND(AVG(rating), 2) AS avg_product_rating,
    SUM(num_reviews) AS total_customer_reviews
FROM flipkart_other_products
GROUP BY seller_name
ORDER BY total_customer_reviews DESC, avg_product_rating DESC;

SELECT 
    seller_name,
    COUNT(*) AS total_products,
    ROUND(AVG(rating), 2) AS avg_product_rating,
    SUM(num_reviews) AS total_customer_reviews
FROM flipkart_other_products
GROUP BY seller_name
HAVING SUM(num_reviews) > 10000
ORDER BY total_customer_reviews DESC;

SELECT 
    product_id, product_name, category, brand, discount_price
FROM flipkart_other_products
WHERE discount_price > (
    SELECT AVG(discount_price) 
    FROM flipkart_other_products
)
ORDER BY discount_price DESC;

SELECT 
    'other_products' AS source_table,
    product_id,
    product_name,
    category,
    sub_category,
    brand,
    retail_price,
    discount_price,
    discount_percentage,
    rating,
    num_reviews,
    NULL AS product_url
FROM flipkart_other_products
UNION ALL
SELECT 
    'category_catalog' AS source_table,
    product_id,
    product_name,
    NULL AS category,
    NULL AS sub_category,
    brand,
    retail_price,
    discount_price,
    discount_percentage,
    rating,
    num_reviews,
    product_url
FROM category_catalog;

CREATE OR REPLACE VIEW seller_summary_view AS
SELECT 
    seller_name,
    ROUND(AVG(rating), 2) AS seller_avg_rating,
    SUM(num_reviews) AS seller_total_reviews
FROM flipkart_other_products
GROUP BY seller_name;

SELECT 
    p.product_name,
    p.rating AS product_rating,
    p.num_reviews AS review_count,
    p.stock_status,
    s.seller_name,
    s.seller_avg_rating,
    s.seller_total_reviews
FROM flipkart_other_products p
JOIN seller_summary_view s 
    ON p.seller_name = s.seller_name
ORDER BY s.seller_total_reviews DESC, p.rating DESC;
