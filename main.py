import os
import sys
import tempfile
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import qrcode
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageOps

# ---------- Card size: 54 x 86 mm at 300 DPI ----------
DPI = 300
MM = DPI / 25.4
W = int(54 * MM)
H = int(86 * MM)

BLUE = (0, 94, 170)
DARK = (10, 40, 90)
WHITE = (255, 255, 255)
LIGHT = (238, 244, 250)

SCHOOL_NAME = "ZAID PUBLIC HIGHER SECONDARY SCHOOL"
SCHOOL_SUB = "ESTD 1998 - TOBA TEK SINGH"
FOOTER_1 = "This card is property of ZAID PUBLIC HIGHER SECONDARY SCHOOL."
FOOTER_2 = "If found, please return to school office."


def font(size, bold=False):
    if bold:
        names = ["arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf"]
    else:
        names = ["arial.ttf", "Arial.ttf", "DejaVuSans.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except Exception:
            continue
    return ImageFont.load_default()


def center_text(d, y, text, f, fill):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def fit_font(d, text, max_w, start, bold=True):
    size = start
    while size > 10:
        f = font(size, bold)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return font(10, bold)


def build_card(data, photo_path=None, logo_path=None):
    img = Image.new("RGB", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # Top blue header
    d.rectangle([0, 0, W, 130], fill=BLUE)
    f1 = fit_font(d, SCHOOL_NAME, W - 40, 30)
    center_text(d, 38, SCHOOL_NAME, f1, WHITE)
    center_text(d, 82, SCHOOL_SUB, font(19, True), WHITE)

    # Light background
    d.rectangle([0, 130, W, H - 190], fill=LIGHT)

    # Optional logo and title
    y = 150
    if logo_path and os.path.exists(logo_path):
        logo = Image.open(logo_path).convert("RGBA")
        logo.thumbnail((90, 90))
        img.paste(logo, (30, y), logo)
    center_text(d, y + 28, "STAFF IDENTIFICATION CARD", font(27, True), DARK)

    # Photo
    px, py, pw, ph = (W - 300) // 2, 255, 300, 360
    if photo_path and os.path.exists(photo_path):
        p = Image.open(photo_path).convert("RGB")
        p = ImageOps.fit(p, (pw, ph), Image.LANCZOS, centering=(0.5, 0.35))
        mask = Image.new("L", (pw, ph), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], 24, fill=255)
        img.paste(p, (px, py), mask)
    else:
        d.rounded_rectangle([px, py, px + pw, py + ph], 24, fill=(200, 210, 222))
        center_text(d, py + ph // 2 - 10, "PHOTO", font(26, True), WHITE)

    # Name and designation
    name = data["name"].upper() or "NAME"
    fn = fit_font(d, name, W - 50, 48)
    center_text(d, 630, name, fn, DARK)
    center_text(d, 695, "DESIGNATION:", font(18), DARK)
    desig = data["designation"].upper()
    fd = fit_font(d, desig, W - 50, 32)
    center_text(d, 720, desig, fd, DARK)

    d.line([30, 775, W - 30, 775], fill=(170, 185, 205), width=2)

    # Two columns of details
    lab = font(15)
    val = font(19, True)
    xL, xR = 30, W // 2 + 15
    colw = W // 2 - 40

    def field(x, y, label, value):
        d.text((x, y), label, font=lab, fill=DARK)
        v = value
        f = val
        size = 19
        while d.textlength(v, font=f) > colw and size > 11:
            size -= 1
            f = font(size, True)
        d.text((x, y + 20), v, font=f, fill=(0, 0, 0))

    field(xL, 790, "EMPLOYEE ID:", data["emp_id"])
    field(xL, 850, "DOB:", data["dob"])
    field(xL, 910, "CONTACT:", data["phone"])

    field(xR, 790, "BLOOD GROUP:", data["blood"])
    field(xR, 850, "LOCATION:", data["location"])
    field(xR, 910, "EMAIL:", data["email"])

    # Bottom blue strip
    d.rectangle([0, H - 150, W, H - 95], fill=BLUE)
    d.text((30, H - 132), "ISSUE: " + data["issue"], font=font(16, True), fill=WHITE)
    d.text((250, H - 132), "VALID UNTIL: " + data["valid"], font=font(16, True), fill=WHITE)

    # QR code
    qr_text = data["name"] + "|" + data["emp_id"] + "|" + data["designation"] + "|" + data["phone"]
    qr = qrcode.make(qr_text).convert("RGB").resize((70, 70))
    img.paste(qr, (W - 100, H - 148))

    # Footer
    d.rectangle([0, H - 95, W, H], fill=LIGHT)
    center_text(d, H - 82, FOOTER_1, font(12), DARK)
    center_text(d, H - 62, FOOTER_2, font(12), DARK)

    return img


class App(tk.Tk):
    def _init_(self):
        super()._init_()
        self.title("Staff ID Card Maker")
        self.geometry("1000x720")
        self.photo_path = None
        self.logo_path = None
        self.card = None

        left = ttk.Frame(self, padding=12)
        left.pack(side="left", fill="y")
        right = ttk.Frame(self, padding=12)
        right.pack(side="right", fill="both", expand=True)

        self.vars = {}
        fields = [
            ("name", "Name", "REHMAN ALI"),
            ("designation", "Designation", "IT MANAGER"),
            ("emp_id", "Employee ID", "ZPHS-2024-0147"),
            ("blood", "Blood Group", "B+"),
            ("dob", "Date of Birth", "12 MAR 1990"),
            ("phone", "Contact", "+92 300 1234567"),
            ("email", "Email", "it.manager@zaidphss.edu.pk"),
            ("location", "Location", "CHAK NO 327 GB, TOBA TEK SINGH"),
            ("issue", "Issue Date", "15 JAN 2024"),
            ("valid", "Valid Until", "31 DEC 2026"),
        ]
        for i, (key, label, default) in enumerate(fields):
            ttk.Label(left, text=label).grid(row=i, column=0, sticky="w", pady=3)
            v = tk.StringVar(value=default)
            self.vars[key] = v
            ttk.Entry(left, textvariable=v, width=34).grid(row=i, column=1, pady=3)

        r = len(fields)
        ttk.Button(left, text="Choose Photo", command=self.pick_photo).grid(row=r, column=0, columnspan=2, sticky="ew", pady=(10, 2))
        ttk.Button(left, text="Choose Logo (optional)", command=self.pick_logo).grid(row=r + 1, column=0, columnspan=2, sticky="ew", pady=2)
        ttk.Button(left, text="Generate / Preview", command=self.generate).grid(row=r + 2, column=0, columnspan=2, sticky="ew", pady=(10, 2))
        ttk.Button(left, text="Save PNG", command=self.save_png).grid(row=r + 3, column=0, columnspan=2, sticky="ew", pady=2)
        ttk.Button(left, text="Save PDF", command=self.save_pdf).grid(row=r + 4, column=0, columnspan=2, sticky="ew", pady=2)
        ttk.Button(left, text="Print", command=self.print_card).grid(row=r + 5, column=0, columnspan=2, sticky="ew", pady=2)

        self.preview = ttk.Label(right)
        self.preview.pack(expand=True)
        self.generate()

    def data(self):
        return {k: v.get().strip() for k, v in self.vars.items()}

    def pick_photo(self):
        p = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        if p:
            self.photo_path = p
            self.generate()

    def pick_logo(self):
        p = filedialog.askopenfilename(filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        if p:
            self.logo_path = p
            self.generate()

    def generate(self):
        self.card = build_card(self.data(), self.photo_path, self.logo_path)
        show = self.card.copy()
        show.thumbnail((430, 680))
        self.tkimg = ImageTk.PhotoImage(show)
        self.preview.configure(image=self.tkimg)

    def save_png(self):
        self.generate()
        p = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG", "*.png")])
        if p:
            self.card.save(p, dpi=(DPI, DPI))
            messagebox.showinfo("Saved", "PNG saved.")

    def save_pdf(self):
        self.generate()
        p = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF", "*.pdf")])
        if p:
            self.card.save(p, "PDF", resolution=DPI)
            messagebox.showinfo("Saved", "PDF saved.")

    def print_card(self):
        self.generate()
        tmp = os.path.join(tempfile.gettempdir(), "idcard_print.png")
        self.card.save(tmp, dpi=(DPI, DPI))
        try:
            if sys.platform.startswith("win"):
                os.startfile(tmp, "print")
            else:
                os.system('lp "' + tmp + '"')
        except Exception as e:
            messagebox.showerror("Print error", str(e))
App().mainloop()