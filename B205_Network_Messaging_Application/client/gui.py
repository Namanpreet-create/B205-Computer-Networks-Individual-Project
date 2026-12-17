
import tkinter as tk
from tkinter import messagebox, filedialog
import threading
import queue
import base64
import binascii
import os
from pathlib import Path

from client.client import MessagingClient

from common.message_types import (
    TEXT_MESSAGE,
    DELIVERY_STATUS,
    ERROR_MESSAGE,
    MESSAGE_HISTORY,
    CONTACT_ADD,
    CONTACT_REMOVE,
    CONTACT_LIST,
    IMAGE_TRANSFER,
    IMAGE_TRANSFER_RESULT
)

from common.validators import validate_filename


# ============================================================
# APPLICATION THEME AND CONFIGURATION
# ============================================================

BG = "#F1F5FA"
WHITE = "#FFFFFF"
NAVY = "#142B4A"
BLUE = "#2457A7"
GREEN = "#21865B"
RED = "#C0392B"
TEXT = "#1E293B"
MUTED = "#718096"
BORDER = "#E2E8F0"

MAX_IMAGE_SIZE = 5 * 1024 * 1024

ALLOWED_IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp"
}


class MessagingGUI:

    def __init__(self, root):

        self.root = root
        self.root.title("B205 | Network Messenger")
        self.root.geometry("1100x720")
        self.root.minsize(850, 600)
        self.root.configure(bg=BG)

        self.client = None
        self.receiver_thread = None

        self.message_queue = queue.Queue()

        self.running = False
        self.closing = False
        self.after_id = None

        self.current_contact_id = None

        # Store received image paths and metadata.
        self.received_images = {}
        self.received_image_records = []

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.close_application
        )

        self.create_login_window()
        self.schedule_message_queue()

    # ========================================================
    # SAFE TKINTER CALLBACK MANAGEMENT
    # ========================================================

    def schedule_message_queue(self):

        if self.closing:
            return

        try:
            self.after_id = self.root.after(
                100,
                self.process_message_queue
            )

        except tk.TclError:
            self.after_id = None

    def cancel_message_queue(self):

        if self.after_id is not None:

            try:
                self.root.after_cancel(self.after_id)

            except tk.TclError:
                pass

            self.after_id = None

    # ========================================================
    # GENERAL UI HELPERS
    # ========================================================

    def clear_window(self):

        for widget in self.root.winfo_children():

            try:
                widget.destroy()

            except tk.TclError:
                pass

    def create_label(
        self,
        parent,
        text,
        size=11,
        color=TEXT,
        bold=False,
        bg=WHITE
    ):

        return tk.Label(
            parent,
            text=text,
            font=(
                "Segoe UI",
                size,
                "bold" if bold else "normal"
            ),
            fg=color,
            bg=bg
        )

    def create_button(
        self,
        parent,
        text,
        command,
        color=BLUE,
        width=15
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg=WHITE,
            activebackground=NAVY,
            activeforeground=WHITE,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            width=width,
            pady=10,
            bd=0
        )

    # ========================================================
    # LOGIN SCREEN
    # ========================================================

    def create_login_window(self):

        self.clear_window()

        self.root.geometry("550x650")

        outer = tk.Frame(
            self.root,
            bg=BG
        )

        outer.pack(
            expand=True,
            fill="both"
        )

        header = tk.Frame(
            outer,
            bg=NAVY,
            height=155
        )

        header.pack(
            fill="x",
            pady=(0, 25)
        )

        header.pack_propagate(False)

        self.create_label(
            header,
            "B205 MESSENGER",
            25,
            WHITE,
            True,
            NAVY
        ).pack(pady=(35, 5))

        self.create_label(
            header,
            "SECURE NETWORK COMMUNICATION PLATFORM",
            9,
            "#C5D5EA",
            True,
            NAVY
        ).pack()

        card = tk.Frame(
            outer,
            bg=WHITE,
            padx=45,
            pady=30,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        card.pack(
            padx=45,
            fill="both",
            expand=True
        )

        self.create_label(
            card,
            "Welcome Back",
            22,
            NAVY,
            True
        ).pack(anchor="w")

        self.create_label(
            card,
            "Sign in to access your private conversations.",
            10,
            MUTED
        ).pack(
            anchor="w",
            pady=(5, 25)
        )

        self.create_label(
            card,
            "USERNAME",
            9,
            TEXT,
            True
        ).pack(anchor="w")

        self.username_entry = tk.Entry(
            card,
            font=("Segoe UI", 12),
            relief="solid",
            bd=1
        )

        self.username_entry.pack(
            fill="x",
            ipady=10,
            pady=(7, 20)
        )

        self.create_label(
            card,
            "PASSWORD",
            9,
            TEXT,
            True
        ).pack(anchor="w")

        self.password_entry = tk.Entry(
            card,
            font=("Segoe UI", 12),
            show="*",
            relief="solid",
            bd=1
        )

        self.password_entry.pack(
            fill="x",
            ipady=10,
            pady=(7, 20)
        )

        self.create_button(
            card,
            "SIGN IN",
            self.login_user,
            BLUE,
            25
        ).pack(
            fill="x",
            pady=(5, 12)
        )

        self.create_button(
            card,
            "CREATE NEW ACCOUNT",
            self.register_user,
            NAVY,
            25
        ).pack(fill="x")

        self.create_label(
            card,
            "B205 Network Messaging Application",
            9,
            MUTED
        ).pack(pady=(25, 0))

        self.username_entry.focus_set()

    # ========================================================
    # SERVER CONNECTION
    # ========================================================

    def connect_to_server(self):

        self.client = MessagingClient()

        if not self.client.connect():

            self.client = None

            messagebox.showerror(
                "Connection Error",
                "Unable to connect to the messaging server."
            )

            return False

        return True

    # ========================================================
    # LOGIN
    # ========================================================

    def login_user(self):

        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:

            messagebox.showwarning(
                "Missing Information",
                "Enter your username and password."
            )

            return

        if not self.connect_to_server():
            return

        response = self.client.login(
            username,
            password
        )

        if response and response.get("status") == "success":

            self.open_chat_dashboard()

        else:

            error = (
                response.get("message", "Login failed.")
                if response else
                "No response received from server."
            )

            self.client.close_connection()
            self.client = None

            messagebox.showerror(
                "Login Failed",
                error
            )

    # ========================================================
    # REGISTRATION
    # ========================================================

    def register_user(self):

        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:

            messagebox.showwarning(
                "Missing Information",
                "Enter a username and password."
            )

            return

        if not self.connect_to_server():
            return

        response = self.client.register(
            username,
            password
        )

        if response and response.get("status") == "success":

            messagebox.showinfo(
                "Registration Successful",
                "Your account has been created."
            )

            self.open_chat_dashboard()

        else:

            error = (
                response.get("message", "Registration failed.")
                if response else
                "No response received from server."
            )

            self.client.close_connection()
            self.client = None

            messagebox.showerror(
                "Registration Failed",
                error
            )

    # ========================================================
    # CHAT DASHBOARD
    # ========================================================

    def open_chat_dashboard(self):

        self.clear_window()

        self.root.geometry("1100x720")

        self.running = True
        self.current_contact_id = None

        main = tk.Frame(
            self.root,
            bg=BG
        )

        main.pack(
            expand=True,
            fill="both"
        )

        # TOP HEADER

        header = tk.Frame(
            main,
            bg=NAVY,
            height=82
        )

        header.pack(fill="x")
        header.pack_propagate(False)

        brand = tk.Frame(
            header,
            bg=NAVY
        )

        brand.pack(
            side="left",
            padx=25,
            pady=15
        )

        self.create_label(
            brand,
            "B205 MESSENGER",
            19,
            WHITE,
            True,
            NAVY
        ).pack(anchor="w")

        self.create_label(
            brand,
            "PRIVATE NETWORK COMMUNICATION",
            8,
            "#C5D5EA",
            True,
            NAVY
        ).pack(anchor="w")

        self.create_button(
            header,
            "LOG OUT",
            self.logout_user,
            RED,
            12
        ).pack(
            side="right",
            padx=25,
            pady=18
        )

        # USER INFORMATION

        user_bar = tk.Frame(
            main,
            bg=WHITE,
            height=65
        )

        user_bar.pack(fill="x")
        user_bar.pack_propagate(False)

        user_info = tk.Frame(
            user_bar,
            bg=WHITE
        )

        user_info.pack(
            side="left",
            padx=25,
            pady=12
        )

        self.create_label(
            user_info,
            f"Welcome, {self.client.username}",
            12,
            NAVY,
            True
        ).pack(anchor="w")

        self.create_label(
            user_info,
            f"User ID: {self.client.user_id}",
            9,
            MUTED
        ).pack(anchor="w")

        self.status_label = self.create_label(
            user_bar,
            "● CONNECTED",
            10,
            GREEN,
            True
        )

        self.status_label.pack(
            side="right",
            padx=25
        )

        # CONTENT AREA

        content = tk.Frame(
            main,
            bg=BG,
            padx=20,
            pady=18
        )

        content.pack(
            expand=True,
            fill="both"
        )

        chat_card = tk.Frame(
            content,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        chat_card.pack(
            expand=True,
            fill="both"
        )

        # CHAT TITLE

        chat_header = tk.Frame(
            chat_card,
            bg=WHITE,
            padx=20,
            pady=15
        )

        chat_header.pack(fill="x")

        self.create_label(
            chat_header,
            "Private Messaging",
            17,
            NAVY,
            True
        ).pack(anchor="w")

        self.create_label(
            chat_header,
            "Send text messages, images and retrieve previous conversations.",
            9,
            MUTED
        ).pack(anchor="w", pady=(3, 0))

        tk.Frame(
            chat_card,
            bg=BORDER,
            height=1
        ).pack(fill="x")

        # CONTACT MANAGEMENT

        recipient_frame = tk.Frame(
            chat_card,
            bg="#F8FAFD",
            padx=20,
            pady=12
        )

        recipient_frame.pack(fill="x")

        self.create_label(
            recipient_frame,
            "CONTACT MANAGEMENT",
            10,
            NAVY,
            True,
            "#F8FAFD"
        ).grid(
            row=0,
            column=0,
            columnspan=5,
            sticky="w",
            pady=(0, 8)
        )

        self.create_label(
            recipient_frame,
            "USER ID",
            9,
            TEXT,
            True,
            "#F8FAFD"
        ).grid(
            row=1,
            column=0,
            sticky="w"
        )

        self.contact_entry = tk.Entry(
            recipient_frame,
            font=("Segoe UI", 10),
            width=12,
            relief="solid",
            bd=1
        )

        self.contact_entry.grid(
            row=1,
            column=1,
            padx=8,
            ipady=5
        )

        self.create_button(
            recipient_frame,
            "ADD CONTACT",
            self.add_contact,
            GREEN,
            13
        ).grid(
            row=1,
            column=2,
            padx=4
        )

        self.create_button(
            recipient_frame,
            "REMOVE",
            self.remove_contact,
            RED,
            10
        ).grid(
            row=1,
            column=3,
            padx=4
        )

        self.create_button(
            recipient_frame,
            "REFRESH",
            self.refresh_contacts,
            NAVY,
            10
        ).grid(
            row=1,
            column=4,
            padx=4
        )

        # CONTACT LIST

        self.create_label(
            recipient_frame,
            "YOUR CONTACTS",
            9,
            TEXT,
            True,
            "#F8FAFD"
        ).grid(
            row=2,
            column=0,
            sticky="w",
            pady=(12, 5)
        )

        self.contact_listbox = tk.Listbox(
            recipient_frame,
            height=3,
            font=("Segoe UI", 10),
            relief="solid",
            bd=1,
            selectbackground=BLUE,
            selectforeground=WHITE,
            exportselection=False
        )

        self.contact_listbox.grid(
            row=2,
            column=1,
            columnspan=4,
            sticky="ew",
            pady=(8, 5)
        )

        self.contact_listbox.bind(
            "<<ListboxSelect>>",
            self.select_contact
        )

        recipient_frame.grid_columnconfigure(
            4,
            weight=1
        )

        # RECIPIENT SELECTION

        self.create_label(
            recipient_frame,
            "RECIPIENT USER ID",
            9,
            TEXT,
            True,
            "#F8FAFD"
        ).grid(
            row=3,
            column=0,
            sticky="w",
            pady=(10, 0)
        )

        self.recipient_entry = tk.Entry(
            recipient_frame,
            font=("Segoe UI", 11),
            width=12,
            relief="solid",
            bd=1
        )

        self.recipient_entry.grid(
            row=3,
            column=1,
            padx=8,
            ipady=6,
            pady=(10, 0),
            sticky="w"
        )

        self.recipient_entry.bind(
            "<Return>",
            lambda event: self.load_chat_history()
        )

        self.load_chat_button = self.create_button(
            recipient_frame,
            "LOAD CHAT",
            self.load_chat_history,
            NAVY,
            12
        )

        self.load_chat_button.grid(
            row=3,
            column=2,
            padx=4,
            pady=(10, 0)
        )

        self.create_label(
            recipient_frame,
            "Select a contact or enter its ID.",
            9,
            MUTED,
            False,
            "#F8FAFD"
        ).grid(
            row=3,
            column=3,
            columnspan=2,
            sticky="w",
            padx=5,
            pady=(10, 0)
        )

        tk.Frame(
            chat_card,
            bg=BORDER,
            height=1
        ).pack(fill="x")

        # MESSAGE INPUT AREA

        input_container = tk.Frame(
            chat_card,
            bg=WHITE,
            height=75,
            padx=18,
            pady=10
        )

        input_container.pack(
            side="bottom",
            fill="x"
        )

        input_container.pack_propagate(False)

        self.message_entry = tk.Entry(
            input_container,
            font=("Segoe UI", 11),
            relief="solid",
            bd=1
        )

        self.message_entry.pack(
            side="left",
            expand=True,
            fill="x",
            ipady=10,
            padx=(0, 8)
        )

        self.message_entry.bind(
            "<Return>",
            lambda event: self.send_message()
        )

        self.attach_image_button = self.create_button(
            input_container,
            "ATTACH IMAGE",
            self.attach_image,
            GREEN,
            14
        )

        self.attach_image_button.pack(
            side="left",
            padx=(0, 8)
        )

        self.send_button = self.create_button(
            input_container,
            "SEND MESSAGE",
            self.send_message,
            BLUE,
            15
        )

        self.send_button.pack(
            side="right"
        )

        # CONVERSATION DISPLAY

        conversation_frame = tk.Frame(
            chat_card,
            bg="#F4F7FB",
            padx=15,
            pady=12
        )

        conversation_frame.pack(
            side="top",
            expand=True,
            fill="both"
        )

        self.chat_display = tk.Text(
            conversation_frame,
            font=("Segoe UI", 10),
            bg="#F4F7FB",
            fg=TEXT,
            wrap="word",
            relief="flat",
            padx=12,
            pady=12,
            state="disabled",
            spacing1=4,
            spacing3=7
        )

        scrollbar = tk.Scrollbar(
            conversation_frame,
            command=self.chat_display.yview
        )

        self.chat_display.configure(
            yscrollcommand=scrollbar.set
        )

        self.chat_display.pack(
            side="left",
            expand=True,
            fill="both"
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        self.chat_display.tag_config(
            "outgoing",
            foreground=BLUE,
            font=("Segoe UI", 10, "bold")
        )

        self.chat_display.tag_config(
            "incoming",
            foreground=GREEN,
            font=("Segoe UI", 10, "bold")
        )

        self.chat_display.tag_config(
            "system",
            foreground=MUTED,
            font=("Segoe UI", 9, "italic")
        )

        # FOOTER

        footer = tk.Frame(
            main,
            bg=BG,
            height=30
        )

        footer.pack(fill="x")

        self.create_label(
            footer,
            "B205 Network Messaging Application | TCP Communication",
            8,
            MUTED,
            False,
            BG
        ).pack(pady=5)

        self.display_message(
            "SYSTEM",
            "Select a contact or enter a recipient ID to load your conversation.",
            "system"
        )

        # BACKGROUND RECEIVER

        self.receiver_thread = threading.Thread(
            target=self.receive_messages,
            daemon=True
        )

        self.receiver_thread.start()

        self.refresh_contacts()

        self.message_entry.focus_set()

    # ========================================================
    # CONTACT MANAGEMENT
    # ========================================================

    def add_contact(self):

        if not self.client or not self.client.authenticated:
            return

        contact_value = self.contact_entry.get().strip()

        try:
            contact_id = int(contact_value)

            if contact_id <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Contact ID",
                "Enter a valid positive integer user ID."
            )

            return

        if contact_id == self.client.user_id:

            messagebox.showwarning(
                "Invalid Contact",
                "You cannot add yourself as a contact."
            )

            return

        if not self.client.connected:

            messagebox.showerror(
                "Connection Error",
                "You are disconnected from the server."
            )

            return

        result = self.client.add_contact(contact_id)

        if result:

            self.display_message(
                "SYSTEM",
                f"Contact request sent for User {contact_id}.",
                "system"
            )

            self.contact_entry.delete(0, "end")

        else:

            messagebox.showerror(
                "Contact Error",
                "Unable to send the contact request."
            )

    def remove_contact(self):

        if not self.client or not self.client.authenticated:
            return

        contact_value = self.contact_entry.get().strip()

        if not contact_value:
            contact_value = self.recipient_entry.get().strip()

        try:
            contact_id = int(contact_value)

            if contact_id <= 0:
                raise ValueError

        except ValueError:

            messagebox.showwarning(
                "Contact Required",
                "Select a contact or enter a valid contact ID."
            )

            return

        if contact_id == self.client.user_id:

            messagebox.showwarning(
                "Invalid Contact",
                "You cannot remove yourself."
            )

            return

        confirmed = messagebox.askyesno(
            "Remove Contact",
            f"Are you sure you want to remove User {contact_id}?"
        )

        if not confirmed:
            return

        result = self.client.remove_contact(contact_id)

        if result:

            self.display_message(
                "SYSTEM",
                f"Contact removal request sent for User {contact_id}.",
                "system"
            )

        else:

            messagebox.showerror(
                "Contact Error",
                "Unable to send the contact removal request."
            )

    def refresh_contacts(self):

        if not self.client or not self.client.authenticated:
            return

        if not self.client.connected:

            messagebox.showerror(
                "Connection Error",
                "You are disconnected from the server."
            )

            return

        result = self.client.request_contact_list()

        if result:

            self.display_message(
                "SYSTEM",
                "Contact list refresh requested.",
                "system"
            )

        else:

            messagebox.showerror(
                "Contact Error",
                "Unable to retrieve the contact list."
            )

    # ========================================================
    # SELECT CONTACT
    # ========================================================

    def select_contact(self, event=None):

        if not hasattr(self, "contact_listbox"):
            return

        selection = self.contact_listbox.curselection()

        if not selection:
            return

        selected_text = self.contact_listbox.get(
            selection[0]
        )

        try:
            contact_id = int(
                selected_text.rsplit("(ID: ", 1)[1].rstrip(")")
            )

        except (ValueError, IndexError):
            return

        self.contact_entry.delete(0, "end")
        self.contact_entry.insert(0, str(contact_id))

        self.recipient_entry.delete(0, "end")
        self.recipient_entry.insert(0, str(contact_id))

        self.load_chat_history()

    # ========================================================
    # DISPLAY CONTACT LIST
    # ========================================================

    def display_contact_list(self, response):

        if self.closing:
            return

        contacts = response.get("contacts", [])

        self.contact_listbox.delete(0, "end")

        if not contacts:

            self.contact_listbox.insert(
                "end",
                "No contacts available."
            )

            return

        for contact in contacts:

            username = contact.get(
                "username",
                "Unknown"
            )

            contact_id = contact.get("user_id")

            if contact_id is None:
                continue

            self.contact_listbox.insert(
                "end",
                f"{username} (ID: {contact_id})"
            )

    # ========================================================
    # CLEAR CONVERSATION DISPLAY
    # ========================================================

    def clear_chat_display(self):

        if self.closing:
            return

        try:
            self.chat_display.configure(state="normal")
            self.chat_display.delete("1.0", "end")
            self.chat_display.configure(state="disabled")

        except (tk.TclError, AttributeError):
            pass

    # ========================================================
    # DISPLAY MESSAGES
    # ========================================================

    def display_message(
        self,
        sender,
        content,
        tag="system"
    ):

        if self.closing:
            return

        try:
            self.chat_display.configure(state="normal")

            self.chat_display.insert(
                "end",
                f"{sender}\n",
                tag
            )

            self.chat_display.insert(
                "end",
                f"{content}\n\n"
            )

            self.chat_display.configure(state="disabled")
            self.chat_display.see("end")

        except (tk.TclError, AttributeError):
            pass

    # ========================================================
    # IMAGE TRANSFER: SELECT AND SEND
    # ========================================================

    def attach_image(self):

        if not self.client or not self.client.authenticated:
            return

        if not self.client.connected:

            messagebox.showerror(
                "Connection Error",
                "You are disconnected from the server."
            )

            return

        recipient_value = self.recipient_entry.get().strip()

        try:
            receiver_id = int(recipient_value)

            if receiver_id <= 0:
                raise ValueError

        except ValueError:

            messagebox.showwarning(
                "Recipient Required",
                "Enter or select a valid recipient before attaching an image."
            )

            return

        if receiver_id == self.client.user_id:

            messagebox.showwarning(
                "Invalid Recipient",
                "You cannot send an image to yourself."
            )

            return

        image_path = filedialog.askopenfilename(
            title="Select an Image",
            filetypes=[
                (
                    "Supported Images",
                    "*.png *.jpg *.jpeg *.gif *.webp"
                ),
                ("PNG Images", "*.png"),
                ("JPEG Images", "*.jpg *.jpeg"),
                ("GIF Images", "*.gif"),
                ("WEBP Images", "*.webp")
            ]
        )

        if not image_path:
            return

        selected_path = Path(image_path)

        if selected_path.suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:

            messagebox.showerror(
                "Unsupported Image",
                "Select a PNG, JPG, JPEG, GIF or WEBP image."
            )

            return

        try:
            file_size = selected_path.stat().st_size

        except OSError:

            messagebox.showerror(
                "File Error",
                "Unable to access the selected image."
            )

            return

        if file_size <= 0 or file_size > MAX_IMAGE_SIZE:

            messagebox.showerror(
                "Image Size Error",
                "The selected image must be between 1 byte and 5 MB."
            )

            return

        confirmed = messagebox.askyesno(
            "Send Image",
            (
                f"Send this image?\n\n"
                f"File: {selected_path.name}\n"
                f"Size: {file_size / 1024:.2f} KB\n"
                f"Recipient ID: {receiver_id}"
            )
        )

        if not confirmed:
            return

        result = self.client.send_image(
            receiver_id,
            str(selected_path)
        )

        if result:

            self.current_contact_id = receiver_id

            self.display_message(
                "YOU",
                f"Image transfer requested: {selected_path.name}",
                "outgoing"
            )

        else:

            messagebox.showerror(
                "Image Transfer Error",
                "Unable to send the image-transfer request."
            )


    # VALIDATE RECEIVED IMAGE


    def validate_received_image(self, filename, image_bytes):

        extension = Path(filename).suffix.lower()

        if extension not in ALLOWED_IMAGE_EXTENSIONS:
            return False

        if not image_bytes:
            return False

        if len(image_bytes) > MAX_IMAGE_SIZE:
            return False

        signatures = {
            ".png": image_bytes.startswith(
                b"\x89PNG\r\n\x1a\n"
            ),

            ".jpg": image_bytes.startswith(
                b"\xff\xd8\xff"
            ),

            ".jpeg": image_bytes.startswith(
                b"\xff\xd8\xff"
            ),

            ".gif": image_bytes.startswith(
                (b"GIF87a", b"GIF89a")
            ),

            ".webp": (
                len(image_bytes) >= 12
                and image_bytes.startswith(b"RIFF")
                and image_bytes[8:12] == b"WEBP"
            )
        }

        return signatures.get(extension, False)


    # SAVE RECEIVED IMAGE


    def save_received_image(self, response):

        filename = response.get("filename")
        image_data = response.get("image_data")
        file_id = response.get("file_id", "received")

        if not isinstance(filename, str):
            return None

        if not validate_filename(filename):
            return None

        if not isinstance(image_data, str):
            return None

        try:
            image_bytes = base64.b64decode(
                image_data,
                validate=True
            )

        except (binascii.Error, ValueError):
            return None

        if not self.validate_received_image(
            filename,
            image_bytes
        ):
            return None

        image_directory = (
            Path(__file__).resolve().parent.parent
            / "downloads"
            / "received_images"
        )

        safe_filename = f"{file_id}_{Path(filename).name}"

        image_path = image_directory / safe_filename

        try:
            image_directory.mkdir(
                parents=True,
                exist_ok=True
            )

            with image_path.open("xb") as image_file:
                image_file.write(image_bytes)

        except FileExistsError:

            image_path = image_directory / (
                f"{file_id}_{os.urandom(4).hex()}_"
                f"{Path(filename).name}"
            )

            try:
                with image_path.open("xb") as image_file:
                    image_file.write(image_bytes)

            except OSError:
                return None

        except OSError:
            return None

        self.received_images[str(file_id)] = str(image_path)

        return image_path


    # OPEN RECEIVED IMAGE


    def open_received_image(self, image_path):

        image_path = Path(image_path)

        if not image_path.is_file():

            messagebox.showerror(
                "Image Not Found",
                "The received image file could not be found."
            )

            return

        try:
            os.startfile(str(image_path))

        except OSError as error:

            messagebox.showerror(
                "Unable to Open Image",
                str(error)
            )


    # DISPLAY IMAGE RECORD WITH OPEN BUTTON


    def display_image_record(self, sender_name, image_path):

        if self.closing:
            return

        self.display_message(
            sender_name,
            f"Received image: {Path(image_path).name}",
            "incoming"
        )

        open_button = tk.Button(
            self.chat_display,
            text="OPEN IMAGE",
            command=lambda path=image_path: self.open_received_image(path),
            bg=GREEN,
            fg=WHITE,
            activebackground=NAVY,
            activeforeground=WHITE,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=5
        )

        try:
            self.chat_display.configure(state="normal")

            self.chat_display.window_create(
                "end",
                window=open_button
            )

            self.chat_display.insert(
                "end",
                "\n\n"
            )

            self.chat_display.configure(state="disabled")
            self.chat_display.see("end")

        except tk.TclError:
            pass


    # DISPLAY RECEIVED IMAGE


    def display_received_image(self, response):

        sender_id = response.get("sender_id")

        if not self.client or not self.client.authenticated:
            return

        image_path = self.save_received_image(response)

        if image_path is None:

            self.display_message(
                "SYSTEM",
                "An incoming image was received but could not be saved or validated.",
                "system"
            )

            return

        sender_name = response.get(
            "sender_username",
            f"User {sender_id}"
        )

        image_record = {
            "sender_id": sender_id,
            "sender_name": sender_name,
            "image_path": str(image_path)
        }

        # Retain the record for the current GUI session.
        self.received_image_records.append(image_record)

        if sender_id == self.current_contact_id:

            self.display_image_record(
                sender_name,
                image_path
            )

        else:

            self.display_message(
                "NEW IMAGE",
                (
                    f"Received an image from {sender_name}: "
                    f"{image_path.name}. "
                    "Load this contact's conversation to view it."
                ),
                "system"
            )


    # LOAD CONVERSATION HISTORY


    def load_chat_history(self):

        if self.closing:
            return

        if not self.client or not self.client.authenticated:
            return

        recipient_value = self.recipient_entry.get().strip()

        if not recipient_value:

            messagebox.showwarning(
                "Recipient Required",
                "Enter the contact's user ID."
            )

            self.recipient_entry.focus_set()
            return

        try:
            contact_id = int(recipient_value)

            if contact_id <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Contact ID",
                "Contact ID must be a positive integer."
            )

            return

        if contact_id == self.client.user_id:

            messagebox.showwarning(
                "Invalid Contact",
                "You cannot load a conversation with yourself."
            )

            return

        if not self.client.connected:

            messagebox.showerror(
                "Connection Error",
                "You are disconnected from the server."
            )

            return

        self.current_contact_id = contact_id

        self.clear_chat_display()

        self.display_message(
            "SYSTEM",
            f"Loading conversation with User {contact_id}...",
            "system"
        )

        sent = self.client.request_message_history(
            contact_id
        )

        if not sent:

            self.display_message(
                "SYSTEM",
                "Unable to send the conversation-history request.",
                "system"
            )


    # DISPLAY RETRIEVED HISTORY


    def display_conversation_history(self, response):

        if self.closing:
            return

        contact_id = response.get("contact_user_id")

        if contact_id != self.current_contact_id:
            return

        messages = response.get("messages", [])

        self.clear_chat_display()

        self.display_message(
            "SYSTEM",
            f"Conversation history with User {contact_id}",
            "system"
        )

        if not messages:

            self.display_message(
                "SYSTEM",
                "No previous text messages found.",
                "system"
            )

        else:

            for message in messages:

                sender_id = message.get("sender_id")

                if sender_id == self.client.user_id:

                    sender = "YOU"
                    tag = "outgoing"

                else:

                    sender = f"USER {sender_id}"
                    tag = "incoming"

                content = message.get(
                    "message_content",
                    message.get("content", "")
                )

                timestamp = message.get(
                    "timestamp",
                    ""
                )

                message_type = message.get(
                    "message_type",
                    "TEXT"
                )

                delivery_status = message.get(
                    "delivery_status",
                    "UNKNOWN"
                )

                try:
                    self.chat_display.configure(state="normal")

                    self.chat_display.insert(
                        "end",
                        f"{sender}\n",
                        tag
                    )

                    self.chat_display.insert(
                        "end",
                        f"{content}\n"
                    )

                    self.chat_display.insert(
                        "end",
                        (
                            f"Type: {message_type} | "
                            f"Status: {delivery_status}\n"
                        ),
                        "system"
                    )

                    if timestamp:

                        self.chat_display.insert(
                            "end",
                            f"Time: {timestamp}\n\n",
                            "system"
                        )

                    else:
                        self.chat_display.insert("end", "\n")

                    self.chat_display.configure(state="disabled")

                except tk.TclError:
                    return

        # Restore locally received images associated with this contact.
        # This applies to images received during the current GUI session.

        for image_record in self.received_image_records:

            if image_record.get("sender_id") == contact_id:

                image_path = Path(
                    image_record.get("image_path", "")
                )

                if image_path.is_file():

                    self.display_image_record(
                        image_record.get(
                            "sender_name",
                            f"User {contact_id}"
                        ),
                        image_path
                    )

        try:
            self.chat_display.see("end")

        except tk.TclError:
            pass


    # SEND TEXT MESSAGE


    def send_message(self):

        if self.closing:
            return

        if not self.client or not self.client.authenticated:
            return

        recipient_value = self.recipient_entry.get().strip()
        content = self.message_entry.get().strip()

        if not recipient_value:

            messagebox.showwarning(
                "Recipient Required",
                "Enter the recipient's user ID."
            )

            self.recipient_entry.focus_set()
            return

        try:
            recipient_id = int(recipient_value)

            if recipient_id <= 0:
                raise ValueError

        except ValueError:

            messagebox.showerror(
                "Invalid Recipient",
                "Recipient ID must be a positive integer."
            )

            return

        if recipient_id == self.client.user_id:

            messagebox.showwarning(
                "Invalid Recipient",
                "You cannot send a message to yourself."
            )

            return

        if not content:
            return

        if not self.client.connected:

            messagebox.showerror(
                "Connection Error",
                "You are disconnected from the server."
            )

            return

        result = self.client.send_text_message(
            recipient_id,
            content
        )

        if result:

            self.current_contact_id = recipient_id

            self.display_message(
                "YOU",
                content,
                "outgoing"
            )

            self.message_entry.delete(0, "end")

        else:

            messagebox.showerror(
                "Sending Error",
                "Unable to send the message."
            )


    # BACKGROUND MESSAGE RECEIVER


    def receive_messages(self):

        client = self.client

        while self.running and client is not None:

            if not client.connected:
                break

            try:
                response = client.receive_response()

            except (OSError, ConnectionError) as error:

                self.message_queue.put({
                    "type": "CONNECTION_CLOSED",
                    "message": str(error)
                })

                break

            except Exception as error:

                self.message_queue.put({
                    "type": "CONNECTION_CLOSED",
                    "message": str(error)
                })

                break

            if response is None:

                if not client.connected:
                    break

                continue

            if isinstance(response, dict):
                self.message_queue.put(response)

        self.message_queue.put({
            "type": "CONNECTION_CLOSED"
        })


    # PROCESS SERVER RESPONSES


    def process_message_queue(self):

        if self.closing:
            return

        try:

            while True:

                response = self.message_queue.get_nowait()

                message_type = response.get("type")

                # INCOMING PRIVATE TEXT MESSAGE

                if message_type == TEXT_MESSAGE:

                    sender_id = response.get("sender_id")

                    if sender_id == self.current_contact_id:

                        sender = response.get(
                            "sender_username",
                            f"User {sender_id}"
                        )

                        content = response.get(
                            "content",
                            ""
                        )

                        self.display_message(
                            sender,
                            content,
                            "incoming"
                        )

                # INCOMING IMAGE

                elif message_type == IMAGE_TRANSFER:

                    self.display_received_image(response)

                # IMAGE TRANSFER RESULT

                elif message_type == IMAGE_TRANSFER_RESULT:

                    status = response.get("status")

                    message = response.get(
                        "message",
                        "Image transfer response received."
                    )

                    self.display_message(
                        "IMAGE TRANSFER",
                        message,
                        "system"
                    )

                    if status == "success":

                        self.display_message(
                            "SYSTEM",
                            (
                                "Image transfer status: "
                                f"{response.get('transfer_status', 'UNKNOWN')}"
                            ),
                            "system"
                        )

                    else:

                        messagebox.showerror(
                            "Image Transfer Failed",
                            message
                        )

                # CONVERSATION HISTORY

                elif message_type == MESSAGE_HISTORY:

                    if response.get("status") == "success":

                        self.display_conversation_history(
                            response
                        )

                    else:

                        self.display_message(
                            "SYSTEM",
                            response.get(
                                "message",
                                "Unable to retrieve conversation history."
                            ),
                            "system"
                        )

                # CONTACT ADDED

                elif message_type == CONTACT_ADD:

                    if response.get("status") == "success":

                        contact = response.get("contact") or {}

                        username = contact.get(
                            "username",
                            "Unknown"
                        )

                        contact_id = contact.get("user_id")

                        self.display_message(
                            "SYSTEM",
                            (
                                f"Contact added: {username} "
                                f"(ID: {contact_id})."
                            ),
                            "system"
                        )

                        self.refresh_contacts()

                    else:

                        self.display_message(
                            "SERVER ERROR",
                            response.get(
                                "message",
                                "Unable to add contact."
                            ),
                            "system"
                        )

                # CONTACT REMOVED

                elif message_type == CONTACT_REMOVE:

                    if response.get("status") == "success":

                        contact_id = response.get(
                            "contact_user_id"
                        )

                        self.display_message(
                            "SYSTEM",
                            f"Contact {contact_id} removed successfully.",
                            "system"
                        )

                        if self.current_contact_id == contact_id:

                            self.current_contact_id = None
                            self.clear_chat_display()

                            self.display_message(
                                "SYSTEM",
                                "The selected contact has been removed.",
                                "system"
                            )

                        self.refresh_contacts()

                    else:

                        self.display_message(
                            "SERVER ERROR",
                            response.get(
                                "message",
                                "Unable to remove the contact."
                            ),
                            "system"
                        )

                # CONTACT LIST RECEIVED

                elif message_type == CONTACT_LIST:

                    if response.get("status") == "success":

                        self.display_contact_list(response)

                    else:

                        self.display_message(
                            "SERVER ERROR",
                            response.get(
                                "message",
                                "Unable to retrieve contacts."
                            ),
                            "system"
                        )

                # MESSAGE DELIVERY STATUS

                elif message_type == DELIVERY_STATUS:

                    status = response.get(
                        "delivery_status",
                        "UNKNOWN"
                    )

                    self.display_message(
                        "DELIVERY STATUS",
                        (
                            f"Message {response.get('message_id')} "
                            f"- {status}"
                        ),
                        "system"
                    )

                # GENERAL SERVER ERROR

                elif message_type == ERROR_MESSAGE:

                    self.display_message(
                        "SERVER ERROR",
                        response.get(
                            "message",
                            "Unknown server error."
                        ),
                        "system"
                    )

                # CONNECTION CLOSED

                elif message_type == "CONNECTION_CLOSED":

                    try:

                        if self.status_label.winfo_exists():

                            self.status_label.config(
                                text="● DISCONNECTED",
                                fg=RED
                            )

                    except (tk.TclError, AttributeError):
                        pass

        except queue.Empty:
            pass

        except tk.TclError:
            return

        if not self.closing:
            self.schedule_message_queue()


    # LOGOUT


    def logout_user(self):

        if self.closing:
            return

        self.running = False

        client = self.client
        self.client = None

        if client:

            try:
                client.disconnect()

            except (OSError, ConnectionError):
                pass

        self.receiver_thread = None
        self.current_contact_id = None

        self.create_login_window()


    # CLOSE APPLICATION


    def close_application(self):

        if self.closing:
            return

        self.closing = True
        self.running = False

        self.cancel_message_queue()

        client = self.client
        self.client = None

        if client:

            try:
                client.disconnect()

            except (OSError, ConnectionError):
                pass

        try:
            self.root.destroy()

        except tk.TclError:
            pass


# APPLICATION ENTRY POINT


if __name__ == "__main__":

    root = tk.Tk()

    application = MessagingGUI(root)

    root.mainloop()
