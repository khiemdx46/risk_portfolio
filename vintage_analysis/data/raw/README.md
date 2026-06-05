# Raw CSV Data Directory

Đặt các file CSV từ Kaggle dataset **Home Credit Default Risk** tại đây.

## Các file cần thiết:

1. **bureau_balance.csv** - Lịch sử trạng thái hàng tháng của các khoản vay CIC
2. **bureau.csv** - Thông tin tĩnh của khoản vay, cầu nối sang khách hàng nội bộ
3. **application_train.csv** - Hồ sơ khách hàng tại thời điểm nộp đơn

## Cách download:

1. Vào [Kaggle Home Credit Default Risk Dataset](https://www.kaggle.com/c/home-credit-default-risk/data)
2. Download các file CSV
3. Giải nén và đặt vào thư mục này

## Cấu trúc file:

```
data/raw/
├── README.md
├── bureau_balance.csv
├── bureau.csv
└── application_train.csv
```

Sau khi có các file CSV, chạy script import:

```bash
python scripts/load_csv_to_postgres.py \
    --postgres-url "postgresql://user:password@localhost:5432/database" \
    --csv-dir "data/raw" \
    --schema "raw"
```
