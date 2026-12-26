"""Lecture 2.2: a function, a class and error handling. New in 6.2: a regular expression finds the order number."""
from text_steps import order_number_in


def find_order_number(message):
    """Return the order number in a message."""
    number = order_number_in(message)
    if number is None:
        raise ValueError("no order number found")
    return number


class Ticket:
    """One customer message on its way through the help desk."""

    def __init__(self, customer, message):
        self.customer = customer
        self.message = message
        self.order_id = None
        self.status = "new"

    def read_message(self):
        try:
            self.order_id = find_order_number(self.message)
            self.status = "ready"
        except ValueError as error:
            self.status = "needs a question"
            print(f"{self.customer}: {error}")

    def __str__(self):
        return f"[{self.status}] {self.customer}, order {self.order_id}"


if __name__ == "__main__":
    first = Ticket("Meera", "Order 10482 arrived with a broken cup. I want my money back.")
    print(first)
    first.read_message()
    print(first)

    second = Ticket("Tom", "My clock is too loud. Can I return it?")
    second.read_message()
    print(second)
