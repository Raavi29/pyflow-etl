-- Business questions answered over the clean warehouse that winnow loaded.
-- SQLite dialect. Revenue is the orders.amount of loaded (valid) orders.

-- @name: monthly revenue with month-over-month growth
WITH monthly AS (
  SELECT substr(order_date, 1, 7) AS month, ROUND(SUM(amount), 2) AS revenue
  FROM orders
  GROUP BY month
)
SELECT month, revenue,
       ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
             / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- @name: top customer by spend in each state
WITH spend AS (
  SELECT c.state, c.name, ROUND(SUM(o.amount), 2) AS spent,
         RANK() OVER (PARTITION BY c.state ORDER BY SUM(o.amount) DESC) AS rnk
  FROM orders o
  JOIN customers c ON c.customer_id = o.customer_id
  GROUP BY o.customer_id
)
SELECT state, name, spent FROM spend WHERE rnk = 1 ORDER BY state;

-- @name: customers bucketed by lifetime value
SELECT c.name,
       ROUND(SUM(o.amount), 2) AS clv,
       CASE WHEN SUM(o.amount) >= 2000 THEN 'high'
            WHEN SUM(o.amount) >= 800  THEN 'medium'
            ELSE 'low' END AS tier
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
GROUP BY o.customer_id
ORDER BY clv DESC;

-- @name: share of revenue by category
SELECT category,
       ROUND(SUM(amount), 2) AS revenue,
       ROUND(100.0 * SUM(amount) / SUM(SUM(amount)) OVER (), 1) AS pct_of_total
FROM orders
GROUP BY category
ORDER BY revenue DESC;
