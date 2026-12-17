
import tkinter as tk
import logging

from client.gui import MessagingGUI


def main():


    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        filename="logs/application.log",
        filemode="a"
    )

    root = tk.Tk()
    application = MessagingGUI(root)

    root.mainloop()


if __name__ == "__main__":
    main()
