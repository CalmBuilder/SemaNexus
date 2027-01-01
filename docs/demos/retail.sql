-- SPDX-License-Identifier: Apache-2.0
-- Synthetic data for the README demos. Run once in an empty PostgreSQL database.
-- 演示专用。仅在空白 PostgreSQL 测试库执行，勿在业务库或应用目录库执行。
BEGIN;

CREATE TABLE public.orders (
    order_no serial PRIMARY KEY,
    paid_date date NOT NULL,
    store_name text NOT NULL,
    paid_amount integer NOT NULL,
    order_status text NOT NULL
);
COMMENT ON TABLE public.orders IS '门店订单流水，一行一笔订单。实收金额仅统计已支付订单，排除已退款订单。';
COMMENT ON COLUMN public.orders.paid_amount IS '该笔订单支付金额，单位元';
COMMENT ON COLUMN public.orders.paid_date IS '支付日期';
COMMENT ON COLUMN public.orders.order_status IS '订单状态，已支付或已退款';

-- Each month has 20 paid orders and one refund.
WITH monthly AS (
    SELECT amount, month_no
    FROM unnest(ARRAY[
        82000, 94000, 113000, 99000, 124000, 157000,
        138000, 146000, 170000, 153000, 206000, 182000
    ]) WITH ORDINALITY AS totals(amount, month_no)
)
INSERT INTO public.orders (paid_date, store_name, paid_amount, order_status)
SELECT make_date(2026, month_no::integer, day_no),
       (ARRAY['西湖店', '滨江店', '城北店'])[(day_no - 1) % 3 + 1],
       CASE WHEN day_no = 21 THEN 2800 ELSE amount / 20 END,
       CASE WHEN day_no = 21 THEN '已退款' ELSE '已支付' END
FROM monthly CROSS JOIN generate_series(1, 21) AS days(day_no)
ORDER BY day_no, month_no;

CREATE TABLE public.inventory (
    sku text PRIMARY KEY,
    product_name text NOT NULL,
    stock_qty integer NOT NULL,
    safety_stock integer NOT NULL
);
COMMENT ON TABLE public.inventory IS '仓库现货。每个商品一行，库存低于安全库存时，补货量为安全库存减去当前库存。';
COMMENT ON COLUMN public.inventory.stock_qty IS '当前库存，单位件';
COMMENT ON COLUMN public.inventory.safety_stock IS '安全库存，单位件';

INSERT INTO public.inventory (sku, product_name, stock_qty, safety_stock) VALUES
    ('M-0001', '旅行保温杯', 12, 60),
    ('M-0002', '折叠晴雨伞', 15, 50),
    ('M-0003', '帆布购物袋', 22, 40),
    ('M-0004', '便携咖啡壶', 12, 20),
    ('M-0005', '露营折叠椅', 20, 20),
    ('M-0006', '轻量背包', 55, 40),
    ('M-0007', '双层玻璃杯', 100, 60);

COMMIT;
