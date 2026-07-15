from pprint import pprint

from state import list_events, list_payments


def main():
    print("Payments:")
    pprint(list_payments())

    print("\nEvents:")
    pprint(list_events())


if __name__ == "__main__":
    main()
