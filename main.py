
from database import init_db
import gui


def main():
    init_db()
    gui.run()


if __name__ == "__main__":
    main()