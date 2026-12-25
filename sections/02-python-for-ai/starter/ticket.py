"""Lecture 2.2: a function, a class and error handling."""


def find_order_number(message):
    """Return the first five-digit number in a message."""
    # TODO 1: split the message into words and remove .,!?# from each word
    # TODO 2: return the word as an int if it is a number with five digits
    raise ValueError("no order number found")


class Ticket:
    """One customer message on its way through the help desk."""

    def __init__(self, customer, message):
        self.customer = customer
        self.message = message
        self.order_id = None
        self.status = "new"

    def read_message(self):
        # TODO 3: try to find the order number and set the status to "ready"
        # TODO 4: on a ValueError, set the status to "needs a question"
        pass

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
