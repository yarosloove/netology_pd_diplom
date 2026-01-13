
# **Запуск проекта**

### 1.Настроим виртуальное окружение

python -m venv venv

### 2.Установим зависимость

pip install -r requirements.txt

### 3.Создаем бд и файл .env, заполняем .env

    3.1 Создайте базу данных в PostgreSQL
    3.2 Создайте и заполните .env
Файл .env
DB_NAME=
DB_USER=
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5432
SECRET_KEY=

### 4.Заполняем файл .env для отправки подтверждения по email.

Так как я использовал smtp yandex необходимо использовать почту яндекса и создать пароль приложений. После
заполнить пароль и email в файле .env

EMAIL_PASSWORD=
EMAIL_USER=

### 5.Заполнить в settings.py 

ADMIN_EMAIL= "email администратора, для получения письма о новом заказе"

### 6.Выполним миграции 

python manage.py makemigrations
python manage.py migrate

### 7.Создаем суперпользователя

python manage.py createsuperuser

### 8.Запускаем сервер

python manage.py runserver

Теперь сервер доступен по адресу: http://127.0.0.1:8000


# **Тестирование в POSTMAN**

## **1.1 Регистрация нового пользователя**

POST http://127.0.0.1:8000/api/auth/register/

Headers:
Content-Type: application/json

Body:
{
  "email": "test_buyer_123@example.com",
  "password": "Test123456",
  "password2": "Test123456",
  "first_name": "Тестовый"

}

result - {"message":"Пользователь зарегистрирован. Проверьте консоль сервера для получения токена подтверждения.","user_id":29,"email":"test_buyer_123@example.com","site_name":"YaroslavShop","note":"Email выведен в консоль Django (режим разработки)"}

* В консоли генерируется токен
* Если нужно зарегистрироваться как магазин, то в Body добавляем "type": "shop". 
По умолчанию создается "buyer", т.е покупатель
* Для подтверждения тестовой почты можно воспользоваться токеном подтверждения в консоли Django


## **1.2 Подтверждение регистрации**

Обязательно! Иначе "is_active": false и невозможно будет авторизоваться

POST http://127.0.0.1:8000/api/auth/confirm-email/

Headers:
Content-Type: application/json

Body: {
  "token": "Вставляем сюда токен из консоли Django"
}

Result:
{
    "message": "Email подтвержден успешно",
    "token": "ac4403d4769f118176",
    "user": {
        "id": 29,
        "email": "test_buyer_123@example.com",
        "first_name": "Тестовый",
        "last_name": "",
        "company": "",
        "position": "",
        "type": "buyer",
        "phone": "",
        "date_of_birth": "",
        "is_active": true,
        "date_joined": "2026-01-06T19:45:34.308186Z"
    }
}


## **1.3 Вход в систему**

POST http://127.0.0.1:8000/api/auth/login/

Headers:
Content-Type: application/json

Body:
{
  "email": "test_buyer_123@example.com",
  "password": "Test123456"
}

Result:
{
    "token": "ac4403d4769f118176",
    "user": {
        "id": 29,
        "email": "test_buyer_123@example.com",
        "first_name": "Тестовый",
        "last_name": "",
        "company": "",
        "position": "",
        "type": "buyer",
        "phone": "",
        "date_of_birth": "",
        "is_active": true,
        "date_joined": "2026-01-06T19:45:34.308186Z"
    }
}

# Проверка работы с контактами.

## **2.1 Добавление адреса доставки (Контакт)**

POST http://127.0.0.1:8000/api/auth/contacts/

Headers:
Content-Type: application/json
Authorization: Token "Токен из консоли Джанго"
Body:
{
  "city": "Ярославль",
  "street": "Нефтяников",
  "house": "15",
  "apartment": "42",
  "phone": "+79011234567",
  "contact_type": "shipping"
}

Result:
{
    "id": 4,
    "contact_type": "shipping",
    "city": "Ярославль",
    "street": "Нефтяников",
    "house": "15",
    "structure": "",
    "building": "",
    "apartment": "42",
    "description": "",
    "phone": "+79011234567"
}

## **2.2 Получение списка адресов доставки**

Нужно будет запомнить id, в дальнейшем понадобится

GET http://127.0.0.1:8000/api/auth/contacts/

Headers:
Authorization: Token "Так же вставляем токен из консоли"

Result:
[
    {
        "id": 4,
        "contact_type": "shipping",
        "city": "Москва",
        "street": "Тверская",
        "house": "15",
        "structure": "",
        "building": "",
        "apartment": "42",
        "description": "",
        "phone": "+79161234567"
    }
]

# Проверка каталога товаров

## **3.1 Получение списка магазинов**

GET http://127.0.0.1:8000/api/products/api/shops/

Headers:
Authorization: Token "Снова токен из консоли"

Result: У меня в базе уже два магазина, один из них импортирован из shop1.yaml, но об этом позже=)
[
    {
        "id": 1,
        "name": "Связной",
        "url": null,
        "state": true,
        "created_at": "2026-01-02T22:47:56.926963Z"
    },
    {
        "id": 4,
        "name": "eldoradodo",
        "url": null,
        "state": true,
        "created_at": "2026-01-05T17:52:30.548126Z"
    }
]


## **3.2 Получение списка категорий товаров всех магазинов**

GET http://127.0.0.1:8000/api/products/categories/

Headers:
Authorization: Token "Снова токен из консоли"

Result:

[
    {
        "id": 4,
        "name": "Телевизоры"
    },
    {
        "id": 1,
        "name": "Смартфоны"
    },
    {
        "id": 5,
        "name": "Разное"
    },
    {
        "id": 2,
        "name": "Аксессуары"
    },
    {
        "id": 3,
        "name": "Flash-накопители"
    }
]

## **3.3 Получение списка всех товаров**

GET http://127.0.0.1:8000/api/products/product-infos/

Headers:
Authorization: Token "Снова токен из консоли"

Result: JSON
{Список товаров с характеристиками, большой результат}

## **3.4 Фильтрация товаров по магазинам (по id, можно посмотреть id магазина при получении списка магазинов)**

GET http://127.0.0.1:8000/api/products/product-infos/?shop_id=4

Headers:
Authorization: Token "Снова токен из консоли"

Result:
[
    {
        "id": 16,
        "product": {
            "id": 16,
            "name": "iphone",
            "category": {
                "id": 5,
                "name": "Разное"
            },
            "description": "Товар магазина eldoradodo"
        },
        "shop": {
            "id": 4,
            "name": "eldoradodo",
            "url": null,
            "state": true,
            "created_at": "2026-01-05T17:52:30.548126Z"
        },
        "model": "14 PRO",
        "external_id": 1000,
        "quantity": 4,
        "price": "65000.00",
        "price_rrc": "71500.00",
        "parameters": []
    }
]

## **3.5 Поиск товара по названию**

GET http://127.0.0.1:8000/api/products/products/search/?search=iphone XS

Headers:
Authorization: Token "Снова токен из консоли"

Result:
[
    {
        "id": 1,
        "name": "Смартфон Apple iPhone XS Max 512GB (золотистый)",
        "category": {
            "id": 1,
            "name": "Смартфоны"
        },
        "description": "Товар магазина Связной"
    }
]


# Работа с корзиной

## **4.1 Получение корзины**

GET http://127.0.0.1:8000/api/carts/cart/my_cart/

Headers:
Authorization: Token "Снова токен из консоли"

Result:

{
    "id": 7,
    "items": [],
    "total_items": 0,
    "total_price": "0.00",
    "created_at": "2026-01-07T13:11:28.046976Z",
    "updated_at": "2026-01-07T13:11:28.046976Z"
}

## **4.2 Добавление товара в корзину**

POST http://127.0.0.1:8000/api/carts/cart/items/add/

Headers:
Authorization: Token "Снова токен из консоли"
Content-Type: application/json

Body:
{
  "product_info_id": 1,
  "quantity": 2
}

Result:
{
    "success": true,
    "message": "Товар добавлен в корзину",
    "data": {
        "id": 37,
        "product_info": {
            "id": 1,
            "product": {
                "id": 1,
                "name": "Смартфон Apple iPhone XS Max 512GB (золотистый)",
                "category": {
                    "id": 1,
                    "name": "Смартфоны"
                },
                "description": "Товар магазина Связной"
            },
            "shop": {
                "id": 1,
                "name": "Связной",
                "url": null,
                "state": true,
                "created_at": "2026-01-02T22:47:56.926963Z"
            },
            "model": "apple/iphone/xs-max",
            "external_id": 4216292,
            "quantity": 14,
            "price": "110000.00",
            "price_rrc": "116990.00",
            "parameters": [
                {
                    "parameter": {
                        "id": 3,
                        "name": "Встроенная память (Гб)"
                    },
                    "value": "512"
                },
                {
                    "parameter": {
                        "id": 1,
                        "name": "Диагональ (дюйм)"
                    },
                    "value": "6.5"
                },
                {
                    "parameter": {
                        "id": 2,
                        "name": "Разрешение (пикс)"
                    },
                    "value": "2688x1242"
                },
                {
                    "parameter": {
                        "id": 4,
                        "name": "Цвет"
                    },
                    "value": "золотистый"
                }
            ]
        },
        "quantity": 2,
        "total_price": "220000.00",
        "added_at": "2026-01-07T13:46:32.885042Z"
    }
}

## **4.3 Изменение количества товара в козине по id**

PATCH http://127.0.0.1:8000/api/carts/cart/items/37/

Headers:
Authorization: Token "Снова токен из консоли"
Content-Type: application/json

Body:
{
  "quantity": 3
}


Result:
{
    "id": 37,
    "product_info": {
        "id": 1,
        "product": {
            "id": 1,
            "name": "Смартфон Apple iPhone XS Max 512GB (золотистый)",
            "category": {
                "id": 1,
                "name": "Смартфоны"
            },
            "description": "Товар магазина Связной"
        },
        "shop": {
            "id": 1,
            "name": "Связной",
            "url": null,
            "state": true,
            "created_at": "2026-01-02T22:47:56.926963Z"
        },
        "model": "apple/iphone/xs-max",
        "external_id": 4216292,
        "quantity": 14,
        "price": "110000.00",
        "price_rrc": "116990.00",
        "parameters": [
            {
                "parameter": {
                    "id": 3,
                    "name": "Встроенная память (Гб)"
                },
                "value": "512"
            },
            {
                "parameter": {
                    "id": 1,
                    "name": "Диагональ (дюйм)"
                },
                "value": "6.5"
            },
            {
                "parameter": {
                    "id": 2,
                    "name": "Разрешение (пикс)"
                },
                "value": "2688x1242"
            },
            {
                "parameter": {
                    "id": 4,
                    "name": "Цвет"
                },
                "value": "золотистый"
            }
        ]
    },
    "quantity": 3,
    "total_price": "330000.00",
    "added_at": "2026-01-07T13:46:32.885042Z"
}

## **4.4 Удаление товара из корзины**

DELETE http://127.0.0.1:8000/api/carts/cart/items/37/

Headers:
Authorization: Token "Снова токен из консоли"

Result:
Пустой ответ, можно проверить корзину по пункту 4.1


# Оформление заказа

## **5.1 Оформление заказа из корзины.** Сначала нужно добавить товар в корзину п.4.2

Результат если не добавить товар в корзину -
{
    "error": "Корзина пуста"
}

POST http://127.0.0.1:8000/api/orders/orders/

Headers:
Authorization: Token "Снова токен из консоли"
Content-Type: application/json

Body: "Тут передаем адрес доставки"
{
  "contact_id": 4
}

Result:
{
    "id": 12,
    "status": "new",
    "contact": {
        "id": 4,
        "contact_type": "shipping",
        "city": "Москва",
        "street": "Тверская",
        "house": "15",
        "structure": "",
        "building": "",
        "apartment": "42",
        "description": "",
        "phone": "+79161234567"
    },
    "items": [
        {
            "id": 18,
            "product_info": {
                "id": 14,
                "product": {
                    "id": 14,
                    "name": "Vizio P-Series Quantum 65\" 4K UHD Smart TV",
                    "category": {
                        "id": 4,
                        "name": "Телевизоры"
                    },
                    "description": "Товар магазина Связной"
                },
                "shop": {
                    "id": 1,
                    "name": "Связной",
                    "url": null,
                    "state": true,
                    "created_at": "2026-01-02T22:47:56.926963Z"
                },
                "model": "vizio/p-series-quantum",
                "external_id": 123424576,
                "quantity": 4,
                "price": "1200.00",
                "price_rrc": "1299.00",
                "parameters": [
                    {
                        "parameter": {
                            "id": 6,
                            "name": "Resolution (pixels)"
                        },
                        "value": "3840x2160"
                    },
                    {
                        "parameter": {
                            "id": 5,
                            "name": "Screen Size (inches)"
                        },
                        "value": "65"
                    },
                    {
                        "parameter": {
                            "id": 10,
                            "name": "Smart TV"
                        },
                        "value": "True"
                    }
                ]
            },
            "quantity": 1,
            "price": "1200.00",
            "total_price": "1200.00"
        }
    ],
    "total_price": "1200.00",
    "total_items": 1,
    "created_at": "2026-01-07T15:46:18.539626Z",
    "updated_at": "2026-01-07T15:46:18.539626Z"
}

## **5.2 Получение списка заказов**

GET http://127.0.0.1:8000/api/orders/orders/

Headers:
Authorization: Token "Снова токен из консоли"

Result:
[
    {
        "id": 12,
        "status": "new",
        "contact": {
            "id": 4,
            "contact_type": "shipping",
            "city": "Москва",
            "street": "Тверская",
            "house": "15",
            "structure": "",
            "building": "",
            "apartment": "42",
            "description": "",
            "phone": "+79161234567"
        },
        "items": [
            {
                "id": 18,
                "product_info": {
                    "id": 14,
                    "product": {
                        "id": 14,
                        "name": "Vizio P-Series Quantum 65\" 4K UHD Smart TV",
                        "category": {
                            "id": 4,
                            "name": "Телевизоры"
                        },
                        "description": "Товар магазина Связной"
                    },
                    "shop": {
                        "id": 1,
                        "name": "Связной",
                        "url": null,
                        "state": true,
                        "created_at": "2026-01-02T22:47:56.926963Z"
                    },
                    "model": "vizio/p-series-quantum",
                    "external_id": 123424576,
                    "quantity": 4,
                    "price": "1200.00",
                    "price_rrc": "1299.00",
                    "parameters": [
                        {
                            "parameter": {
                                "id": 6,
                                "name": "Resolution (pixels)"
                            },
                            "value": "3840x2160"
                        },
                        {
                            "parameter": {
                                "id": 5,
                                "name": "Screen Size (inches)"
                            },
                            "value": "65"
                        },
                        {
                            "parameter": {
                                "id": 10,
                                "name": "Smart TV"
                            },
                            "value": "True"
                        }
                    ]
                },
                "quantity": 1,
                "price": "1200.00",
                "total_price": "1200.00"
            }
        ],
        "total_price": "1200.00",
        "total_items": 1,
        "created_at": "2026-01-07T15:46:18.539626Z",
        "updated_at": "2026-01-07T15:46:18.539626Z"
    }
]


## **5.3 Получение деталей заказа**

GET http://127.0.0.1:8000/api/orders/orders/12/

После /orders/{id} передаем id заказа

Headers:
Authorization: Token "Снова токен из консоли"

Result:
{
    "id": 12,
    "status": "new",
    "contact": {
        "id": 4,
        "contact_type": "shipping",
        "city": "Москва",
        "street": "Тверская",
        "house": "15",
        "structure": "",
        "building": "",
        "apartment": "42",
        "description": "",
        "phone": "+79161234567"
    },
    "items": [
        {
            "id": 18,
            "product_info": {
                "id": 14,
                "product": {
                    "id": 14,
                    "name": "Vizio P-Series Quantum 65\" 4K UHD Smart TV",
                    "category": {
                        "id": 4,
                        "name": "Телевизоры"
                    },
                    "description": "Товар магазина Связной"
                },
                "shop": {
                    "id": 1,
                    "name": "Связной",
                    "url": null,
                    "state": true,
                    "created_at": "2026-01-02T22:47:56.926963Z"
                },
                "model": "vizio/p-series-quantum",
                "external_id": 123424576,
                "quantity": 4,
                "price": "1200.00",
                "price_rrc": "1299.00",
                "parameters": [
                    {
                        "parameter": {
                            "id": 6,
                            "name": "Resolution (pixels)"
                        },
                        "value": "3840x2160"
                    },
                    {
                        "parameter": {
                            "id": 5,
                            "name": "Screen Size (inches)"
                        },
                        "value": "65"
                    },
                    {
                        "parameter": {
                            "id": 10,
                            "name": "Smart TV"
                        },
                        "value": "True"
                    }
                ]
            },
            "quantity": 1,
            "price": "1200.00",
            "total_price": "1200.00"
        }
    ],
    "total_price": "1200.00",
    "total_items": 1,
    "created_at": "2026-01-07T15:46:18.539626Z",
    "updated_at": "2026-01-07T15:46:18.539626Z"
}

## **5.4 Отмена заказа**

POST http://127.0.0.1:8000/api/orders/orders/12/cancel/

Headers:
Authorization: Token "Снова токен из консоли"

Result:

{
    "status": "Заказ отменен"
}

# Проверка функционала поставщика

## **6.1 Регистрация поставщика**

POST http://127.0.0.1:8000/api/auth/register/

Headers:
Content-Type: application/json

Body:
{
  "email": "test_supplier_123@example.com",
  "password": "Supplier123",
  "password2": "Supplier123",
  "first_name": "Тестовый",
  "last_name": "Поставщик",
  "type": "shop",
  "company": "Мой магазин",
  "position": "Директор",
  "phone": "+79167654321"
}

Result:
{
    "message": "Пользователь зарегистрирован. Проверьте электронную почту.",
    "user_id": 50,
    "email": "test_supplier_123@example.com",
    "site_name": "YaroslavShop",
    "note": "Email выведен в консоль Django (режим разработки)"
}

* В консоли сгенерирован токен для подтверждения регистрации

## **6.2 Подтверждение регистрации поставщика**

POST http://127.0.0.1:8000/api/auth/confirm-email/

Headers:
Content-Type: application/json

Body:
{
  "token": "Вставляем сюда токен из консоли Django"
}

Result:
{
    "message": "Email подтвержден успешно",
    "token": "46bbdd67396f51d0bb2e68db1f987db5e7c33166",
    "user": {
        "id": 30,
        "email": "test_supplier_123@example.com",
        "first_name": "Тестовый",
        "last_name": "Поставщик",
        "company": "Мой магазин",
        "position": "Директор",
        "type": "shop",
        "phone": "+79167654321",
        "date_of_birth": "",
        "is_active": true,
        "date_joined": "2026-01-07T16:09:18.427981Z"
    }
}

## **6.3 Вход в систему**

POST http://127.0.0.1:8000/api/auth/login/

Headers:
Content-Type: application/json

Body:
{
  "email": "test_supplier_123@example.com",
  "password": "Supplier123"
}

Result:
{    "token": "46bbdd67396f5143",    "user": {        "id": 30,        "email": "test_supplier_123@example.com",        "first_name": "Тестовый",        "last_name": "Поставщик",        "company": "Мой магазин",        "position": "Директор",        "type": "shop",        "phone": "+79167654321",        "date_of_birth": "",        "is_active": true,        "date_joined": "2026-01-07T16:09:18.427981Z"    }

## **6.4 Получение заказов поставщика**

GET http://127.0.0.1:8000/api/supplier/orders/

Headers:
Authorization: Token "Снова токен из консоли для поставщика"

Result:
[] Так как только что создали поставщика, заказов для него еще нет

## **6.5 Импорт товаров из файла YAML(netology_pd_diplom/data/shop1.yaml)**

При импорте меняется название магазина, которое указано в файле shop1.yaml

POST http://127.0.0.1:8000/api/products/api/supplier/upload-price/

Headers:
Authorization: Token "Снова токен из консоли для поставщика"

Body:
form-data
Key: file
Type: File
Value: выбираем файл из директории. В нашем случае netology_pd_diplom/data/shop1.yaml

Result:
{
    "message": "Прайс-лист успешно загружен",
    "shop_id": 5,
    "products_updated": 14
}

## **6.6 Смена статуса магазина (Выключаем/включаем прием заказов)**

POST http://127.0.0.1:8000/api/products/api/supplier/shop/

Headers:
Authorization: Token "Снова токен из консоли для поставщика"
Content-Type: application/json

Body:
raw
{
  "action": "toggle"
}

Result:
{
    "message": "Приём заказов выключен",
    "state": false
}

Чтобы включить прием заказов, необходимо выполнить запрос еще раз не меняя данные.

Result:
{
    "message": "Приём заказов включен",
    "state": true
}

## **6.7 Смена статуса заказа**

http://127.0.0.1:8000/api/supplier/orders/{id}}/update-status/ (Через id заказа)

POST http://127.0.0.1:8000/api/supplier/orders/15/update-status/

Headers:
Authorization: Token "Снова токен из консоли для поставщика"

Body:
x-www-form-urlencoded
Key: status
Value: confirmed 

Result:
{
    "success": true,
    "message": "Статус заказа обновлен",
    "data": {
        "order_id": 15,
        "old_status": "new",
        "new_status": "confirmed",
        "new_status_display": "Подтвержден"
    }
}

# Дополнительно

## **7.1 Сброс пароля**

POST http://127.0.0.1:8000/api/auth/password-reset/

Headers:
Content-Type: application/json

Body:
raw
{
  "email": "test_supplier_123@example.com"
}

Result:
{
    "message": "Инструкции по сбросу пароля отправлены на email"
}

## **7.2 Подтверждение сброса пароля**

POST http://127.0.0.1:8000/api/auth/password-reset-confirm/

Headers:
Content-Type: application/json


Body:
{
  "token": "токен_из_консоли_django"
  "password": "Новый пароль"
  "password2": "Новый пароль"
}

## **7.3 Смена пароля из профиля**

POST http://localhost:8000/api/auth/users/change_password/

Headers:
Content-Type: application/json
Headers:
Authorization: Token "Снова токен из консоли для поставщика"

Body:
raw
{
  "Текущий пароль": "Supplier1234567",
  "Новый пароль": "Supplier12345678"
}

Result:
{
    "message": "Пароль успешно изменен",
    "token": "d067bbf914bc87680308e0b6b8ae3190c3876a7f"
}

## **7.4 Выход из аккаунта**

POST http://127.0.0.1:8000/api/auth/logout/

Headers:
Authorization: Token "Снова токен из консоли"

Result:
{
    "message": "Вы успешно вышли из системы"
}
