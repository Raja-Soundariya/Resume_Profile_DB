import tkinter as tk
from tkinter import filedialog, messagebox
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from PIL import Image, ImageOps
import tempfile
from pymongo import MongoClient

# ------------------------------
# MongoDB Setup
# ------------------------------
MONGO_URI = "mongodb+srv://admin_05:soundariya31@cluster0.uvsfcit.mongodb.net/?appName=Cluster0"

def get_db():
    try:
        print("Connecting to MongoDB...")
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
        client.server_info()
        print("Connected.")
        db = client["resume_builder_db"]
        return db["resumes"]
    except Exception as e:
        print("MongoDB Error:", e)
        messagebox.showerror("MongoDB Error", str(e))
        return None



def save_to_mongo(data):
    print("Saving:", data)
    col = get_db()
    if col is not None:     # ← FIXED HERE
        try:
            result = col.insert_one(data)
            print("Inserted:", result.inserted_id)
            messagebox.showinfo("MongoDB", "Data saved successfully!")
        except Exception as e:
            print("Insert Error:", e)
            messagebox.showerror("MongoDB Insert Error", str(e))



# ------------------------------
# Image Processor (Safe)
# ------------------------------
def process_profile_image(path, size_px=180):
    try:
        img = Image.open(path)
        img = img.convert("RGBA")
        img = ImageOps.fit(img, (size_px, size_px), Image.LANCZOS)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        img.save(tmp.name)
        tmp.close()
        return ImageReader(tmp.name), tmp.name
    except:
        messagebox.showwarning("Image Error", "⚠ Invalid image. Skipping photo.")
        return None, None

# ------------------------------
# PDF Generator
# ------------------------------
def generate_resume_pdf(data, file, img_path=None):
    c = canvas.Canvas(file, pagesize=A4)
    w, h = A4

    y = h - 40
    c.setFont("Helvetica-Bold", 22)
    c.drawString(40, y, data["name"])

    if img_path:
        img, tmp = process_profile_image(img_path)
        if img:
            c.drawImage(img, w - 150, h - 160, 100, 100)

    y -= 40
    c.setFont("Helvetica", 11)
    c.drawString(40, y, f"{data['email']} | {data['phone']}")

    def draw_list(title, items):
        nonlocal y
        y -= 25
        c.setFont("Helvetica-Bold", 14)
        c.drawString(40, y, title)
        c.setFont("Helvetica", 11)
        for i in items:
            if i.strip():
                y -= 15
                c.drawString(50, y, f"- {i}")

    draw_list("Education", data["education"])
    draw_list("Experience", data["experience"])
    draw_list("Skills", data["skills"])

    c.save()

# ------------------------------
# GUI
# ------------------------------
root = tk.Tk()
root.title("Resume Builder")
root.geometry("600x700")

fields = {}

def make_entry(label):
    tk.Label(root, text=label).pack()
    e = tk.Entry(root, width=50)
    e.pack()
    return e

fields["name"] = make_entry("Name")
fields["email"] = make_entry("Email")
fields["phone"] = make_entry("Phone")

tk.Label(root, text="Education (one per line)").pack()
edu_box = tk.Text(root, height=4); edu_box.pack()

tk.Label(root, text="Experience (one per line)").pack()
exp_box = tk.Text(root, height=4); exp_box.pack()

tk.Label(root, text="Skills (one per line)").pack()
skill_box = tk.Text(root, height=4); skill_box.pack()

img_path = None

def choose_image():
    global img_path
    img_path = filedialog.askopenfilename(filetypes=[("Image files", "*.png *.jpg *.jpeg")])

tk.Button(root, text="Choose Image", command=choose_image).pack()

def generate():
    data = {
        "name": fields["name"].get(),
        "email": fields["email"].get(),
        "phone": fields["phone"].get(),
        "education": edu_box.get("1.0", "end").strip().split("\n"),
        "experience": exp_box.get("1.0", "end").strip().split("\n"),
        "skills": skill_box.get("1.0", "end").strip().split("\n")
    }

    path = filedialog.asksaveasfilename(defaultextension=".pdf")
    if not path:
        return

    generate_resume_pdf(data, path, img_path)

    # ✅ Save to MongoDB
    save_to_mongo(data)

    messagebox.showinfo("Done", "✅ Resume saved & stored in MongoDB")

tk.Button(root, text="Generate Resume", command=generate).pack(pady=20)

root.mainloop()
