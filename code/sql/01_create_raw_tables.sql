-- Kirana10 Round 1: Snowflake DDL for the six raw tables.
-- Columns match the CSV files in name and order.
--
-- * Safe to re-run: nothing is dropped or replaced.
-- * Snowflake enforces NOT NULL, but PRIMARY KEY and FOREIGN KEY are
--   informational only on standard tables.
-- * *_utc columns hold UTC. For IST use:
--     CONVERT_TIMEZONE('UTC', 'Asia/Kolkata', order_ts_utc)

CREATE DATABASE IF NOT EXISTS kirana10;
CREATE SCHEMA IF NOT EXISTS kirana10.raw;
USE SCHEMA kirana10.raw;

-- One row per dark store
CREATE TABLE IF NOT EXISTS stores (
    store_id         VARCHAR(10)  NOT NULL COMMENT 'S000 is the test lab store',
    city             VARCHAR(50)  NOT NULL,
    open_date        DATE         NOT NULL,
    area_sqft        NUMBER(6,0)  NOT NULL,
    current_pickers  NUMBER(4,0)  NOT NULL COMMENT 'Headcount today; no history is kept',
    CONSTRAINT pk_stores PRIMARY KEY (store_id)
);

-- One row per account
CREATE TABLE IF NOT EXISTS customers (
    customer_id          VARCHAR(20)   NOT NULL COMMENT 'IDs starting with QA are test accounts',
    signup_ts_utc        TIMESTAMP_NTZ NOT NULL,
    city                 VARCHAR(50)   NOT NULL,
    acquisition_channel  VARCHAR(30)   NOT NULL COMMENT 'organic, referral, google_ads, meta_ads, influencer',
    device_id            VARCHAR(20)   NOT NULL COMMENT 'Hashed; can be shared by several accounts',
    pincode              VARCHAR(6)    NOT NULL,
    CONSTRAINT pk_customers PRIMARY KEY (customer_id)
);

-- One row per order, plus exact duplicate rows from ingestion retries.
-- No primary key: order_id is not unique until duplicates are removed.
CREATE TABLE IF NOT EXISTS orders (
    order_id           VARCHAR(20)   NOT NULL,
    customer_id        VARCHAR(20)   NOT NULL,
    store_id           VARCHAR(10)   NOT NULL,
    order_ts_utc       TIMESTAMP_NTZ NOT NULL,
    items              NUMBER(4,0)   NOT NULL,
    gmv                NUMBER(12,2)  NOT NULL COMMENT 'Before discount. Rupees, but paise for P01-P03 from 2026-09-15 IST',
    discount           NUMBER(12,2)  NOT NULL COMMENT 'Same unit as gmv',
    coupon_code        VARCHAR(30)            COMMENT 'NULL if no coupon was used',
    delivery_fee       NUMBER(12,2)  NOT NULL COMMENT 'Same unit as gmv',
    promised_minutes   NUMBER(4,0)   NOT NULL,
    delivered_minutes  NUMBER(4,0)            COMMENT 'NULL if cancelled',
    rider_id           VARCHAR(20)            COMMENT 'NULL if cancelled',
    payment_method     VARCHAR(10)   NOT NULL COMMENT 'UPI, card, COD',
    status             VARCHAR(20)   NOT NULL COMMENT 'delivered, cancelled',
    CONSTRAINT fk_orders_customers FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    CONSTRAINT fk_orders_stores    FOREIGN KEY (store_id)    REFERENCES stores (store_id)
);

-- One row per refund. Joins to orders on order_id; a foreign key is not
-- possible because orders has no primary key.
CREATE TABLE IF NOT EXISTS refunds (
    refund_id      VARCHAR(20)   NOT NULL,
    order_id       VARCHAR(20)   NOT NULL,
    refund_ts_utc  TIMESTAMP_NTZ NOT NULL,
    amount_inr     NUMBER(12,2)  NOT NULL COMMENT 'Always rupees',
    reason         VARCHAR(50)   NOT NULL,
    CONSTRAINT pk_refunds PRIMARY KEY (refund_id)
);

-- One row per date, city and paid channel
CREATE TABLE IF NOT EXISTS marketing_spend (
    date_ist   DATE          NOT NULL,
    city       VARCHAR(50)   NOT NULL,
    channel    VARCHAR(30)   NOT NULL COMMENT 'google_ads, meta_ads, referral, influencer',
    spend_inr  NUMBER(12,2)  NOT NULL,
    CONSTRAINT pk_marketing_spend PRIMARY KEY (date_ist, city, channel)
);

-- One row per date, city and app version
CREATE TABLE IF NOT EXISTS app_sessions_daily (
    date_ist       DATE         NOT NULL,
    city           VARCHAR(50)  NOT NULL,
    app_version    VARCHAR(10)  NOT NULL COMMENT 'Text, so 5.0 does not become 5',
    sessions       NUMBER(10,0) NOT NULL,
    orders_placed  NUMBER(10,0) NOT NULL COMMENT 'From app analytics; does not match orders exactly',
    CONSTRAINT pk_app_sessions_daily PRIMARY KEY (date_ist, city, app_version)
);
