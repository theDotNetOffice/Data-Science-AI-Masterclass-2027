"""Lecture 2.1: variables, dictionaries, lists and loops on real order rows."""

# 1. Variables: a name for one value
customer = "Meera"
quantity = 2
price = 12.75
delivered = True

print(customer, "ordered", quantity)
print(type(customer), type(quantity), type(price), type(delivered))

# 2. A dictionary: one order, every value has a label
order = {
    "order_id": 10482,
    "customer": "Meera",
    "item": "Tea cup",
    "quantity": 2,
    "price": 12.75,
    "status": "delivered",
}

total = order["quantity"] * order["price"]
print(f"{order['customer']} paid {total:.2f} for order {order['order_id']}")

# 3. A list: many orders in a row
orders = [
    {"order_id": 10480, "customer": "Asha", "quantity": 1, "price": 18.50, "status": "delivered"},
    {"order_id": 10481, "customer": "Tom", "quantity": 1, "price": 24.00, "status": "delivered"},
    {"order_id": 10482, "customer": "Meera", "quantity": 2, "price": 12.75, "status": "delivered"},
    {"order_id": 10483, "customer": "Leo", "quantity": 4, "price": 3.20, "status": "in transit"},
    {"order_id": 10484, "customer": "Sara", "quantity": 1, "price": 9.90, "status": "cancelled"},
]

print("Orders:", len(orders))
print("First customer:", orders[0]["customer"])

# 4. A loop: the same steps for every order
shop_total = 0

for order in orders:
    if order["status"] == "cancelled":
        print(order["order_id"], "cancelled, not counted")
    else:
        total = order["quantity"] * order["price"]
        shop_total = shop_total + total
        print(order["order_id"], f"{total:.2f}")

print(f"Shop total: {shop_total:.2f}")
