-- Backup of table: cgbill
-- Created: 20251210_220733

CREATE TABLE "cgbill" ("bill_no" varchar(50) NOT NULL PRIMARY KEY, "sfdate" date NOT NULL, "cc_ID" varchar(50) NOT NULL, "debt_bill" decimal NOT NULL, "credit_bill" decimal NOT NULL, "Descr" text NULL, "entryperson" varchar(30) NOT NULL, "byear" varchar(20) NOT NULL, "rtime" datetime NOT NULL, "sms_status" varchar(20) NULL, "com_id_id" varchar(20) NOT NULL REFERENCES "account_company" ("com_id") DEFERRABLE INITIALLY DEFERRED, "image" varchar(100) NOT NULL);

