"""Lecture 2.2: a function, a class and error handling. New in 3.2: six-digit numbers from the sales history."""


def find_order_number(message):
    """Return the first number with five or six digits in a message."""
    for word in message.split():
        word = word.strip(".,!?#")
        if word.isdigit() and len(word) in (5, 6):
            return int(word)
    raise ValueError("no order number found")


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
