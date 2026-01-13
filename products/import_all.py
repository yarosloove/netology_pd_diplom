import django
import yaml

try:
    django.setup()
except django.core.exceptions.ImproperlyConfigured:
    pass

from .models import Shop, Category, Product, ProductInfo, Parameter, ProductParameter


def import_shop_from_yaml(yaml_path, user=None):
    """Импорт товаров из YAML файла с возможностью указания пользователя"""
    print(f"Загрузка файла: {yaml_path}")

    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    shop_name = data['shop']
    print(f"Магазин: {shop_name}")

    if user and hasattr(user, 'shop'):
        try:
            shop = user.shop

            if shop.name != shop_name:
                shop.name = shop_name
                shop.save()
                print(f"Обновлено название магазина пользователя: {shop_name}")
            else:
                print(f"Используем существующий магазин пользователя: {shop_name}")
        except:

            shop = Shop.objects.create(
                name=shop_name,
                user=user,
                state=True,
                url=''
            )
            print(f"Создан новый магазин для пользователя: {shop_name}")
    else:

        shop, shop_created = Shop.objects.get_or_create(
            name=shop_name,
            defaults={
                'state': True,
                'url': '',
                'user': user if user else None
            }
        )

        if not shop_created and user and not shop.user:
            shop.user = user
            shop.save()
            print(f"Назначен пользователь магазину: {shop_name}")

    categories_data = data['categories']
    category_map = {}

    print(f"Импорт категорий ({len(categories_data)} шт.):")
    for cat_data in categories_data:
        cat_id = cat_data['id']
        cat_name = cat_data['name']

        category, cat_created = Category.objects.get_or_create(name=cat_name)
        category_map[cat_id] = category

        category.shops.add(shop)

        status = "создана" if cat_created else "существует"
        print(f"  {cat_name} ({status})")

    goods_data = data['goods']
    imported_count = 0
    updated_count = 0

    print(f"Импорт товаров ({len(goods_data)} шт.):")
    for i, good in enumerate(goods_data, 1):
        try:
            external_id = good['id']
            category_id = good['category']
            name = good['name']
            price = good['price']
            quantity = good['quantity']
            model = good.get('model', '')
            price_rrc = good.get('price_rrc', price)
            parameters = good.get('parameters', {})

            if category_id not in category_map:
                print(f"  {i}. Пропущен '{name}': категория {category_id} не найдена")
                continue

            category = category_map[category_id]

            product, prod_created = Product.objects.get_or_create(
                name=name,
                category=category,
                defaults={'description': f'Товар магазина {shop_name}'}
            )

            product_info, info_created = ProductInfo.objects.update_or_create(
                product=product,
                shop=shop,
                external_id=external_id,
                defaults={
                    'model': model,
                    'price': price,
                    'price_rrc': price_rrc,
                    'quantity': quantity
                }
            )

            for param_name, param_value in parameters.items():
                parameter, _ = Parameter.objects.get_or_create(name=param_name)
                ProductParameter.objects.update_or_create(
                    product_info=product_info,
                    parameter=parameter,
                    defaults={'value': str(param_value)}
                )

            if info_created:
                imported_count += 1
                status = "создан"
            else:
                updated_count += 1
                status = "обновлен"

            print(f"  {i}. {name[:40]}... ({status})")

        except Exception as e:
            print(f"  {i}. Ошибка: {str(e)[:50]}...")

    print(f"ИМПОРТ ЗАВЕРШЕН!")
    print(f"Магазин: {shop.name} (ID: {shop.id})")
    print(f"Категорий: {shop.categories.count()}")
    print(f"Товаров в магазине: {shop.product_infos.count()}")
    print(f"Импортировано новых: {imported_count}")
    print(f"Обновлено: {updated_count}")

    return {
        'shop': shop,
        'imported_count': imported_count,
        'updated_count': updated_count,
        'total_products': shop.product_infos.count(),
        'count': imported_count + updated_count
    }
