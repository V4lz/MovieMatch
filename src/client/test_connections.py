
from connections import DatabaseConnections


def main():
    databases = DatabaseConnections()

    try:
        databases.connect_all()

    except Exception as error:
        print(f"\nConnection error: {error}")

    finally:
        databases.close_all()


if __name__ == "__main__":
    main()
