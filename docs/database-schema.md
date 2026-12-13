# Database Schema

InventPro stores all application state in a single SQLite database (`inventory_system.db`) managed via Flask-SQLAlchemy (`models.py`), with `PRAGMA foreign_keys=ON` enabled on every connection.

## Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o{ product_columns : defines
    users ||--o{ products : owns
    users ||--o{ bills : creates
    users ||--o{ customers : tracks
    suppliers ||--o{ products : supplies
    bills ||--o{ bill_items : contains
    products ||--o{ bill_items : referenced_by
    products ||--o{ restock_reminders : planned_in
    products ||--o{ borrow_transactions : lent_in
    customers ||--o{ borrow_transactions : accrues
    customers ||--o{ payments : pays

    users {
        int id PK
        string username UK
        string password_hash
        datetime created_at
    }
    product_columns {
        int id PK
        int user_id FK
        string col_key
        string col_label
        datetime created_at
    }
    suppliers {
        int id PK
        int user_id
        string name
        string phone
        string email
        text address
        text notes
        datetime created_at
    }
    products {
        int id PK
        int user_id FK
        string name
        string model
        string category
        int quantity
        float cost_price
        float selling_price
        int restock_threshold
        string barcode
        date expiry_date
        int supplier_id FK
        text extra_data
        datetime created_at
        datetime updated_at
    }
    bills {
        int id PK
        int user_id FK
        string bill_number UK
        string customer_name
        string customer_phone
        float subtotal
        float discount
        float final_total
        float profit
        datetime bill_date
        datetime created_at
    }
    bill_items {
        int id PK
        int bill_id FK
        int product_id FK
        int user_id
        string product_name
        int quantity
        float unit_price
        float cost_price
        float total_price
        float profit
    }
    customers {
        int id PK
        int user_id FK
        string name
        string phone
        string email
        text address
        float total_borrowed
        float total_paid
        datetime created_at
    }
    borrow_transactions {
        int id PK
        int customer_id FK
        int user_id
        int product_id FK
        string product_name
        int quantity
        float unit_price
        float total_amount
        text note
        datetime transaction_date
    }
    payments {
        int id PK
        int customer_id FK
        int user_id
        float amount
        text note
        datetime payment_date
    }
    restock_reminders {
        int id PK
        int product_id FK
        string product_name
        int user_id
        int quantity_needed
        float purchase_price
        float total_cost
        string supplier
        text note
        boolean is_done
        datetime created_at
    }
```

## Notes on Integrity & Migrations

- **Product deletion behavior**: Before deleting a `Product`, routes clear `product_id` (`NULL`) on related `bill_items`, `restock_reminders`, and `borrow_transactions` (matching `ondelete="SET NULL"`), while preserving `product_name` snapshots for historical invoices and ledgers.
- **Dynamic custom fields**: Custom fields defined in `product_columns` are stored per product as JSON inside `products.extra_data`.
- **Automatic v1 to v2 migration**: On startup and after `/restore`, `upgrade_schema()` adds missing `products` columns (`barcode`, `expiry_date`, `supplier_id`, `extra_data`), `bills.customer_phone`, and renames legacy `restock` / `restocks` tables into `restock_reminders`.
